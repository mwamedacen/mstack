#!/usr/bin/env python3
"""Find the transcript behind a conversation identifier: ask Orca, then explore, then confirm.

Usage: resolve.py [--message TEXT] [--harness NAME] [--root DIR] ID_OR_PATH [...]
       prints one JSON report per argument; exit 0 when each one has a confirmed transcript.
       (condense.py and orca-replace-agent/prepare.py call resolve() themselves)

An argument can be:
  a path                      an existing transcript file, taken as it is: Orca is not asked;
  an Orca id                  orca_session_id:<id>, a terminal handle (term_<id>), a tab id
                              (orcaTabId:<id>), or any of them bare;
  an L1 session id            bare, or as <harness>:<id> (claude:<id>, codex:<id>, agy:<id> ...).

What the script does with an id, in this order:
  1. Orca, through its CLI (`orca agent list`, `orca terminal list`, `orca agent show`,
     `orca agent read`, `orca search`): which L1 harness runs the conversation, its working
     folder, its tab and terminal, its Orca session id, its title and state, and messages it
     holds. A bare id is looked up in Orca first.
  2. Orca's session stores, read-only, as a fallback for the one thing the CLI does not give:
     which L1 session id is behind an Orca session id, and the reverse. They are an internal
     interface: the script checks Orca's version (1.4.x) and the tables and columns it reads,
     and goes on without them otherwise. ORCA_ALLOW_UNKNOWN_VERSION=1 skips the version check
     only, on the user's word.
  3. Exploration, read-only, of the places a transcript can be: the home and config folders
     of the L1 harness (homes() holds hints for some harnesses; `~/.<name>` and the like are
     tried for any other), --root and TRANSCRIPT_ROOTS folders, and the working folder. It
     collects files named with the session id, transcripts in a folder named with it, files
     whose first records hold it, and, with a known message (from Orca or --message), the
     files `orca search` points to and recent JSONL files that contain the message.
  4. Confirmation: a candidate counts only with evidence in its name or its content (the
     session id, or a known message). The modification time never chooses a file: it only
     bounds which files are read for a message. One confirmed candidate is the answer.
     Several, or none, is a failure: the report lists what was found and where it looked,
     for the agent to explore further and for the user to choose.

The report: {"id", "orca": {...}, "sessions": [{"harness", "sessionId", "source"}], "explored",
"candidates": [{"path", "evidence", "confirmed"}], "beside", "transcripts", "notes", "problem"}.
"""
import datetime
import importlib.util
import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import time


class ResolveError(Exception):
    """An identifier that cannot be resolved; the message says why and what to pass instead."""


class OrcaUnavailable(ResolveError):
    """Orca cannot be asked: not installed, not running, an unknown version or layout."""


ID = r'[A-Za-z0-9_-]+'
ASK = ('Explore further (see the skill: the harness\'s folders, the working folder, a known message), '
       'then pass the transcript\'s path.')
PRUNE = {'node_modules', '.git', '.venv', 'venv', '__pycache__', 'Cache', 'Caches', 'cache'}
HEAD_BYTES = 256 * 1024          # how much of a file is read to look for a session id
MESSAGE_DAYS = 30                # a known message is looked for in files changed in this many days
WORKING_FOLDER_ENTRIES = 60000   # the working folder is explored up to this many entries


def roots(*defaults, env=()):
    found = [os.environ[v] for v in env if os.environ.get(v)] + [os.path.expanduser(d) for d in defaults]
    return list(dict.fromkeys(found))


def homes():
    """Hints, not rules: where some L1 harnesses keep their home and config folders.
    name: (label, other names it is called by, [folders]). Nothing here says where in a
    folder a transcript is: that is found by exploring. Any other harness gets guessed_homes()."""
    return {
        'claude': ('Claude Code', ('claude-code', 'cc'), roots('~/.claude', env=('CLAUDE_CONFIG_DIR',))),
        'codex': ('Codex', (), roots('~/.codex', env=('CODEX_HOME',))),
        'antigravity': ('Antigravity', ('agy',), roots('~/.gemini/antigravity-cli', '~/.gemini/antigravity', '~/.antigravity')),
        'grok': ('Grok', (), roots('~/.grok')),
        'opencode': ('OpenCode', ('oc',), roots('~/.local/share/opencode', '~/.config/opencode')),
        'gemini': ('Gemini CLI', (), roots('~/.gemini')),
        'cursor': ('Cursor', (), roots('~/.cursor')),
        'pi': ('Pi', (), roots('~/.pi')),
    }


def guessed_homes(name):
    data = os.environ.get('XDG_DATA_HOME') or '~/.local/share'
    config = os.environ.get('XDG_CONFIG_HOME') or '~/.config'
    return roots(f'~/.{name}', f'{config}/{name}', f'{data}/{name}', f'~/Library/Application Support/{name}')


# In a folder named with the session id, known examples of the file that is the transcript.
# transcript.jsonl beside transcript_full.jsonl truncates content: the full one is taken.
KNOWN_FILES = ('transcript_full.jsonl', 'chat_history.jsonl')
TRUNCATED_SIBLING = {'transcript.jsonl': 'transcript_full.jsonl'}


def harness_key(name):
    """The key of a harness from any of its names; the lowercased name itself when not listed."""
    name = (name or '').lower()
    for key, entry in homes().items():
        if name == key or name in entry[1]:
            return key
    return name or None


def label(harness):
    return homes().get(harness, (harness or 'any L1 harness',))[0]


def private_file(name):
    """A new file for a transcript export, in a folder only this user can read: a session's
    text must not sit in a shared temp folder, nor be written through someone else's link."""
    folder = tempfile.mkdtemp(prefix='orca-mine-conversation-')  # mode 700, a name nobody can guess
    path = os.path.join(folder, name)
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, 'O_NOFOLLOW', 0)
    return path, os.fdopen(os.open(path, flags, 0o600), 'w', encoding='utf-8')


# --- exploration helpers: they list candidates with their evidence; they choose nothing ---

_condense = None


def looks_like_transcript(path):
    """True when the first records of a JSONL file hold a user or assistant message in a format
    condense.py (beside this file) reads. Decided on content, never on where the file is."""
    global _condense
    if _condense is None:
        helper = os.path.join(os.path.dirname(os.path.realpath(__file__)), 'condense.py')
        spec = importlib.util.spec_from_file_location('transcript_condense_sniff', helper)
        _condense = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(_condense)
    try:
        with open(path, encoding='utf-8', errors='replace') as lines:
            for _ in range(400):
                raw = lines.readline(8_000_000)
                if not raw:
                    break
                try:
                    found = _condense.records(json.loads(raw))
                except ValueError:
                    continue
                if any(role in ('user', 'assistant') for role, _, _ in found):
                    return True
    except OSError:
        pass
    return False


def walk(root, max_entries=None):
    """(folder, sub-folder names, file names) under root, without PRUNE folders; stops after
    max_entries entries and then yields a last (None, [], [])."""
    seen = 0
    for folder, dirs, names in os.walk(root):
        dirs[:] = [d for d in dirs if d not in PRUNE]
        seen += len(dirs) + len(names)
        yield folder, dirs, names
        if max_entries and seen > max_entries:
            yield None, [], []
            return


def needle(message):
    """A stretch of a message that reads the same inside a JSON string: no quote, backslash,
    line break or non-ASCII character. None when the message has no stretch long enough."""
    runs = re.findall(r"[A-Za-z0-9 ,.;:'()_/=+*#@!?\[\]-]{16,}", message or '')
    runs = [r.strip() for r in runs if len(r.strip()) >= 16]
    return max(runs, key=len)[:160].encode() if runs else None


def contains(path, needles, limit=None):
    """How many of the needles a file contains (read whole, or its first `limit` bytes)."""
    try:
        with open(path, 'rb') as handle:
            data = handle.read(limit) if limit else handle.read()
    except OSError:
        return 0
    return sum(1 for n in needles if n in data)


def id_in_fields(path, session):
    """True when one of the first records of a JSONL file carries the id as the value of a
    session, thread or conversation field (or of `id`): the file says it is that session. A
    file that only quotes the id in its text does not."""
    def holds(value, depth):
        if isinstance(value, dict) and depth < 4:
            for key, inner in value.items():
                if inner == session and re.search(r'session|thread|conversation|^id$', str(key), re.I):
                    return True
                if holds(inner, depth + 1):
                    return True
        return False
    try:
        with open(path, encoding='utf-8', errors='replace') as lines:
            read = 0
            for _ in range(200):
                raw = lines.readline(8_000_000)
                read += len(raw)
                if not raw or read > 4 * HEAD_BYTES:
                    break
                try:
                    if holds(json.loads(raw), 0):
                        return True
                except ValueError:
                    continue
    except OSError:
        pass
    return False


def explore(session, harness, folder, messages, extra_roots, notes):
    """Candidates for one conversation: ({path: [evidence]}, {path: note} for files beside a
    candidate, [folders explored], [compressed archives]). `session` is the L1 session id, or
    None when only messages are known."""
    table = homes()
    if harness:
        places = list(table[harness][2]) if harness in table else guessed_homes(harness)
    else:
        places = [p for entry in table.values() for p in entry[2]]
    places += list(extra_roots) + [p for p in os.environ.get('TRANSCRIPT_ROOTS', '').split(os.pathsep) if p]
    places = [os.path.realpath(os.path.expanduser(p)) for p in places]
    places = [p for p in dict.fromkeys(places) if os.path.isdir(p)]
    # A folder inside another one of the list is explored with it.
    places = [p for p in places if not any(p != q and p.startswith(q + os.sep) for q in places)]
    working = os.path.realpath(folder) if folder and os.path.isdir(folder) else None
    if working and any(working == p or working.startswith(p + os.sep) for p in places):
        working = None
    explored = places + ([working] if working else [])
    found, beside, compressed, named_folders = {}, {}, [], []

    def add(path, evidence):
        found.setdefault(os.path.realpath(path), [])
        if evidence not in found[os.path.realpath(path)]:
            found[os.path.realpath(path)].append(evidence)

    def each_folder():
        for place in places:
            yield from walk(place)
        if working:
            for step in walk(working, WORKING_FOLDER_ENTRIES):
                if step[0] is None:
                    notes.append(f'the working folder {working} is large: only its first {WORKING_FOLDER_ENTRIES} entries were explored')
                    return
                yield step

    if session:
        # 1. Names: a file named with the session id, or a folder named with it.
        for where, dirs, names in each_folder():
            named_folders += [os.path.join(where, d) for d in dirs if session in d]
            for name in names:
                if session in name:
                    path = os.path.join(where, name)
                    if name.endswith('.zst'):
                        compressed.append(path)
                    elif looks_like_transcript(path):
                        add(path, 'the session id is in the file name')
                    elif name.endswith('.jsonl'):
                        notes.append(f'{path} is named with the session id but holds no conversation this script can read '
                                     '(empty, or a format it does not know)')
        inside = {}
        for top in named_folders:
            for where, _, names in walk(top):
                for name in names:
                    path = os.path.join(where, name)
                    if name.endswith('.jsonl') and os.path.realpath(path) not in found and looks_like_transcript(path):
                        inside.setdefault(top, []).append(path)
        if found:
            # A file named with the id is the transcript; transcripts in a folder named like it
            # are its parts (sub-agents), listed beside it and not chosen.
            for top, paths in inside.items():
                for path in paths:
                    beside[os.path.realpath(path)] = f'in the folder {top}, named with the session id'
        else:
            for top, paths in inside.items():
                known = [p for p in paths if os.path.basename(p) in KNOWN_FILES]
                for path in known or paths:
                    add(path, 'the session id is the name of a folder above the file')
                for path in (set(paths) - set(known)) if known else ():
                    beside[os.path.realpath(path)] = f'in the folder {top}, beside a file with a known transcript name'
        # 2. Content: no name holds the id, so look for it in the first records of every JSONL.
        if not found:
            mark = session.encode()
            for where, _, names in each_folder():
                for name in names:
                    path = os.path.join(where, name)
                    if name.endswith('.jsonl') and contains(path, [mark], HEAD_BYTES) and looks_like_transcript(path):
                        add(path, 'the session id is a session field of the first records of the file' if id_in_fields(path, session)
                            else 'the id is quoted in the text of the file, which does not confirm it')
        # A session kept in a database, not in files (known example: OpenCode).
        if not found and harness in (None, 'opencode'):
            for path in opencode_export(session, quiet=harness is None):
                add(path, 'the session id is a row of OpenCode\'s session database (exported to this file)')

    # 3. A known message: checked in each candidate, and searched for when nothing else is known.
    needles = [n for n in (needle(m) for m in messages) if n]
    if needles and not found:
        for hit in orca_search_hits(messages, harness, notes):
            if os.path.isfile(hit) and looks_like_transcript(hit):
                add(hit, 'named by `orca search` for a known message')
        since = time.time() - MESSAGE_DAYS * 86400
        for where, _, names in each_folder():
            for name in names:
                path = os.path.join(where, name)
                try:
                    recent = name.endswith('.jsonl') and os.path.getmtime(path) >= since
                except OSError:
                    recent = False
                if recent and contains(path, needles) and looks_like_transcript(path):
                    add(path, 'a known message is in the file')
        notes.append(f'a known message was looked for in JSONL files changed in the last {MESSAGE_DAYS} days only')
    if needles:
        for path in list(found):
            count = contains(path, needles)
            if count:
                add(path, f'{count} of {len(needles)} known messages are in the file')
            elif session:
                notes.append(f'no known message was found in {path}: Orca may hold messages the file has not received yet')
    # The truncated copy of a transcript is left out when the full one is a candidate too.
    for path in list(found):
        fuller = TRUNCATED_SIBLING.get(os.path.basename(path))
        if fuller and os.path.join(os.path.dirname(path), fuller) in found:
            beside[path] = f'a truncated copy of {fuller}, beside it'
            del found[path]
    return found, beside, explored, compressed


def confirmed(evidence):
    """Evidence that ties a file to the conversation: the session id, or a message read in it.
    A pointer from `orca search` alone is not a confirmation."""
    return any('session id' in e or 'known message' in e and 'orca search' not in e for e in evidence)


def choose(found, session, harness, needles, explored, compressed, origin):
    """The one confirmed candidate. Raises ResolveError on none or several; never picks by date."""
    good = {p: e for p, e in found.items() if confirmed(e)}
    if not session and len(good) > 1 and needles > 1:
        # Only messages are known: a file that holds all of them beats one that holds some.
        full = {p: e for p, e in good.items() if f'{needles} of {needles} known messages are in the file' in e}
        good = full or good
    by_id = session and any('session id' in e for evidence in good.values() for e in evidence)
    what = f'session id {session}' if session and (by_id or not good) else 'the known message'
    if len(good) == 1:
        return next(iter(good))
    if len(good) > 1:
        listed = '\n'.join(f'  {path}  ({"; ".join(evidence)})' for path, evidence in good.items())
        raise ResolveError(f'{origin}{what} matches {len(good)} transcripts. None is picked, and never by date: ask the '
                           f'user which one is meant, or tell them apart on a known message, then pass its path:\n{listed}')
    if compressed:
        raise ResolveError(f'{origin}{what} is only there as a compressed archive ({compressed[0]}); '
                           'decompress it (`zstd -d`) and pass the path of the result.')
    where = ', '.join(explored) or 'no folder: none of the usual folders of this harness exists here'
    weak = f' {len(found)} file(s) only point to it or quote it, and are listed as unconfirmed candidates.' if found else ''
    raise ResolveError(f'{origin}no transcript found for {what} of {label(harness)}. Explored: {where}.{weak} ' + ASK)


# --- OpenCode: sessions are rows of a SQLite database, exported here as normalized JSONL ---

OPENCODE_SCHEMA = {'session_v2': {'id'},
                   'session_message': {'id', 'session_id', 'type', 'seq', 'time_created', 'data'},
                   'session_part': {'message_id', 'ordinal', 'type', 'data'}}


def read_only(path):
    """A SQLite database opened read-only. A database in WAL mode whose owner has closed it
    has no -wal file, and a plain read-only open then fails for want of its -shm file: the
    file is complete at that moment, so it is opened as immutable."""
    uri = 'file:' + path.replace('%', '%25').replace('?', '%3f').replace('#', '%23')
    try:
        db = sqlite3.connect(uri + '?mode=ro', uri=True)
        db.execute('select 1 from sqlite_master limit 1').fetchall()
        return db
    except sqlite3.OperationalError:
        if os.path.exists(path + '-wal'):
            raise
    db = sqlite3.connect(uri + '?mode=ro&immutable=1', uri=True)
    db.execute('select 1 from sqlite_master limit 1').fetchall()
    return db


def missing_columns(db, schema):
    """What a database lacks of the tables and columns a reader needs: a list of names."""
    missing = []
    for table, columns in schema.items():
        have = {row[1] for row in db.execute(f'pragma table_info({table})')}
        missing += [f'{table}.{c}' for c in sorted(columns - have)] if have else [table]
    return missing


def iso(ms):
    try:
        return datetime.datetime.fromtimestamp(ms / 1000, datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    except (TypeError, ValueError, OverflowError, OSError):
        return ''


def opencode_export(session, quiet=False):
    """Write one OpenCode session as role/content JSONL in a private temp folder: [path], or []
    when there is no such session. `quiet` (a bare id tried in every harness) hides the reasons."""
    data = os.environ.get('XDG_DATA_HOME') or os.path.join(os.path.expanduser('~'), '.local', 'share')
    path = os.path.join(data, 'opencode', 'opencode.db')
    if not os.path.isfile(path):
        if quiet:
            return []
        raise ResolveError(f"OpenCode keeps its sessions in {path}, which is not there. " + ASK)
    try:
        db = read_only(path)
        missing = missing_columns(db, OPENCODE_SCHEMA)
        if missing:
            if quiet:
                return []
            raise ResolveError(f'OpenCode\'s session database {path} has another layout than the one this script '
                               f'knows (missing: {", ".join(missing)}). Export the session and pass the file.')
        if not db.execute('select 1 from session_v2 where id = ?', (session,)).fetchone():
            return []
        rows = db.execute('select id, type, time_created, data from session_message where session_id = ? order by seq',
                          (session,)).fetchall()
        lines = []
        for message_id, kind, created, data in rows:
            data = json.loads(data)
            if kind == 'user':
                lines.append({'role': 'user', 'timestamp': iso(created), 'content': str(data.get('text') or '')})
            elif kind == 'assistant':
                content = []
                for part_kind, part in db.execute('select type, data from session_part where message_id = ? order by ordinal',
                                                  (message_id,)):
                    part = json.loads(part)
                    if part_kind == 'text':
                        content.append({'type': 'text', 'text': str(part.get('text') or '')})
                    elif part_kind == 'tool':
                        state = part.get('state') if isinstance(part.get('state'), dict) else {}
                        content.append({'type': 'tool_use', 'name': part.get('name'), 'input': state.get('input', {})})
                        result = state.get('content')
                        if result:
                            content.append({'type': 'tool_result', 'content': result if isinstance(result, (str, list)) else str(result)})
                error = data.get('error')
                if content:
                    lines.append({'role': 'assistant', 'timestamp': iso(created), 'content': content})
                if isinstance(error, dict) and error.get('message'):
                    lines.append({'role': 'error', 'timestamp': iso(created), 'content': str(error['message'])})
            elif kind in ('system', 'synthetic', 'compaction'):
                text = data.get('text') or data.get('summary')
                if text:
                    lines.append({'role': 'system', 'timestamp': iso(created), 'content': str(text)})
    except (sqlite3.Error, ValueError) as error:
        if quiet:
            return []
        raise ResolveError(f'cannot read OpenCode\'s session database {path} ({error}). Export the session and pass the file.')
    out, handle = private_file(f'opencode-{session}.jsonl')
    with handle:
        for line in lines:
            handle.write(json.dumps(line, ensure_ascii=False) + '\n')
    return [out]


# --- Orca (the L2 harness), through its CLI: what runs the conversation, and where ---

CHAT_TAB = 'structured-agent-session-'
PASS_INSTEAD = 'Pass the L1 session id (`<harness>:<id>`) or the transcript\'s path instead.'


def orca_command():
    command = shutil.which('orca')
    if not command:
        raise OrcaUnavailable('Orca is not here: there is no `orca` command on PATH. ' + PASS_INSTEAD)
    return command


def orca_json(*arguments, tolerate=False):
    """The `result` of one read-only `orca ... --json` command. With `tolerate`, a refusal
    from Orca returns None (Orca answered, and said no)."""
    try:
        done = subprocess.run([orca_command(), *arguments, '--json'], capture_output=True, text=True, timeout=60)
        answer = json.loads(done.stdout)
    except (OSError, subprocess.TimeoutExpired, ValueError) as error:
        raise OrcaUnavailable(f'`orca {" ".join(arguments[:2])}` gave no readable answer ({type(error).__name__}); is Orca running? ' + PASS_INSTEAD)
    if not isinstance(answer, dict) or not answer.get('ok') or not isinstance(answer.get('result'), dict):
        if tolerate and isinstance(answer, dict):
            return None
        message = (answer.get('error') or {}).get('message', 'no result') if isinstance(answer, dict) else 'no result'
        raise OrcaUnavailable(f'`orca {" ".join(arguments[:2])}` failed: {message}. ' + PASS_INSTEAD)
    return answer['result']


def orca_agents():
    return [a for a in orca_json('agent', 'list').get('agents') or [] if isinstance(a, dict)]


def orca_terminals():
    return [t for t in orca_json('terminal', 'list').get('terminals') or [] if isinstance(t, dict)]


def describe(agent, terminals=None):
    """What `orca agent list` says of one agent, in the words of the report."""
    pane = str(agent.get('paneKey') or '')
    tab, _, leaf = pane.partition(':')
    workspace = str(agent.get('worktreeId') or '')
    if terminals is None:
        try:
            terminals = orca_terminals()
        except OrcaUnavailable:
            terminals = []
    terminal = next((t for t in terminals if t.get('tabId') == tab and t.get('leafId') == leaf), {})
    return {'orcaSessionId': agent.get('orcaSessionId'), 'harness': agent.get('agent'), 'kind': agent.get('kind'),
            'state': agent.get('state'), 'title': agent.get('title'),
            'folder': terminal.get('worktreePath') or (workspace.split('::', 1)[1] if '::' in workspace else None),
            'workspace': agent.get('workspace'), 'repo': agent.get('repo'), 'tab': tab or None,
            'terminal': terminal.get('handle'), 'source': '`orca agent list`, `orca terminal list`'}


def orca_by_session(value, notes, required):
    """The agent with this Orca session id: listed by the CLI, or known to the stores only
    (closed, or asleep and not listed). None when Orca does not know the id and it is not required."""
    match = next((a for a in orca_agents() if a.get('orcaSessionId') == value), None)
    if match:
        return describe(match)
    shown = orca_json('agent', 'show', 'orca_session_id:' + value, tolerate=True) or {}
    place = next((p for p in shown.get('places') or [] if isinstance(p, dict)), None)
    if place:
        return dict(describe(place), source='`orca agent show`')
    try:
        record = orca_record(value)
    except OrcaUnavailable as error:
        if required:
            raise ResolveError(f'Orca lists no agent with the session id {value}, and its stores could not be read: {error}')
        notes.append(f'Orca lists no agent with the session id {value}; whether it is the id of a closed one is not known: {error}')
        return None
    if record['links']:
        notes.append(f'Orca lists no agent with the session id {value} (closed, or asleep): what is known of it comes from its session stores')
        return {'orcaSessionId': value, 'harness': record['harness'], 'kind': None, 'state': 'not listed', 'title': record['title'],
                'folder': record['folder'], 'tab': None, 'terminal': None, 'source': "Orca's session stores (fallback)"}
    if required:
        raise ResolveError(f'Orca does not know the session id {value}: no agent listed, and no L1 session in its stores. ' + PASS_INSTEAD)
    return None


def orca_by_pane(wanted, origin, strict=True):
    """The agent in an Orca tab or pane. `wanted` is a tab id, a pane (leaf) id or a full pane
    key. With strict off, None means « Orca has no such tab »."""
    agents = orca_agents()
    matches = [a for a in agents if wanted == a.get('paneKey')
               or {wanted, CHAT_TAB + wanted} & set(str(a.get('paneKey', '')).split(':'))]
    if len(matches) == 1:
        return describe(matches[0])
    if len(matches) > 1:
        listed = '\n'.join(f'  orca_session_id:{a.get("orcaSessionId")}  ({a.get("agent")}, {a.get("state")}, « {a.get("title")} »)' for a in matches)
        raise ResolveError(f'{origin}holds {len(matches)} agents; pass the Orca session id of the one you mean:\n{listed}')
    if any(wanted in (t.get('tabId'), t.get('leafId'), f'{t.get("tabId")}:{t.get("leafId")}') for t in orca_terminals()):
        raise ResolveError(f'{origin}is a live Orca terminal, with no agent that has reported to Orca in it. ' + PASS_INSTEAD)
    if strict:
        raise ResolveError(f'{origin}is not a tab Orca lists (closed, on another host, or not a tab id). ' + PASS_INSTEAD)
    return None


def orca_by_terminal(handle, origin):
    row = next((t for t in orca_terminals() if t.get('handle') == handle), None)
    if row is None:
        raise ResolveError(f'{origin}is not a live Orca terminal (handles change when a terminal is reopened). ' + PASS_INSTEAD)
    return orca_by_pane(f'{row.get("tabId")}:{row.get("leafId")}', origin)


def orca_messages(orca_session, notes):
    """Messages Orca holds for an agent (`orca agent read`), longest first: text to confirm a
    transcript with. Empty, with a note, when Orca cannot read that agent."""
    try:
        result = orca_json('agent', 'read', 'orca_session_id:' + orca_session, '--limit', '100')
    except OrcaUnavailable as error:
        notes.append(f'no message from Orca to confirm with: {error}'.split(' Pass the L1')[0])
        return []
    texts = [e.get('text') for e in result.get('entries') or []
             if isinstance(e, dict) and e.get('kind') == 'message' and isinstance(e.get('text'), str)]
    texts = [t for t in dict.fromkeys(texts) if needle(t)]
    return sorted(texts, key=lambda t: -len(needle(t)))[:3]


def orca_search_hits(messages, harness, notes):
    """Transcript paths that `orca search` gives for known messages: pointers to check, not answers."""
    paths = []
    for message in messages[:2]:
        query = needle(message)
        if not query:
            continue
        arguments = ['search', '--query', query.decode()[:100], '--limit', '10'] + (['--agent', harness] if harness else [])
        try:
            result = orca_json(*arguments, tolerate=True)
        except OrcaUnavailable as error:
            notes.append(f'`orca search` was not used: {error}'.split(' Pass the L1')[0])
            return paths
        for hit in (result or {}).get('hits') or []:
            source = hit.get('source') if isinstance(hit, dict) else None
            if isinstance(source, dict) and source.get('filePath'):
                paths.append(source['filePath'])
    return list(dict.fromkeys(paths))


# --- Orca's session stores: the fallback for the link between an Orca session and its L1 session ---

ORCA_KNOWN = re.compile(r'1\.4\.\d+')
ORCA_TERMINAL = {'provider_links': {'orca_session_id', 'agent', 'provider_session_id'}}
ORCA_CHAT = {'agent_session_records': {'session_id', 'record_json'}}


def orca_check_version():
    try:
        version = subprocess.run([orca_command(), '--version'], capture_output=True, text=True, timeout=30).stdout.strip()
    except (OSError, subprocess.TimeoutExpired):
        version = ''
    if ORCA_KNOWN.fullmatch(version):
        return
    found = f'Orca {version}' if version else 'an Orca whose version could not be read'
    if os.environ.get('ORCA_ALLOW_UNKNOWN_VERSION') == '1':
        print(f'warning: {found}; Orca\'s session stores are known only for Orca 1.4.x (ORCA_ALLOW_UNKNOWN_VERSION)', file=sys.stderr)
        return
    raise OrcaUnavailable(f'{found} is installed; Orca\'s internal session stores are known here only for Orca 1.4.x, so '
                          'they are not read. To read them all the same, on the user\'s word, set ORCA_ALLOW_UNKNOWN_VERSION=1.')


def orca_folder():
    """Orca's user-data folder: the folder of ORCA_RUNTIME_FILE, else the platform's default."""
    if os.environ.get('ORCA_RUNTIME_FILE'):
        return os.path.dirname(os.environ['ORCA_RUNTIME_FILE'])
    home = os.path.expanduser('~')
    if sys.platform == 'darwin':
        base = os.path.join(home, 'Library', 'Application Support')
    elif sys.platform.startswith('win'):
        base = os.environ.get('APPDATA', os.path.join(home, 'AppData', 'Roaming'))
    else:
        base = os.environ.get('XDG_CONFIG_HOME', os.path.join(home, '.config'))
    return os.path.join(base, 'orca-dev' if os.environ.get('ORCA_DEV_REPO_ROOT') else 'orca')


def orca_store(relative, schema):
    """One of Orca's SQLite stores, opened read-only and checked; None when it is not there."""
    path = os.path.join(orca_folder(), *relative)
    if not os.path.isfile(path):
        return None
    try:
        db = read_only(path)
        missing = missing_columns(db, schema)
    except sqlite3.Error as error:
        raise OrcaUnavailable(f'cannot read Orca\'s session store {path} ({error}).')
    if missing:
        raise OrcaUnavailable(f'Orca\'s session store {path} has another layout than the one this script knows '
                              f'(missing: {", ".join(missing)}).')
    return db


def orca_stores():
    orca_check_version()
    terminal = orca_store(('agent-hooks', 'agent-identities.db'), ORCA_TERMINAL)
    chat = orca_store(('agent-session-domain.db',), ORCA_CHAT)
    if terminal is None and chat is None:
        raise OrcaUnavailable(f'Orca\'s session stores are not in {orca_folder()}; set ORCA_RUNTIME_FILE to the path of '
                              'Orca\'s runtime file, in its user-data folder.')
    return terminal, chat


def chat_links(record):
    """[(L1 harness, L1 session id)] of one chat record, oldest first."""
    links = []
    for link in record.get('providerHandleChain') or []:
        handle = link.get('handle') if isinstance(link, dict) else None
        if isinstance(handle, dict):
            native = handle.get('nativeId') or handle.get('sessionId') or handle.get('threadId')
            provider = handle.get('provider') or record.get('provider')
            if native and provider:
                links.append((str(provider), str(native)))
    return links


def orca_record(orca_session):
    """What the stores hold for one Orca session id: {'links': [(L1 harness, L1 session id)],
    oldest first, 'harness', 'folder', 'home', 'title'}. A terminal agent has one link; a chat
    has one per L1 session it went through."""
    terminal, chat = orca_stores()
    found = {'links': [], 'harness': None, 'folder': None, 'home': None, 'title': None}
    try:
        if terminal is not None:
            found['links'] += terminal.execute('select agent, provider_session_id from provider_links where orca_session_id = ? '
                                               'order by rowid', (orca_session,)).fetchall()
        row = chat.execute('select record_json from agent_session_records where session_id = ?',
                           (orca_session,)).fetchone() if chat is not None else None
        if row:
            record = json.loads(row[0])
            found['links'] += chat_links(record)
            workspace = str((record.get('location') or {}).get('workspaceId') or '')
            found['folder'] = workspace.split('::', 1)[1] if '::' in workspace else None
            found['home'] = (record.get('accountHome') or {}).get('path')
            found['title'] = record.get('conversationName')
            found['harness'] = record.get('provider')
    except (sqlite3.Error, ValueError, AttributeError) as error:
        raise OrcaUnavailable(f'cannot read Orca\'s session stores ({error}).')
    found['links'] = list(dict.fromkeys(found['links']))
    found['harness'] = found['harness'] or (found['links'][-1][0] if found['links'] else None)
    return found


def orca_owner(session):
    """The Orca sessions whose L1 session id is `session`: [(L1 harness, Orca session id)]."""
    terminal, chat = orca_stores()
    owners = []
    try:
        if terminal is not None:
            owners += terminal.execute('select agent, orca_session_id from provider_links where provider_session_id = ?', (session,)).fetchall()
        if chat is not None:
            like = '%' + session.replace('\\', '\\\\').replace('%', '\\%').replace('_', '\\_') + '%'
            for orca_session, raw in chat.execute("select session_id, record_json from agent_session_records where record_json like ? escape '\\'", (like,)):
                owners += [(harness, orca_session) for harness, native in chat_links(json.loads(raw)) if native == session]
    except (sqlite3.Error, ValueError) as error:
        raise OrcaUnavailable(f'cannot read Orca\'s session stores ({error}).')
    return list(dict.fromkeys(owners))


def orca_for_l1(session, harness, notes):
    """What Orca knows of an L1 session id: (agent description or None, L1 harness or None).
    Orca is asked, and its absence is a note, not a failure: the id is then explored as it is."""
    try:
        owners = [(h, o) for h, o in orca_owner(session) if not harness or harness_key(h) == harness]
        if not owners:
            notes.append(f'Orca\'s session stores hold no agent for the L1 session id {session}: it did not run in this Orca')
            return None, harness
        agents = orca_agents()
        match = next((a for a in agents if a.get('orcaSessionId') == owners[-1][1]), None)
        if match:
            agent = dict(describe(match), source="`orca agent list`, found from the L1 session id in Orca's session stores (fallback)")
        else:
            record = orca_record(owners[-1][1])
            agent = {'orcaSessionId': owners[-1][1], 'harness': owners[-1][0], 'kind': None, 'state': 'not listed',
                     'title': record['title'], 'folder': record['folder'], 'tab': None, 'terminal': None,
                     'source': "Orca's session stores (fallback)"}
        return agent, harness or harness_key(owners[-1][0])
    except OrcaUnavailable as error:
        notes.append(f'Orca was not asked about the L1 session id {session}: {error}'.split(' Pass the L1')[0])
        return None, harness


# --- any id: Orca, then exploration, then confirmation ---

def investigate(argument, message=None, harness=None, extra_roots=()):
    """The report for one argument (see the top of this file). Never raises: a failure is the
    report's `problem`, beside everything that was found before it."""
    report = {'id': argument, 'orca': None, 'sessions': [], 'explored': [], 'candidates': [], 'beside': [],
              'transcripts': [], 'notes': []}
    try:
        _investigate(report, argument, message, harness_key(harness) if harness else None, list(extra_roots))
    except ResolveError as error:
        report['problem'] = str(error)
    return tidy(report)


def _investigate(report, argument, message, harness, extra_roots):
    notes = report['notes']
    if os.path.isfile(argument):
        report['transcripts'] = [{'harness': 'path', 'path': os.path.realpath(argument)}]
        return
    text = re.sub(r'\s+', '', argument)
    prefixed = re.fullmatch(rf'([A-Za-z][A-Za-z0-9_-]*):({ID})', text)
    prefix, value = (prefixed.group(1).lower(), prefixed.group(2)) if prefixed else ('', text)
    if not re.fullmatch(ID, value):
        raise ResolveError(f'not an existing transcript path nor an identifier: {argument}')
    messages = [message] if message else []
    agent, sessions = None, []
    tab_prefix = prefix in ('orcatabid', 'tabid', 'tab')
    if value.startswith(CHAT_TAB) and (tab_prefix or not prefix):
        prefix, value = 'orca_session_id', value[len(CHAT_TAB):]
    if prefix in ('orca_session_id', 'orcasessionid'):
        agent = orca_by_session(value, notes, required=True)
    elif tab_prefix:
        agent = orca_by_pane(value, f'Orca tab {value} ')
    elif prefix in ('term', 'terminal', 'handle') or (not prefix and value.startswith('term_')):
        agent = orca_by_terminal(value, f'Orca terminal {value} ')
    elif prefix:
        harness = harness_key(prefix)
        sessions = [(harness, value, 'given')]
        agent, _ = orca_for_l1(value, harness, notes)
    else:
        # A bare id: Orca is asked first. What it does not know is taken as an L1 session id.
        try:
            agent = orca_by_session(value, notes, required=False) or orca_by_pane(value, f'Orca tab {value} ', strict=False)
        except OrcaUnavailable as error:
            notes.append(f'Orca could not say what {value} is ({error}'.split(' Pass the L1')[0] + '): it is taken as an L1 session id')
        if agent is None:
            agent, harness = orca_for_l1(value, harness, notes)
            sessions = [(harness, value, 'given: not an id Orca lists, so taken as an L1 session id')]
    report['orca'] = agent
    if agent and not sessions:
        harness = harness_key(agent.get('harness')) or harness
        try:
            record = orca_record(agent['orcaSessionId'])
            sessions = [(harness_key(h), s, "Orca's session stores (fallback: Orca's CLI does not give the L1 session id)")
                        for h, s in record['links']]
            extra_roots += [record['home']] if record['home'] else []
            if not agent.get('folder') and record['folder']:
                agent['folder'] = record['folder']
                agent['source'] += "; the working folder from Orca's session stores (fallback)"
        except OrcaUnavailable as error:
            notes.append(f'the L1 session id is not known: {error}')
        if not messages:
            messages = orca_messages(agent['orcaSessionId'], notes)
        if len(sessions) > 1:
            notes.append(f'this Orca chat went through {len(sessions)} L1 sessions: all are read, in order')
        if not sessions:
            if not messages:
                raise ResolveError(f'Orca knows the agent ({agent.get("harness")}, in {agent.get("folder")}), but neither its L1 '
                                   'session id nor a message of it: there is nothing to confirm a transcript with. Find a message '
                                   'the user knows and pass it with --message, or ' + PASS_INSTEAD[0].lower() + PASS_INSTEAD[1:])
            sessions = [(harness, None, 'not known: the transcript is looked for with messages Orca holds')]
    folder = (agent or {}).get('folder')
    report['sessions'] = [{'harness': h, 'sessionId': s, 'source': source} for h, s, source in sessions]
    for index, (key, session, _) in enumerate(sessions):
        last = index == len(sessions) - 1
        found, beside, explored, compressed = explore(session, key, folder, messages if last else [], extra_roots, notes)
        report['explored'] = list(dict.fromkeys(report['explored'] + explored))
        report['candidates'] += [{'path': p, 'evidence': e, 'confirmed': confirmed(e)} for p, e in found.items()]
        report['beside'] += [{'path': p, 'what': w} for p, w in beside.items()]
        if session and found and not any('session id' in e for e in found.get(next(iter(found)), [])):
            notes.append(f'no file holds the session id {session}: the candidates come from a known message only')
        origin = f'Orca session {agent["orcaSessionId"]} ({agent.get("harness")}): ' if agent else ''
        path = choose(found, session, key, len([m for m in messages if needle(m)]) if last else 0, explored, compressed, origin)
        report['transcripts'].append({'harness': key or 'unknown', 'path': path})


BESIDE_SHOWN = 10


def tidy(report):
    """Notes once each; the files beside a transcript counted, and the first ones shown."""
    report['notes'] = list(dict.fromkeys(report['notes']))
    report['besideCount'] = len(report['beside'])
    report['beside'] = report['beside'][:BESIDE_SHOWN]
    return report


def resolve(argument):
    """[(L1 harness or 'path', transcript path)] for one identifier. Raises ResolveError, with
    the candidates in its message, when there is not exactly one confirmed transcript per session."""
    report = investigate(argument)
    for note in report['notes']:
        print(f'note: {note}', file=sys.stderr)
    if report.get('problem'):
        raise ResolveError(report['problem'])
    return [(found['harness'], found['path']) for found in report['transcripts']]


def join_split(arguments):
    """Put back together an id given in two arguments (`orcaTabId:` `<id>`)."""
    joined, pending = [], ''
    for argument in arguments:
        if re.fullmatch(r'[A-Za-z][A-Za-z_-]*:', argument.strip()) and not os.path.isfile(argument):
            pending = argument.strip()
            continue
        joined.append(pending + argument)
        pending = ''
    if pending:
        joined.append(pending)
    return joined


def main(arguments):
    options, rest, i = {'message': None, 'harness': None, 'root': []}, [], 0
    while i < len(arguments):
        name = arguments[i][2:]
        if arguments[i].startswith('--') and name in options and i + 1 < len(arguments):
            if name == 'root':
                options['root'].append(arguments[i + 1])
            else:
                options[name] = arguments[i + 1]
            i += 2
            continue
        rest.append(arguments[i])
        i += 1
    if not rest or rest[0] in ('-h', '--help'):
        print(__doc__)
        return 2
    status = 0
    for argument in join_split(rest):
        report = investigate(argument, options['message'], options['harness'], options['root'])
        print(json.dumps(report, ensure_ascii=False))
        if report.get('problem'):
            print(f'{argument}: {report["problem"]}', file=sys.stderr)
            status = 1
    return status


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
