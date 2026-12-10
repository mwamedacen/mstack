#!/usr/bin/env python3
"""Orca session / worktree / mission-status inspection, with what changed since the last tick.

Usage: inspect.py [--state-dir DIR] [--no-save] [--no-prs] [--stale-min N]

It changes nothing in the repo, its worktrees or Orca. It writes two files of its own, in the
state folder (default: the `watch` folder of the orchestration folder; or --state-dir, or
$ORCA_WATCH_STATE_DIR):

  snapshot.json  the facts of this tick, read back at the next one
  digest.md      rewritten at each tick: Needs you, New since last tick, In progress, Unmanaged,
                 with an age on every row

--no-save   compare with the last snapshot but write nothing (a look between two ticks).
--no-prs    leave the pull requests out.
--stale-min a worker whose last status line is older, or a lock that is older, is listed
            under Needs you (default 30).

Without Orca's agent inventory (the `orca` command is missing, fails, or answers something
unreadable) the tick still runs, on git and the STATUS files alone: every session binding is
printed as UNKNOWN, no worktree is called unbound, and no agent is reported as gone.

The files it reads are defined in files.md, beside this script.
Python 3 standard library only.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shlex
import subprocess
import sys
import time

STATE_LINES = ('STARTED', 'PROGRESS', 'WAITING', 'BLOCKED', 'DONE', 'FAILED')
TERMINAL = ('WAITING', 'BLOCKED', 'DONE', 'FAILED')
STAMP = re.compile(r'^(\d{4}-\d\d-\d\dT\d\d:\d\d(?::\d\d)?)\S*\s+([A-Z][A-Z-]*)\b\s*(.*)$')
NOW = time.time()


def run(argv, cwd=None):
    try:
        p = subprocess.run(argv, cwd=cwd, text=True, capture_output=True, timeout=30)
        return p.returncode, p.stdout.strip(), p.stderr.strip()
    except (OSError, subprocess.TimeoutExpired) as e:
        return 1, '', str(e)


def age(seconds):
    """A duration a person reads at a glance: 45s, 12m, 3h05m, 2d04h."""
    s = max(0, int(seconds))
    if s < 60: return f'{s}s'
    if s < 3600: return f'{s // 60}m'
    if s < 86400: return f'{s // 3600}h{s % 3600 // 60:02}m'
    return f'{s // 86400}d{s % 86400 // 3600:02}h'


def stamp(seconds):
    return time.strftime('%Y-%m-%dT%H:%M:%S', time.localtime(seconds))


def read_status(path):
    """One STATUS file: its header fields, its state, its claims. See files.md."""
    lines = path.read_text(errors='replace').splitlines()
    cut = lines.index('---') if '---' in lines else -1
    header = {}
    for line in (lines[:cut] if cut >= 0 else lines):
        key, colon, value = line.partition(':')
        if colon and re.fullmatch(r'[a-z][a-z-]*', key.strip()): header.setdefault(key.strip(), value.strip())
    log = [line for line in lines[cut + 1:] if line.strip()]
    state, last, when, claims = 'NONE', '', None, []
    for line in log:
        match = STAMP.match(line)
        if not match: continue
        if match.group(2) == 'CLAIM': claims.append(match.group(3))
        if match.group(2) in STATE_LINES:
            state, last = match.group(2), line
            try:
                text = match.group(1)
                when = time.mktime(time.strptime(text, '%Y-%m-%dT%H:%M:%S' if len(text) > 16 else '%Y-%m-%dT%H:%M'))
            except (ValueError, OverflowError):
                when = None
    return {'worktree': header.get('worktree', '?'), 'state': state, 'last': last, 'claims': claims,
            'lines': len(log), 'tail': log[-4:], 'at': when or path.stat().st_mtime, 'log': log}


def carry(now_rows, before_rows):
    """Give each row `since`: the time its signature was first seen. Return the changes."""
    new, changed, gone = [], [], []
    for key, row in now_rows.items():
        old = before_rows.get(key)
        if old is None:
            row['since'] = row.get('at') or NOW
            new.append(key)
        elif old.get('sig') != row['sig']:
            row['since'] = row.get('at') or NOW
            changed.append(key)
        else:
            row['since'] = old.get('since', NOW)
    gone = [key for key in before_rows if key not in now_rows]
    return new, changed, gone


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--state-dir', default=os.environ.get('ORCA_WATCH_STATE_DIR'))
    parser.add_argument('--no-save', action='store_true')
    parser.add_argument('--no-prs', action='store_true')
    parser.add_argument('--stale-min', type=int, default=30)
    args = parser.parse_args(argv)
    stale = args.stale_min * 60

    code, root, error = run(['git', 'rev-parse', '--show-toplevel'])
    if code:
        sys.exit('not inside a git repo: ' + error)
    _, common, _ = run(['git', 'rev-parse', '--git-common-dir'], root)
    orch = (Path(root) / common).resolve() / 'orchestration'
    state_dir = Path(args.state_dir).expanduser() if args.state_dir else orch / 'watch'
    executable = os.environ.get('ORCA_CLI_COMMAND')
    cli = shlex.split(executable) if executable else [
        'orca-dev' if os.environ.get('ORCA_DEV_REPO_ROOT') else
        'orca-ide' if sys.platform.startswith('linux') and not os.environ.get('ORCA_TERMINAL_HANDLE') else 'orca']
    # Orca's agent inventory. When it cannot be had, the tick goes on with git and the STATUS
    # files only: `inventory_error` is set, and every session binding is UNKNOWN.
    code, raw, error = run(cli + ['agent', 'list', '--json'])
    result, agents, inventory_error = {}, [], None
    if code:
        inventory_error = f'unavailable ({shlex.join(cli)}): {(error or raw or "no output").splitlines()[0]}'
    else:
        try:
            data = json.loads(raw)
            if data.get('ok') is False: raise ValueError(str(data.get('error', data)))
            result = data.get('result', data)
            agents = result['agents']
            if not isinstance(agents, list) or not all(isinstance(agent, dict) for agent in agents):
                raise ValueError('`agents` is not a list of agents')
        except (ValueError, KeyError, TypeError, AttributeError) as e:
            result, agents, inventory_error = {}, [], f'unreadable: {e}'
    agents_known = inventory_error is None

    snap = {'time': NOW, 'agents': {}, 'workers': {}, 'locks': {}, 'worktrees': {}, 'prs': {}, 'done': []}
    needs, unmanaged = [], []

    code, raw_trees, error = run(['git', 'worktree', 'list', '--porcelain'], root)
    if code: sys.exit(error)
    trees = []
    for block in raw_trees.split('\n\n'):
        fields = dict(line.split(' ', 1) if ' ' in line else (line, '') for line in block.splitlines())
        if fields.get('worktree'): trees.append(fields)
    tree_paths = {fields['worktree'] for fields in trees}

    print('=== AGENTS (Orca) ===')
    truncated = result.get('truncated', False)
    partial = truncated or not agents_known  # an agent that is not listed may still be there
    if not agents_known:
        print(f'UNAVAILABLE: Orca inventory {inventory_error}')
        print('Degraded tick: git and STATUS files only. Session binding is UNKNOWN for every worktree.')
        needs.append(f'Orca inventory {inventory_error}: session binding is UNKNOWN; this tick shows git and STATUS files only')
    if truncated:
        print('WARNING: inventory truncated; absence is UNKNOWN')
        needs.append('Orca inventory truncated: an agent that is not listed is UNKNOWN, not gone')
    bindings, elsewhere = {}, 0
    for agent in agents:
        worktree = (agent.get('worktreeId') or '').partition('::')[2]
        sid = agent.get('orcaSessionId', '?')
        state = agent.get('state', 'unknown')
        if worktree and worktree not in tree_paths:
            elsewhere += 1
            continue
        updated = agent.get('updatedAt')
        at = updated / 1000 if isinstance(updated, (int, float)) else None
        print(f"agent {sid} kind={agent.get('kind', '?')} harness={agent.get('agent', '?')} state={state} "
              f"age={age(NOW - at) if at else '?'} worktree={worktree or '?'} title={agent.get('title', '')!r}")
        if worktree: bindings.setdefault(worktree, []).append(f'{sid}:{state}')
        snap['agents'][sid] = {'sig': state, 'at': at, 'state': state, 'title': agent.get('title', ''),
                               'worktree': worktree, 'harness': agent.get('agent', '?')}
    if elsewhere: print(f'({elsewhere} agent(s) in other repos are left out)')

    print(f'\n=== ORCHESTRATION ({orch}) ===')
    statuses, claims = {}, []
    if orch.is_dir():
        for path in sorted(orch.glob('STATUS-*.md')):
            slug = path.stem.removeprefix('STATUS-')
            status = read_status(path)
            statuses.setdefault(status['worktree'], []).append(slug)
            claims += [f'{slug}: {claim}' for claim in status['claims']]
            print(f"STATUS {path.stem} worktree={status['worktree']} state={status['state']} age={age(NOW - status['at'])} lines={status['lines']}")
            for line in status['tail']: print('    ' + line)
            for claim in status['claims']: print('    CLAIM ' + claim)
            if slug != 'orchestrator':
                snap['workers'][slug] = {'sig': status['last'], 'at': status['at'], 'state': status['state'],
                                         'last': status['last'], 'lines': status['lines'], 'worktree': status['worktree'],
                                         'new_lines': status['log']}
        for path in sorted(orch.glob('BRIEF-*.md')):
            fields = [line for line in path.read_text(errors='replace').splitlines() if line.startswith(('mode:', 'merge:'))]
            print('BRIEF ' + path.stem + ' ' + ' '.join(fields))
        for path in sorted(orch.glob('lock-*')):
            if not path.is_dir(): continue
            owner_file = path / 'owner'
            owner = owner_file.read_text().strip() if owner_file.exists() else '?'
            made = path.stat().st_mtime
            print(f'LOCK {path.name} owner={owner} age={age(NOW - made)}')
            snap['locks'][path.name] = {'sig': owner, 'at': made, 'owner': owner}
        done = orch / 'done'
        if done.is_dir():
            snap['done'] = sorted(path.name for path in done.iterdir())
            for name in snap['done'][-5:]: print('done/' + name)
    else:
        print('no orchestration directory yet')

    print('\n=== WORKTREES ===')
    main_checkout = trees[0]['worktree'] if trees else None
    for fields in trees:
        path = fields['worktree']
        branch = fields.get('branch', '(detached)').removeprefix('refs/heads/')
        head = fields.get('HEAD', '')[:9]
        if not Path(path).is_dir():
            print(f'worktree {path} [{branch}] MISSING ON DISK')
            snap['worktrees'][path] = {'sig': 'missing', 'branch': branch, 'head': head, 'dirty': None}
            needs.append(f'worktree {path} [{branch}] is missing on disk')
            continue
        code, dirty, error = run(['git', 'status', '--porcelain'], path)
        _, counts, _ = run(['git', 'rev-list', '--left-right', '--count', '@{u}...HEAD'], path)
        ab = counts.split()
        ahead = f'behind={ab[0]} ahead={ab[1]}' if len(ab) == 2 else 'no-upstream'
        dirty_lines = dirty.splitlines() if not code else []
        print(f'worktree {path} [{branch}] head={head} dirty={len(dirty_lines) if not code else "UNKNOWN"} {ahead}')
        for line in dirty_lines[:10]: print('    ' + line)
        if code: print('    ' + error)
        bound_agents, bound_status = bindings.get(path, []), statuses.get(path, [])
        print(f'    BIND agents={",".join(bound_agents) or ("UNKNOWN" if partial else "none")} status={",".join(bound_status) or "none"}')
        digest = hashlib.sha1(dirty.encode()).hexdigest()[:10]
        newest = max((os.path.getmtime(os.path.join(path, line[3:].split(' -> ')[-1].strip('"')))
                      for line in dirty_lines if os.path.exists(os.path.join(path, line[3:].split(' -> ')[-1].strip('"')))), default=None)
        snap['worktrees'][path] = {'sig': f'{head}|{digest}', 'at': newest, 'branch': branch, 'head': head,
                                   'dirty': len(dirty_lines), 'agents': bound_agents, 'status': bound_status}
        if dirty_lines and path == main_checkout:
            needs.append(f'main checkout {path}: {len(dirty_lines)} dirty path(s); bound only if a CLAIM line covers each'
                         + (f' ({len(claims)} CLAIM line(s) above)' if claims else ' (no CLAIM line found)'))
        elif dirty_lines and not bound_agents and not bound_status and not partial:
            needs.append(f'worktree {path} [{branch}]: {len(dirty_lines)} dirty path(s), no agent and no STATUS: unbound')
        if not bound_status and path != main_checkout:
            unmanaged.append(f'worktree {path} [{branch}] dirty={len(dirty_lines)} agents={",".join(bound_agents) or ("UNKNOWN" if partial else "none")}')
    _, stashes, _ = run(['git', 'stash', 'list'], root)
    print('stashes:', len(stashes.splitlines()))

    print('\n=== PULL REQUESTS (open) ===')
    prs_known = False
    if args.no_prs:
        print('left out (--no-prs)')
    else:
        code, prs, error = run(['gh', 'pr', 'list', '--state', 'open', '--json',
                                'number,headRefName,headRefOid,title,url,statusCheckRollup,mergeable'], root)
        if code:
            print('PR inventory unavailable: ' + (error or prs))
        else:
            prs_known = True
            for pr in json.loads(prs):
                tally = {}
                for check in pr.get('statusCheckRollup') or []:
                    result = (check.get('conclusion') or check.get('state') or check.get('status') or 'PENDING').upper()
                    kind = 'ok' if result in ('SUCCESS', 'NEUTRAL', 'SKIPPED') else 'failing' if result in (
                        'FAILURE', 'ERROR', 'TIMED_OUT', 'CANCELLED', 'ACTION_REQUIRED', 'STARTUP_FAILURE') else 'pending'
                    tally[kind] = tally.get(kind, 0) + 1
                checks = ' '.join(f'{count} {kind}' for kind, count in sorted(tally.items())) or 'none'
                sha = (pr.get('headRefOid') or '')[:9]
                print(f"PR #{pr['number']} [{pr['headRefName']}] @{sha} {pr['title']} mergeable={pr['mergeable']} checks={checks} {pr['url']}")
                snap['prs'][str(pr['number'])] = {'sig': f"{sha}|{checks}|{pr['mergeable']}", 'branch': pr['headRefName'],
                                                  'checks': checks, 'title': pr['title'], 'head': sha}
                if tally.get('failing'):
                    needs.append(f"PR #{pr['number']} [{pr['headRefName']}]: checks {checks}")

    # ---- what changed since the last tick ----------------------------------
    before, snapshot_file = None, state_dir / 'snapshot.json'
    if snapshot_file.is_file():
        try:
            before = json.loads(snapshot_file.read_text(encoding='utf-8'))
        except (ValueError, OSError) as e:
            print(f'\nlast snapshot unreadable ({e}); treated as a first tick')
    empty = {'agents': {}, 'workers': {}, 'locks': {}, 'worktrees': {}, 'prs': {}, 'done': []}
    old = before or empty
    news = []
    # Agents are compared only between two ticks that both had the inventory: a tick without
    # it must not report every agent as gone, nor the next one report them all as new.
    new, changed, gone = carry(snap['agents'], old.get('agents', {}))
    if agents_known and old.get('agents_known', True):
        for sid in new: news.append(f"agent {sid} appeared: state={snap['agents'][sid]['state']} title={snap['agents'][sid]['title']!r}")
        for sid in changed: news.append(f"agent {sid}: {old['agents'][sid].get('state')} -> {snap['agents'][sid]['state']} title={snap['agents'][sid]['title']!r}")
        for sid in gone: news.append(f"agent {sid} is no longer listed (was {old['agents'][sid].get('state')}, title={old['agents'][sid].get('title', '')!r})" + (': UNKNOWN, inventory truncated' if truncated else ''))
    elif not agents_known and before is not None and old.get('agents_known', True):
        news.append('Orca inventory lost since the last tick: agents are not compared, their state is UNKNOWN')
    elif agents_known and before is not None:
        news.append('Orca inventory is back: agents are listed again, and compared from the next tick')
    snap['agents_known'] = agents_known
    new, changed, gone = carry(snap['workers'], old.get('workers', {}))
    for slug, row in snap['workers'].items():
        log = row.pop('new_lines')
        seen = old.get('workers', {}).get(slug, {}).get('lines', 0) if slug not in new else 0
        fresh = log[seen:] if len(log) >= seen else log
        if before is not None and (slug in new or fresh):
            news.append(f"worker {slug}: {'new, ' if slug in new else ''}{len(fresh)} new status line(s), state {row['state']}")
            news += [f'    {line}' for line in fresh[-6:]]
    for slug in gone:
        where = 'moved to done/' if any(name == f'STATUS-{slug}.md' for name in snap['done']) else 'STATUS file gone'
        news.append(f"worker {slug}: {where} (was {old['workers'][slug].get('state')})")
    new, changed, gone = carry(snap['locks'], old.get('locks', {}))
    for name in new: news.append(f"lock {name} taken by {snap['locks'][name]['owner']}")
    for name in changed: news.append(f"lock {name}: owner {old['locks'][name].get('owner')} -> {snap['locks'][name]['owner']}")
    for name in gone: news.append(f"lock {name} released (was held by {old['locks'][name].get('owner')})")
    new, changed, gone = carry(snap['worktrees'], old.get('worktrees', {}))
    for path in new: news.append(f"worktree {path} [{snap['worktrees'][path]['branch']}] appeared")
    for path in changed:
        was, row = old['worktrees'][path], snap['worktrees'][path]
        parts = []
        if was.get('head') != row['head']: parts.append(f"head {was.get('head')} -> {row['head']}")
        if was.get('dirty') != row['dirty']: parts.append(f"dirty {was.get('dirty')} -> {row['dirty']}")
        news.append(f"worktree {path} [{row['branch']}]: {', '.join(parts) or 'the set of dirty paths changed'}")
    for path in gone: news.append(f"worktree {path} [{old['worktrees'][path].get('branch')}] removed")
    if prs_known and (before is None or old.get('prs_known')):
        new, changed, gone = carry(snap['prs'], old.get('prs', {}))
        for number in new: news.append(f"PR #{number} [{snap['prs'][number]['branch']}] opened: {snap['prs'][number]['title']}")
        for number in changed: news.append(f"PR #{number} [{snap['prs'][number]['branch']}]: head {snap['prs'][number]['head']}, checks {snap['prs'][number]['checks']}")
        for number in gone: news.append(f"PR #{number} [{old['prs'][number].get('branch')}] is no longer open: merged or closed")
    else:
        carry(snap['prs'], old.get('prs', {}))
    snap['prs_known'] = prs_known
    for name in sorted(set(snap['done']) - set(old.get('done', []))):
        if before is not None: news.append(f'done/{name} added')

    in_progress = []
    for slug, row in sorted(snap['workers'].items()):
        line = f"{slug} · {row['state']} · {row['last'] or 'no status line yet'} · last line {age(NOW - row['at'])} ago"
        if row['state'] in ('BLOCKED', 'FAILED', 'DONE'):
            needs.append(f'worker {line}')
        elif row['state'] not in TERMINAL and NOW - row['at'] > stale:
            needs.append(f"worker {line}: silent for more than {args.stale_min} min")
        else:
            in_progress.append(line)
    live = set(snap['workers'])
    for name, row in sorted(snap['locks'].items()):
        if row['owner'] not in live:
            needs.append(f"lock {name}: owner {row['owner']} has no STATUS file · held {age(NOW - row['at'])}")
        elif NOW - row['at'] > stale:
            needs.append(f"lock {name} held by {row['owner']} for {age(NOW - row['at'])}")
    for sid, row in sorted(snap['agents'].items()):
        if not statuses.get(row['worktree']):
            unmanaged.append(f"agent {sid} · {row['state']} for {age(NOW - row['since'])} · {row['title']!r} · {row['worktree'] or '?'}")

    print('\n=== SINCE LAST TICK ===')
    if before is None:
        print('first tick: no earlier snapshot, so nothing to compare with')
    else:
        print(f"last tick: {stamp(before['time'])}, {age(NOW - before['time'])} ago")
        for line in news or ['nothing changed']: print(line)

    lines = ['# Watch digest', '',
             f'tick: {stamp(NOW)} · previous tick: ' + (f"{stamp(before['time'])} ({age(NOW - before['time'])} ago)" if before else 'none'),
             '', 'Written by `inspect.py` at each tick. Candidates only: the binding rules of the skill decide what is an alert.']
    for title, rows in (('Needs you', needs),
                        ('New since last tick', news if before else ['first tick: nothing to compare with']),
                        ('In progress', in_progress), ('Unmanaged', unmanaged)):
        lines += ['', f'## {title}', ''] + ([f'- {row}' if not row.startswith('    ') else f'  - {row.strip()}' for row in rows] or ['- none'])
    text = '\n'.join(lines) + '\n'
    print('\n=== DIGEST ===')
    print(text.split('\n', 5)[5].strip())
    if args.no_save:
        print('\n(--no-save: snapshot and digest not written)')
    else:
        try:
            state_dir.mkdir(parents=True, exist_ok=True)
            (state_dir / 'digest.md').write_text(text, encoding='utf-8')
            (state_dir / 'snapshot.json').write_text(json.dumps(snap, indent=1), encoding='utf-8')
            print(f'\ndigest: {state_dir / "digest.md"}')
        except OSError as e:
            print(f'\ncould not write the snapshot and digest in {state_dir}: {e}. The next tick will have nothing to compare with.')
    print('\n=== END ===')


if __name__ == '__main__':
    main(sys.argv[1:])
