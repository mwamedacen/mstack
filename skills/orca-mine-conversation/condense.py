#!/usr/bin/env python3
"""Condense coding-agent transcripts (JSONL) into readable chunks.

Usage: condense.py OUT_DIR [--chunks N] [--chunk-kb K] [--subagents] [--no-tools] [--strip-reminders]
                   [--max-user CHARS] [--max-assistant CHARS] TRANSCRIPT_OR_ID [...]
--no-tools drops tool calls and results; --strip-reminders removes <system-reminder> blocks;
--max-user / --max-assistant cap each message (defaults 6000 / 8000).

A transcript is a JSONL path, taken as it is, or any identifier resolve.py (beside this file)
understands: an Orca id (orca_session_id:<id>, a term_ handle, orcaTabId:<id>) or an L1 session
id (bare, or `<harness>:<id>`). An identifier is used only when resolve.py confirms exactly one
transcript for it; otherwise this script stops with the candidates. See resolve.py.
Supports Claude messages, Codex response_item records, Antigravity transcript_full steps, Grok
chat history, and normalized role/content records (roles user, assistant, tool, system, error).
For other harnesses, export role/content JSONL; unknown formats fail rather than yielding empty summaries.
Writes to OUT_DIR: condensed.md (whole conversation, chronological), chunk-01.md ... (parts of
similar size), user-messages.md, and manifest.json (chunk paths and sizes). Tool calls are cut to
300 characters and tool results to 240; user and assistant text is kept up to 6,000 / 8,000
characters per message.

A part never cuts a message or a tool line in two: parts are cut between messages (before a
tool line only when one message with its tool lines is larger than a part). Each part after the
first opens with the last message of the part before it, repeated as context. --chunks N is
therefore a maximum: a conversation with fewer messages gives fewer parts.
"""
import glob
import importlib.util
import json
import re
import math
import os
import sys


def resolver():
    """resolve.py, loaded from this file's own folder (this file may itself be loaded by path)."""
    path = os.path.join(os.path.dirname(os.path.realpath(__file__)), 'resolve.py')
    if not os.path.isfile(path):
        sys.exit(f'{path} not found: the orca-mine-conversation skill is incomplete')
    spec = importlib.util.spec_from_file_location('transcript_resolve', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def find_all(arguments):
    """The transcript paths of a list of paths and identifiers, in order. Exits with the
    resolver's message when one cannot be resolved: no confirmed transcript, or several."""
    module = resolver()
    paths = []
    for argument in module.join_split(arguments):
        try:
            paths += [path for _, path in module.resolve(argument)]
        except module.ResolveError as error:
            sys.exit(f'{argument}: {error}')
    return paths


def find(argument):
    """The transcript of one path or identifier; exits when it resolves to several."""
    paths = find_all([argument])
    if len(paths) != 1:
        sys.exit(f'{argument}: resolves to {len(paths)} transcripts; use find_all')
    return paths[0]


def text_of(c):
    if isinstance(c, str):
        return c
    out = []
    for x in c or []:
        if not isinstance(x, dict):
            continue
        if x.get('type') == 'text':
            out.append(x.get('text', ''))
        elif x.get('type') == 'tool_result':
            r = x.get('content')
            r = r if isinstance(r, str) else ' '.join(y.get('text', '') for y in (r or []) if isinstance(y, dict))
            out.append('[tool result] ' + r[:240].replace('\n', ' '))
    return '\n'.join(out)


OTHER = {'system': 2500, 'error': 800}  # roles that are not turns, with their caps
STRIP = re.compile(r'<system-reminder[^>]*>.*?</system-reminder[^>]*>', re.S)


def records(obj):
    """Normalize known envelopes by content, never by the transcript's directory."""
    if not isinstance(obj, dict):
        return []
    ts = str(obj.get('timestamp') or '')[:16]
    if 'step_index' in obj and isinstance(obj.get('type'), str) and obj['type'].isupper():
        return steps(obj)
    roles = ('user', 'assistant', 'tool')
    if obj.get('type') == 'response_item':
        msg = obj.get('payload', {})
    elif obj.get('type') in ('user', 'assistant') and isinstance(obj.get('message'), dict):
        msg = dict(obj['message'])
        msg.setdefault('role', obj['type'])
    elif obj.get('role') in ('user', 'assistant', 'model', 'tool', 'system', 'error'):
        msg, roles = obj, roles + ('system', 'error')  # normalized records only
    elif obj.get('type') in ('user', 'assistant', 'tool_result') and 'content' in obj and 'role' not in obj:
        # Chat-history records: the role is the type, tool calls sit beside the content.
        if obj['type'] == 'tool_result':
            return [('tool', ts, '[tool result] ' + text_of(obj['content'])[:240])]
        msg, roles = dict(obj, role='system' if obj.get('synthetic_reason') else obj['type']), roles + ('system',)
    else:
        return []  # metadata, duplicate event_msg records, progress events
    if not isinstance(msg, dict):
        return []
    kind = msg.get('type')
    if kind in ('function_call', 'custom_tool_call'):
        return [('tool', ts, f"[tool {msg.get('name')}] " + str(msg.get('arguments') or msg.get('input') or '')[:300])]
    if kind in ('function_call_output', 'custom_tool_call_output'):
        return [('tool', ts, '[tool result] ' + str(msg.get('output') or '')[:240])]
    role = msg.get('role')
    if role == 'model': role = 'assistant'
    if role not in roles: return []
    content = msg.get('content', msg.get('parts', msg.get('text', '')))
    if isinstance(content, str): content = [{'type': 'text', 'text': content}]
    if not isinstance(content, list): return []
    result = []
    for block in content:
        if not isinstance(block, dict): continue
        typ = block.get('type', 'text')
        if typ in ('text', 'input_text', 'output_text') and isinstance(block.get('text'), str):
            result.append((role, ts, block['text']))
        elif typ == 'tool_use':
            result.append(('tool', ts, f"[tool {block.get('name')}] " + json.dumps(block.get('input', {}), ensure_ascii=False)[:300]))
        elif typ == 'tool_result':
            result.append(('tool', ts, '[tool result] ' + text_of(block.get('content'))[:240]))
    for call in msg.get('tool_calls') or []:
        if isinstance(call, dict):
            result.append(('tool', ts, f"[tool {call.get('name')}] " + str(call.get('arguments') or '')[:300]))
    return result


# Step transcripts (one record per step, with `step_index` and a `type` in capitals).
# A type that is not listed (a checkpoint, a type added later) is kept, as system, under its name.
STEPS = {'USER_INPUT': 'user', 'PLANNER_RESPONSE': 'assistant', 'GENERIC': 'tool',
         'SYSTEM_MESSAGE': 'system', 'ERROR_MESSAGE': 'error'}


def steps(obj):
    def text_at(key):
        value = obj.get(key)
        return value if isinstance(value, str) else ('' if value is None else json.dumps(value, ensure_ascii=False))
    role, ts = STEPS.get(obj['type'], 'system'), str(obj.get('created_at') or '')[:16]
    text, error = text_at('content'), text_at('error')
    if role == 'tool':
        return [('tool', ts, '[tool result] ' + (text or error)[:240])]
    if obj['type'] not in STEPS and text.strip():
        text = f"[{obj['type']}] {text}"
    result = [(role, ts, text)] if text.strip() and role != 'error' else []
    if error.strip():
        result.append(('error', ts, error))
    for call in obj.get('tool_calls') or []:
        if isinstance(call, dict):
            result.append(('tool', ts, f"[tool {call.get('name')}] " + json.dumps(call.get('args', {}), ensure_ascii=False)[:300]))
    return result


def condense_units(path, label, no_tools=False, strip_reminders=False, max_user=6000, max_assistant=8000):
    """Return (units, users). A unit is (kind, text): 'head' (the transcript's title line),
    'message' (one user or assistant message) or 'tool' (one tool call or result line).
    Units are what a chunk is made of: a chunk boundary never falls inside one."""
    units, users = [('head', f'\n# Transcript {label}: {path}\n')], []
    messages = 0
    with open(path, encoding='utf-8', errors='replace') as lines:
        for number, raw in enumerate(lines, 1):
            if not raw.strip(): continue
            try:
                obj = json.loads(raw)
            except json.JSONDecodeError as error:
                raise ValueError(f'{path}:{number}: invalid JSONL; export a complete transcript') from error
            for role, ts, text in records(obj):
                if not text.strip(): continue
                if role == 'tool':
                    if not no_tools: units.append(('tool', text[:340]))
                    continue
                if role in OTHER:
                    # Not a turn of the conversation: shown, capped, and never a user message.
                    units.append(('message', f'\n### {role.upper()} {ts}\n{text[:OTHER[role]]}'))
                    continue
                messages += 1
                if strip_reminders: text = STRIP.sub('', text).strip()
                if not text: continue
                text = text[:max_user if role == 'user' else max_assistant]
                units.append(('message', f'\n### {role.upper()} {ts}\n{text}'))
                if role == 'user': users.append(f'### {label} {ts}\n{text}\n')
    if not messages:
        raise ValueError(f'{path}: no supported user/assistant messages; export normalized role/content JSONL')
    return units, users


def condense(path, label, **options):
    """Return (text, users): the condensed transcript as one string."""
    units, users = condense_units(path, label, **options)
    return join_units(units), users


def join_units(units):
    return '\n'.join(text for _, text in units)


def boundary(units, offsets, ideal, window, after):
    """Index of the unit a part should start at, for a cut wanted near the offset `ideal`.
    The start of a message (or of a transcript) within `window` wins; a tool line is the
    fallback, so that a part is never cut inside a unit."""
    best = None
    for strict in (True, False):
        for i in range(after + 1, len(units)):
            if strict and units[i][0] == 'tool':
                continue
            distance = abs(offsets[i] - ideal)
            if best is None or distance < best[0]:
                best = (distance, i)
        if best and (best[0] <= window or not strict):
            return best[1]
        best = None
    return None


def split_units(units, parts):
    """Cut the units into at most `parts` runs of similar size, on unit boundaries only."""
    offsets, total = [], 0
    for _, text in units:
        offsets.append(total)
        total += len(text) + 1
    target = total / parts
    cuts, last = [], 0
    for k in range(1, parts):
        i = boundary(units, offsets, k * target, target / 2, last)
        if i is None:
            break
        cuts.append(i)
        last = i
    edges = [0] + cuts + [len(units)]
    return [units[a:b] for a, b in zip(edges, edges[1:]) if b > a]


CONTEXT_NOTE = ('[Context: the last message of the previous part, repeated here so that this part '
                'can be understood. The reader of the previous part covers it; do not report it again.]')
PART_NOTE = '[This part starts here.]'


def chunk_texts(units, parts, overlap=True):
    """The text of each part. With overlap, a part after the first opens with the last
    message of the part before it."""
    runs = split_units(units, parts)
    texts = []
    for index, run in enumerate(runs):
        lead = ''
        if overlap and index:
            previous = next((text for kind, text in reversed(runs[index - 1]) if kind == 'message'), None)
            if previous:
                lead = f'\n{CONTEXT_NOTE}{previous}\n\n{PART_NOTE}\n'
        texts.append(lead + join_units(run))
    return texts


def tail_text(units, fraction=0.25):
    """The last `fraction` of the conversation, starting at a message."""
    runs = split_units(units, max(2, round(1 / fraction)))
    return join_units(runs[-1]) if len(runs) > 1 else join_units(units)


def write(path, text):
    with open(path, 'w', encoding='utf-8') as out:
        out.write(text)


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 2
    out, rest = argv[0], argv[1:]
    chunks, chunk_kb, subagents, sources = None, 80, False, []
    opts = {}
    i = 0
    while i < len(rest):
        a = rest[i]
        if a == '--chunks':
            chunks = int(rest[i + 1]); i += 2; continue
        if a == '--chunk-kb':
            chunk_kb = int(rest[i + 1]); i += 2; continue
        if a == '--subagents':
            subagents = True; i += 1; continue
        if a == '--no-tools':
            opts['no_tools'] = True; i += 1; continue
        if a == '--strip-reminders':
            opts['strip_reminders'] = True; i += 1; continue
        if a in ('--max-user', '--max-assistant'):
            opts[a[2:].replace('-', '_')] = int(rest[i + 1]); i += 2; continue
        sources.append(a); i += 1
    if not sources or (chunks is not None and chunks < 1) or chunk_kb < 1:
        sys.exit('Provide transcripts and positive chunk sizes/counts')
    paths = find_all(sources)
    if subagents:
        looks = resolver().looks_like_transcript
        for p in list(paths):
            if p.endswith('.jsonl'):
                beside = sorted(glob.glob(os.path.join(p[:-6], '**', '*.jsonl'), recursive=True))
                skipped = [b for b in beside if not looks(b)]
                if skipped:  # a journal or a log kept in the same folder, not a conversation
                    print(f'note: {len(skipped)} JSONL file(s) beside {p} hold no conversation and are left out', file=sys.stderr)
                paths += [b for b in beside if b not in skipped]
    paths = list(dict.fromkeys(paths))
    os.makedirs(out, exist_ok=True)
    units, users = [], []
    for n, p in enumerate(paths, 1):
        u, m = condense_units(p, f'T{n}', **opts)
        units += u
        users += m
    body = join_units(units)
    wanted = chunks or max(1, math.ceil(len(body.encode()) / (chunk_kb * 1024)))
    write(os.path.join(out, 'condensed.md'), body)
    write(os.path.join(out, 'user-messages.md'), '\n'.join(users))
    texts = chunk_texts(units, wanted)
    n = len(texts)
    files = []
    for k, text in enumerate(texts):
        f = os.path.join(out, f'chunk-{k + 1:02}.md')
        write(f, f'# Part {k + 1} of {n} (chronological)\n' + text)
        files.append(f)
    manifest = {'transcripts': paths, 'condensed': os.path.join(out, 'condensed.md'),
                'user_messages': os.path.join(out, 'user-messages.md'), 'chunks': files,
                'condensed_kb': len(body.encode()) // 1024}
    write(os.path.join(out, 'manifest.json'), json.dumps(manifest, indent=1))
    print(json.dumps({'chunks': n, 'condensed_kb': manifest['condensed_kb'], 'manifest': os.path.join(out, 'manifest.json')}))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
