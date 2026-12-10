#!/usr/bin/env python3
"""List and reorder Orca tabs through Orca's runtime RPC (no CLI command exists).

Usage:
  orca_tabs.py list [--worktree PATH]
  orca_tabs.py sort [--worktree PATH] [--dry-run]      # by title, numeric prefix first, coordinators first in each prefix
  orca_tabs.py order ID [ID ...] [--worktree PATH] [--dry-run]   # put these tabs first, in this order; the others keep their order after
  orca_tabs.py swap ID_A ID_B [--worktree PATH] [--dry-run]
  (any of them) [--allow-unknown-version]

PATH defaults to the current directory's Orca worktree. Tab ids come from `list`
(also `orca terminal list --include-visual-layouts --json`). The auth token is read
from Orca's runtime file (ORCA_RUNTIME_FILE, else Orca's user-data folder) and never printed.

The RPC is an internal API of Orca, written for and tested on Orca 1.4.x. Before any other
call the script checks the version of the running Orca and that the methods it needs exist,
and refuses with exit code 3, having changed nothing, when the version is not one it knows
or a method is missing. --allow-unknown-version (or ORCA_TABS_ALLOW_UNKNOWN_VERSION=1) skips
the version check only, for a user who chose to try a newer Orca; the methods are still checked.

Exit code: 0 done, 1 failed, 2 wrong usage, 3 refused (unknown Orca version or missing method).
"""
import json
import os
import re
import shlex
import socket
import subprocess
import sys
import time
import uuid

# Orca versions whose runtime RPC this script was written for and tested on.
KNOWN_VERSIONS = re.compile(r'1\.4\.\d+')
METHOD_LIST, METHOD_MOVE, METHOD_STATUS = 'session.tabs.list', 'session.tabs.move', 'status.get'
MANUAL = ('Nothing was changed. The manual way: Orca\'s actions « Move active tab left / right » '
          '(tab.moveLeft, tab.moveRight), which the user binds in Settings > Shortcuts.')


class RpcError(Exception):
    def __init__(self, method, error):
        self.method = method
        self.code = (error or {}).get('code') if isinstance(error, dict) else None
        super().__init__(json.dumps(error))


def refuse(message):
    """Stop before anything is changed, with the exit code that means « refused »."""
    print(f'refused: {message}\n{MANUAL}', file=sys.stderr)
    sys.exit(3)


def runtime_file():
    """Orca's runtime file: ORCA_RUNTIME_FILE, else Orca's user-data folder for this platform."""
    if os.environ.get('ORCA_RUNTIME_FILE'):
        return os.environ['ORCA_RUNTIME_FILE']
    home = os.path.expanduser('~')
    if sys.platform == 'darwin':
        folders = [os.path.join(home, 'Library', 'Application Support')]
    elif sys.platform.startswith('win'):
        folders = [os.environ.get('APPDATA', os.path.join(home, 'AppData', 'Roaming'))]
    else:
        folders = [os.environ.get('XDG_CONFIG_HOME', os.path.join(home, '.config'))]
    names = ['orca-dev', 'orca'] if os.environ.get('ORCA_DEV_REPO_ROOT') else ['orca']
    tried = [os.path.join(f, n, 'orca-runtime.json') for f in folders for n in names]
    for path in tried:
        if os.path.isfile(path):
            return path
    sys.exit('Orca runtime file not found (' + ', '.join(tried) + '); is Orca running? Set ORCA_RUNTIME_FILE to its path.')


def call(method, params):
    """One call to Orca's runtime RPC. Raises RpcError when Orca answers with an error."""
    path = runtime_file()
    try:
        with open(path, encoding='utf-8') as handle:
            meta = json.load(handle)
        ep = [t['endpoint'] for t in meta['transports'] if t['kind'] == 'unix'][0]
        token = meta['authToken']
    except (OSError, ValueError, KeyError, IndexError, TypeError) as error:
        sys.exit(f'cannot read a unix socket and a token from Orca\'s runtime file {path} '
                 f'({type(error).__name__}); its layout may have changed with this Orca version. ' + MANUAL)
    if not hasattr(socket, 'AF_UNIX'):
        sys.exit('this platform has no unix sockets. ' + MANUAL)
    s = socket.socket(socket.AF_UNIX)
    s.settimeout(20)
    try:
        s.connect(ep)
    except OSError as error:
        sys.exit(f'cannot reach Orca on its runtime socket ({error}); is Orca running? ' + MANUAL)
    rid = str(uuid.uuid4())
    s.sendall((json.dumps({'id': rid, 'authToken': token, 'method': method, 'params': params}) + '\n').encode())
    buf = b''
    while True:
        d = s.recv(65536)
        if not d:
            sys.exit('Orca socket closed')
        buf += d
        while b'\n' in buf:
            line, buf = buf.split(b'\n', 1)
            r = json.loads(line)
            if r.get('id') == rid:
                if not r.get('ok'):
                    raise RpcError(method, r.get('error'))
                return r['result']


def rpc(method, params):
    """A call that is expected to work: an error from Orca ends the script."""
    try:
        return call(method, params)
    except RpcError as error:
        if error.code == 'method_not_found':
            refuse(f'this Orca has no runtime method `{method}`: its internal API changed.')
        sys.exit(f'Orca error on {method}: {error}')


def has_method(method):
    """True when Orca knows `method`. Called with no parameters, so nothing can be acted on:
    a method that exists rejects the empty call as an invalid argument."""
    try:
        call(method, {})
    except RpcError as error:
        return error.code != 'method_not_found'
    return True


def orca_version():
    """The version of the running Orca, or None when it cannot be told."""
    try:
        version = call(METHOD_STATUS, {}).get('appVersion')
    except (RpcError, AttributeError):
        version = None
    return version if isinstance(version, str) and version else None


def preflight(changing, allow_unknown):
    """Check the Orca version and the methods before any call that matters. Refuses (exit 3)
    on a version this script does not know, or when a method it needs is missing."""
    version = orca_version()
    if not version or not KNOWN_VERSIONS.fullmatch(version):
        found = f'Orca {version}' if version else 'an Orca whose version could not be read'
        if not allow_unknown:
            refuse(f'{found} is running; this script uses Orca\'s internal runtime RPC and knows it only for '
                   f'Orca 1.4.x. To try all the same, on the user\'s word, add --allow-unknown-version.')
        print(f'warning: {found}; the runtime RPC is known only for Orca 1.4.x (--allow-unknown-version)', file=sys.stderr)
    missing = [m for m in ([METHOD_LIST, METHOD_MOVE] if changing else [METHOD_LIST]) if not has_method(m)]
    if missing:
        refuse(f'Orca {version or "(unknown version)"} has no runtime method ' + ', '.join(f'`{m}`' for m in missing)
               + ': its internal API changed.')


def worktree_selector(path):
    if path and path.startswith('id:'):
        return path
    path = os.path.realpath(path or os.getcwd())
    cli = shlex.split(os.environ.get('ORCA_CLI_COMMAND') or 'orca')
    try:
        out = subprocess.run(cli + ['terminal', 'list', '--json'], capture_output=True, text=True).stdout
        terminals = json.loads(out)['result']['terminals']
    except (OSError, ValueError, KeyError, TypeError) as error:
        sys.exit(f'cannot list Orca terminals with {shlex.join(cli)}: {error}; pass --worktree id:<worktreeId>')
    best = None
    for t in terminals:
        wp, wid = t.get('worktreePath'), t.get('worktreeId')
        if wp and wid and (path == os.path.realpath(wp) or path.startswith(os.path.realpath(wp) + os.sep)):
            if best is None or len(wp) > len(best[0]):
                best = (wp, wid)
    if not best:
        sys.exit(f'no Orca worktree with open terminals contains {path}; pass --worktree')
    return 'id:' + best[1]


def state(wt):
    r = rpc(METHOD_LIST, {'worktree': wt})
    titles = {}
    for t in r['tabs']:
        titles.setdefault(t.get('parentTabId') or t['id'], t.get('title') or '')
    return r['tabGroups'], titles


def show(groups, titles):
    for g in groups:
        print(f'group {g["id"]}')
        for n, t in enumerate(g['tabOrder']):
            print(f'  {n:2} {t}  {titles.get(t, "")}')


def sort_key(title):
    m = re.match(r'\s*(\d+)', title or '')
    prefix = int(m.group(1)) if m else 10**6
    coordinator = 0 if re.search(r'coordinator|orchestrator', title or '', re.I) else 1
    return (prefix, coordinator)


def apply(wt, group, new_order, titles, dry):
    if new_order == group['tabOrder']:
        print(f'group {group["id"]}: already in order')
        return
    print(f'group {group["id"]}: planned order')
    for n, t in enumerate(new_order):
        print(f'  {n:2} {t}  {titles.get(t, "")}')
    if dry:
        return
    rpc(METHOD_MOVE, {'worktree': wt, 'tabId': new_order[0], 'targetGroupId': group['id'],
                              'kind': 'reorder', 'tabOrder': new_order})
    for _ in range(10):
        time.sleep(0.5)
        groups, _ = state(wt)
        g2 = next(x for x in groups if x['id'] == group['id'])
        if g2['tabOrder'] == new_order:
            print('  applied and verified')
            return
    print('  move sent but the new order is not confirmed; run list')


def main(argv):
    dry = '--dry-run' in argv
    allow_unknown = '--allow-unknown-version' in argv or os.environ.get('ORCA_TABS_ALLOW_UNKNOWN_VERSION') == '1'
    argv = [a for a in argv if a not in ('--dry-run', '--allow-unknown-version')]
    path = None
    if '--worktree' in argv:
        i = argv.index('--worktree')
        path = argv[i + 1]
        del argv[i:i + 2]
    if not argv:
        print(__doc__)
        return 2
    cmd, ids = argv[0], argv[1:]
    if cmd not in ('list', 'sort', 'order', 'swap'):
        print(__doc__)
        return 2
    preflight(changing=cmd != 'list', allow_unknown=allow_unknown)
    wt = worktree_selector(path)
    groups, titles = state(wt)
    if cmd == 'list':
        show(groups, titles)
    elif cmd == 'sort':
        for g in groups:
            order = sorted(g['tabOrder'], key=lambda t: sort_key(titles.get(t, '')))  # stable: equal keys keep their order
            apply(wt, g, order, titles, dry)
    elif cmd in ('order', 'swap'):
        g = [x for x in groups if all(i in x['tabOrder'] for i in ids)]
        if len(g) != 1:
            sys.exit('the given tab ids are not all in one tab group; run list')
        g = g[0]
        if cmd == 'swap':
            if len(ids) != 2:
                sys.exit('swap takes two tab ids')
            a, b = ids
            order = [b if t == a else a if t == b else t for t in g['tabOrder']]
        else:
            order = ids + [t for t in g['tabOrder'] if t not in ids]
        apply(wt, g, order, titles, dry)
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
