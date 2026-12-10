# Side-by-side review in Orca

The last step before a new version of a document replaces the old one: the user sees both versions side by side in an Orca diff tab, then keeps the new one or has the old one put back. `orca-revise-doc-heavy` ends with this step. `curate-doc` and `revise-doc-lite` end with it too when they run in Orca, and run it the same way.

`review_in_orca.py` is in the folder of the `orca-revise-doc-heavy` skill (the folder that holds this file): give its full path when you run it. It needs Python 3 (`python3`; where that command does not exist, `python`, when it is Python 3), `git` and the `orca` command.

## What you need

- `<doc>`: the document, still holding its old version.
- `<new>`: a file holding the finished new version, beside the document (`<name>.new.<ext>`, or the candidate).
- `<backup folder>`: where the old version is kept: `/tmp/<the calling skill's name>/`. On a system with no `/tmp`, or where it cannot be written, use the folder of the same name under the OS temp folder (`$TMPDIR`, `%TEMP%`); the script prints where the old version went.

The new version is finished before this step. This step changes no wording.

## Steps

1. **Open the diff.**

   ```sh
   python3 review_in_orca.py open <doc> <new> --backup-dir <backup folder> --focus
   ```

   The script copies the old version to the backup folder, then does one of two things and says which:

   - **The document is tracked by git, has no uncommitted change, and its repo is an Orca workspace.** The new version is written over the document and left uncommitted. Orca opens the document's own diff (`orca file diff <doc>`): old on one side, new on the other.
   - **Anything else** (no git repo, an untracked file, a document that already has uncommitted changes, a repo Orca does not know). The document is not touched. Its old version is committed in the script's review folder, a scratch git repo; the new version is written over that copy, and Orca opens that diff.

   `--focus` brings the user to the tab. Leave it out when no user is waiting to look: the tab then opens in the background.

2. **Ask the user**: keep the new version, or put the old one back. Say where the old version is. Then end your turn; nothing is decided until the user answers.

3. **Do what the user said.**

   ```sh
   python3 review_in_orca.py keep <doc>       # the new version stays, or is written over the document
   python3 review_in_orca.py restore <doc>    # the old version is back, byte for byte
   ```

   - `keep` deletes `<new>`: the document now holds it. If the user edited the text in the diff tab, what is kept is the text as edited, and the script says so.
   - `restore` leaves `<new>` where it is, so that it can be fixed and shown again.
   - Never commit the document yourself: committing stays the user's step.

## When the user's word was given before

The user said in advance to replace the document, or no user is there to ask (you are a worker): run `open` without `--focus`, then `keep`, and say in your report where the old version is. After `keep` the script has nothing more to restore from: putting the old version back means copying the backup over the document.

## Failure handling

| What happens | Do |
| --- | --- |
| `open` ends with exit code 3 and says the review folder is not an Orca project | Orca shows only files of its own workspaces. Ask the user whether the review folder may be added to Orca: it is one project, added once, reused for every such review, and it appears in Orca's sidebar. On yes, run the same `open` again with `--register`. On no, show the output of `diff -u <backup> <new>` in the conversation and ask the same question: keep, or put the old one back. |
| `open` ends with exit code 3 for another reason (Orca is not running, the `orca` command is missing) | The review is open all the same: `keep` and `restore` work. Show the output of `diff -u <backup> <new>` in the conversation and ask the same question. |
| `open` says a review is already open for this document | An earlier review was never settled. Run `status <doc>`, tell the user, and settle it with `keep` or `restore` before opening a new one. |
| `keep` says the document changed since the review opened | Someone edited the document meanwhile. Write nothing. Show the user both, and ask. |
| `restore` says the backup is missing or is no longer the old version | Write nothing from it. The old version is the committed one: the script prints the `git checkout` command. |
| The script refuses its state folder | Another user owns it or can write to it. Do not work around it: tell the user. |

## Where things are

| What | Where | Moved with |
| --- | --- | --- |
| Old versions | the backup folder you pass; by default `orca-doc-review` in `/tmp`, or in the OS temp folder where there is no `/tmp` or it cannot be written (cleared at restart) | `--backup-dir`, `ORCA_DOC_REVIEW_DIR` |
| The review folder (scratch git repo) | `orca-doc-review` in the user's state folder | `ORCA_DOC_REVIEW_REPO` |
| Which reviews are open | `orca-doc-review-state` in the user's state folder, private to the user | `ORCA_DOC_REVIEW_STATE` |
