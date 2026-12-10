#!/usr/bin/env python3
"""Show the old and the new version of a document side by side in an Orca diff tab,
then keep the new version or put the old one back.

Usage:
  review_in_orca.py open DOC NEW [--focus] [--backup-dir DIR] [--register]
  review_in_orca.py keep DOC
  review_in_orca.py restore DOC
  review_in_orca.py status DOC

open     DOC is the document as it is today; NEW is a file holding its new version.
         The old version is first copied to the backup folder. Then:
         - DOC is tracked by git with no uncommitted change, in a repo that is an Orca
           workspace: NEW is written over DOC and left uncommitted, and Orca opens DOC's diff.
         - anything else (no git repo, untracked, already modified, or a repo Orca does not
           know): DOC is not touched. Its old version is committed in the review folder, a
           git repo of this script's own; NEW is written over that copy, and Orca opens that
           diff. The review folder must be an Orca project: Orca only shows files of its own
           workspaces. --register adds it, once, with `orca repo add`; without it the script
           stops with exit code 3 and prints the command, so that the user is asked first.
         --focus brings the user to the tab; without it the tab opens in the background.
keep     The new version stays (first case) or is written over DOC (second case, with what
         the user may have edited in the tab). NEW is deleted: DOC now holds it.
restore  The old version is put back, byte for byte (first case); DOC was never touched
         (second case). NEW is left where it is, to be fixed.
status   Says whether a review is open for DOC, and how.

Folders, each with an environment variable to move it:
  backup folder  --backup-dir, else $ORCA_DOC_REVIEW_DIR, else orca-doc-review in /tmp (in the
                 OS temp folder where there is no /tmp or it cannot be written)
  review folder  $ORCA_DOC_REVIEW_REPO, else <user state folder>/orca-doc-review
  state folder   $ORCA_DOC_REVIEW_STATE, else <user state folder>/orca-doc-review-state
The state folder says which reviews are open. It is private to the user (mode 700) and the
script refuses one that another user owns or can write to, since `keep` and `restore` write
and delete files from what it says. A backup is used only if it still has the content the
script saved: a backup folder in a shared temp folder can be reached by other users.
The Orca command is `orca`, or $ORCA_CLI_COMMAND.

Exit code: 0 done, 1 failed, 2 wrong usage, 3 the diff tab could not be opened (the review is
still open: `keep` and `restore` work, and `open` with the same arguments tries again).
Python 3 standard library only.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import sys
import tempfile
import time

GIT_IDENTITY = {'GIT_AUTHOR_NAME': 'orca-doc-review', 'GIT_AUTHOR_EMAIL': 'orca-doc-review',
                'GIT_COMMITTER_NAME': 'orca-doc-review', 'GIT_COMMITTER_EMAIL': 'orca-doc-review'}


def run(argv, cwd=None, env=None):
    try:
        p = subprocess.run(argv, cwd=cwd, text=True, capture_output=True, timeout=60,
                           env={**os.environ, **(env or {})})
        return p.returncode, p.stdout.strip(), p.stderr.strip()
    except (OSError, subprocess.TimeoutExpired) as e:
        return 127, '', str(e)


def git(args, cwd):
    return run(['git'] + args, cwd, GIT_IDENTITY)


def orca_cli():
    command = os.environ.get('ORCA_CLI_COMMAND')
    return shlex.split(command) if command else ['orca']


def temp_root():
    """/tmp where there is one that can be written (unchanged on POSIX systems); else the OS
    temp folder, which honours TMPDIR, TEMP and TMP."""
    if os.name == 'posix' and os.path.isdir('/tmp') and os.access('/tmp', os.W_OK | os.X_OK):
        return Path('/tmp')
    return Path(tempfile.gettempdir())


def scratch_root():
    chosen = os.environ.get('ORCA_DOC_REVIEW_DIR')
    return Path(chosen).expanduser() if chosen else temp_root() / 'orca-doc-review'


def user_state():
    return Path(os.environ.get('XDG_STATE_HOME') or os.path.join(os.path.expanduser('~'), '.local', 'state'))


def review_repo():
    if os.environ.get('ORCA_DOC_REVIEW_REPO'):
        return Path(os.environ['ORCA_DOC_REVIEW_REPO']).expanduser()
    return user_state() / 'orca-doc-review'


def owned_dir(path, private=False):
    """Create `path` if needed and refuse it when another user owns it or can write to it."""
    path = Path(path)
    path.mkdir(parents=True, exist_ok=True, mode=0o700 if private else 0o755)
    info = os.lstat(path)
    # Owner and mode bits mean something on POSIX only: elsewhere the mode is made up by the
    # platform (every folder reads as writable by all), and the link test is what is left.
    posix = os.name == 'posix'
    if os.path.islink(path) or (posix and (info.st_uid != os.getuid() or info.st_mode & 0o022)):
        sys.exit(f'{path} is a link, belongs to another user, or can be written by others: not used. '
                 f'Fix its owner and mode (chmod go-w), or choose another folder.')
    if posix and private and info.st_mode & 0o077:
        os.chmod(path, 0o700)  # ours, but readable by others: close it
    return path


def state_dir():
    chosen = os.environ.get('ORCA_DOC_REVIEW_STATE')
    return owned_dir(Path(chosen).expanduser() if chosen else user_state() / 'orca-doc-review-state', private=True)


def key(doc):
    return hashlib.sha1(str(doc).encode()).hexdigest()[:12]


def state_file(doc):
    return state_dir() / f'{key(doc)}.json'


def load(doc):
    path = state_file(doc)
    return json.loads(path.read_text(encoding='utf-8')) if path.is_file() else None


def save(doc, state):
    path = state_file(doc)
    descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC | getattr(os, 'O_NOFOLLOW', 0), 0o600)
    with os.fdopen(descriptor, 'w', encoding='utf-8') as out:
        out.write(json.dumps(state, indent=1))


def trusted_backup(state):
    """The bytes of the old version, only if the backup still is what the script saved."""
    backup = Path(state['backup'])
    if backup.is_symlink() or not backup.is_file():
        return None
    data = backup.read_bytes()
    return data if hashlib.sha256(data).hexdigest() == state['old_sha'] else None


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def tracked_and_clean(doc):
    """The repo root when DOC is tracked by git and has no uncommitted change, else None."""
    code, top, _ = git(['rev-parse', '--show-toplevel'], doc.parent)
    if code: return None
    if git(['ls-files', '--error-unmatch', '--', str(doc)], doc.parent)[0]: return None
    code, dirty, _ = git(['status', '--porcelain', '--', str(doc)], doc.parent)
    return top if not code and not dirty else None


def open_tab(path, focus):
    """Ask Orca for the diff tab. Returns (opened, reason, not_a_workspace)."""
    code, out, err = run(orca_cli() + ['file', 'diff', str(path), '--json'] + (['--focus'] if focus else []),
                         cwd=str(Path(path).parent))
    try:
        answer = json.loads(out)
    except ValueError:
        return False, (err or out or f'{orca_cli()[0]} gave no answer').splitlines()[0], False
    if answer.get('ok') and answer.get('result', {}).get('opened'):
        return True, '', False
    error = answer.get('error', {})
    return False, error.get('message', str(answer)), error.get('code') == 'selector_not_found'


def copy_bytes(source, target):
    """Write the bytes of `source` over `target`, keeping the target's own permissions."""
    data = Path(source).read_bytes()
    with open(target, 'wb') as out:
        out.write(data)


def prepare_scratch(doc):
    """Commit DOC's old version in the review folder; return the path of that copy."""
    repo = review_repo()
    repo.mkdir(parents=True, exist_ok=True)
    if not (repo / '.git').exists():
        code, _, err = git(['init', '-q'], repo)
        if code: sys.exit(f'could not create the review folder {repo}: {err}')
        (repo / 'README.md').write_text(
            '# Document reviews\n\nScratch copies of documents under review, made by `review_in_orca.py`.\n'
            'Each folder holds one document: the commit is its old version, the uncommitted change its new one.\n'
            'Nothing here is the document itself. The folder can be deleted when no review is open.\n', encoding='utf-8')
        git(['add', 'README.md'], repo)
        git(['commit', '-q', '-m', 'Review folder'], repo)
    copy = repo / key(doc) / doc.name
    copy.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(doc, copy)
    git(['add', '--', str(copy)], repo)
    if git(['status', '--porcelain', '--', str(copy)], repo)[1]:
        code, _, err = git(['commit', '-q', '-m', f'Old version of {doc.name}', '--', str(copy)], repo)
        if code: sys.exit(f'could not commit the old version in {repo}: {err}')
    return copy


def cmd_open(args):
    doc, new = Path(args.doc).resolve(), Path(args.new).resolve()
    for path in (doc, new):
        if not path.is_file(): sys.exit(f'not a file: {path}')
    if doc == new: sys.exit('DOC and NEW are the same file: write the new version beside the document')
    state = load(doc)
    if state and state['new_sha'] != sha(new) and Path(state['shown']).is_file() and sha(state['shown']) != sha(new):
        sys.exit(f'a review is already open for {doc} with another new version: run keep or restore first')
    if not state:
        if sha(doc) == sha(new): sys.exit('the new version is identical to the document: nothing to review')
        backup_dir = owned_dir(Path(args.backup_dir) if args.backup_dir else scratch_root(), private=True)
        backup = backup_dir / f'{doc.stem}.{time.strftime("%Y%m%d-%H%M%S")}{doc.suffix}'
        # never over an existing file or through a link, and readable by the user only
        handle = os.open(backup, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, 'O_NOFOLLOW', 0), 0o600)
        with os.fdopen(handle, 'wb') as out:
            out.write(doc.read_bytes())
        state = {'doc': str(doc), 'new': str(new), 'backup': str(backup), 'old_sha': sha(doc), 'new_sha': sha(new),
                 'opened': False, 'mode': None, 'shown': None}
        if tracked_and_clean(doc):
            copy_bytes(new, doc)
            opened, reason, foreign = open_tab(doc, args.focus)
            if foreign:
                copy_bytes(backup, doc)  # the repo is not an Orca workspace: leave the document as it was
            else:
                state.update(mode='repo', shown=str(doc), opened=opened)
        if state['mode'] is None:
            copy = prepare_scratch(doc)
            copy_bytes(new, copy)
            state.update(mode='scratch', shown=str(copy))
        save(doc, state)
    if not state['opened']:
        opened, reason, foreign = open_tab(state['shown'], args.focus)
        if foreign and state['mode'] == 'scratch' and args.register:
            repo = review_repo()
            code, out, err = run(orca_cli() + ['repo', 'add', '--path', str(repo), '--json'])
            print(f'review folder added to Orca as a project: {repo}' if not code else f'could not add {repo} to Orca: {err or out}')
            opened, reason, foreign = open_tab(state['shown'], args.focus)
        state['opened'] = opened
        save(doc, state)
    else:
        reason = ''
    print(f'mode: {state["mode"]}' + (' (the document itself holds the new version, uncommitted)' if state['mode'] == 'repo'
                                      else ' (the document is untouched; the diff is on a copy in the review folder)'))
    print(f'old version: {state["backup"]}')
    print(f'diff shown on: {state["shown"]}')
    # the interpreter that runs this script: `python3` is not its name on every system
    script = f'{shlex.quote(sys.executable or "python3")} {shlex.quote(os.path.realpath(__file__))}'
    print(f'keep:    {script} keep {shlex.quote(str(doc))}')
    print(f'restore: {script} restore {shlex.quote(str(doc))}')
    if state['opened']:
        print('diff tab: opened in Orca' + (', in front of the user' if args.focus else ', in the background (not focused)'))
        return 0
    print(f'diff tab: NOT opened: {reason}')
    if state['mode'] == 'scratch' and not args.register:
        print(f'The review folder is not an Orca project yet. Ask the user, then run `open` again with --register, '
              f'or: {shlex.join(orca_cli())} repo add --path {shlex.quote(str(review_repo()))}')
    print(f'Until then, show the change another way: diff -u {shlex.quote(state["backup"])} {shlex.quote(state["new"])}')
    return 3


def need(doc):
    state = load(doc)
    if not state: sys.exit(f'no review is open for {doc}')
    return state


def cmd_keep(args):
    doc = Path(args.doc).resolve()
    state = need(doc)
    if state['mode'] == 'scratch':
        if sha(doc) != state['old_sha']:
            sys.exit(f'{doc} changed since the review opened: nothing written. Compare it with {state["shown"]}, then decide.')
        copy_bytes(state['shown'], doc)
        repo = review_repo()
        git(['add', '--', state['shown']], repo)
        git(['commit', '-q', '-m', f'Kept version of {doc.name}', '--', state['shown']], repo)
    edited = sha(doc) != state['new_sha']
    new = Path(state['new'])
    if new.is_file() and new != doc: new.unlink()
    state_file(doc).unlink()
    print(f'kept: {doc} holds the new version' + (' as edited during the review' if edited else '')
          + ('; it is uncommitted' if state['mode'] == 'repo' else ''))
    print(f'old version: {state["backup"]}')
    return 0


def cmd_restore(args):
    doc = Path(args.doc).resolve()
    state = need(doc)
    if state['mode'] == 'repo':
        old = trusted_backup(state)
        if old is None:
            sys.exit(f'the backup {state["backup"]} is missing or is no longer the old version: nothing written. '
                     f'The old version is the committed one: git checkout -- {shlex.quote(str(doc))}')
        with open(doc, 'wb') as out:
            out.write(old)
    else:
        git(['checkout', '-q', '--', state['shown']], review_repo())
    state_file(doc).unlink()
    print(f'restored: {doc} holds the old version' + ('' if state['mode'] == 'repo' else ' (it was never changed)'))
    print(f'new version, not applied: {state["new"]}')
    return 0


def cmd_status(args):
    doc = Path(args.doc).resolve()
    state = load(doc)
    if not state:
        print(f'no review is open for {doc}')
        return 0
    print(json.dumps(state, indent=1))
    return 0


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest='command', required=True)
    opener = commands.add_parser('open')
    opener.add_argument('doc'); opener.add_argument('new')
    opener.add_argument('--focus', action='store_true')
    opener.add_argument('--backup-dir')
    opener.add_argument('--register', action='store_true')
    opener.set_defaults(run=cmd_open)
    for name, function in (('keep', cmd_keep), ('restore', cmd_restore), ('status', cmd_status)):
        sub = commands.add_parser(name)
        sub.add_argument('doc')
        sub.set_defaults(run=function)
    args = parser.parse_args(argv)
    return args.run(args)


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
