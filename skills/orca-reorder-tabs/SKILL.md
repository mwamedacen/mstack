---
name: orca-reorder-tabs
description: List or reorder the tabs of an Orca workspace (sort by numeric title prefix with coordinators first, put given tabs first, or swap two tabs). Use when the user asks to order, sort, move, swap or tidy Orca tabs. Orca's CLI has no command for this; the skill uses Orca's internal runtime RPC, and refuses on an Orca version it does not know.
---

# Reorder Orca tabs

List the tabs of an Orca workspace, or change their order: sort them, put given tabs first, or swap two.

Usage: `orca-reorder-tabs [list | sort | order <tab ids> | swap <A> <B>] [--worktree PATH] [--dry-run] [--allow-unknown-version]`

## When to use

- Use when the user asks to order, sort, move, swap or tidy the tabs of an Orca workspace.
- Not for closing, renaming or messaging tabs: this skill changes only the order.

## Inputs

- Python 3 (`python3`; where that command does not exist, `python`, when it is Python 3) and the `orca` command, with Orca running.
- `orca_tabs.py` is in this skill's folder: give its full path when you run it.
- Orca (1.4.x) has no CLI command to move tabs. Its runtime RPC does: `session.tabs.list` and `session.tabs.move` (kind `reorder`, with the group's full `tabOrder`). The script wraps them; it reads the socket and auth token from Orca's runtime file (`orca-runtime.json` in Orca's user-data folder, or the path in `ORCA_RUNTIME_FILE`) and never prints the token.
- The RPC is internal to Orca and was written for Orca 1.4.x. Before anything else the script reads the version of the running Orca (`status.get`) and checks that the methods it needs exist. On a version it does not know, or a missing method, it refuses: exit code 3, a message that says why, and nothing changed.

## Steps

1. Pick the command:

   ```sh
   python3 orca_tabs.py list                 # groups, positions, tab ids, titles
   python3 orca_tabs.py sort --dry-run       # preview: by numeric title prefix, coordinators/orchestrators first within a prefix
   python3 orca_tabs.py sort
   python3 orca_tabs.py order <id> <id> ...  # these first, in this order; the rest keep their order after
   python3 orca_tabs.py swap <idA> <idB>
   ```

   - `--worktree PATH` picks the Orca workspace, by path or as `id:<worktreeId>` (default: the one containing the current directory, found through `orca terminal list`).
   - Tab ids also come from `orca terminal list --include-visual-layouts --json` (`tabId`). Titles are the tab titles (`orca terminal rename` sets them); the sort reads a leading number such as « 1 · api · … ».

2. Run `--dry-run` first when the change is large, show the planned order, then apply.
3. The script verifies the new order after each move: read its result.
4. If the script refuses (exit code 3), stop: tell the user what it said, and offer the manual way given under Failure handling. Add `--allow-unknown-version` only when the user says to try on that Orca version; it skips the version check, and the methods are still checked.

Change only the order; never close, rename or message tabs from this skill.

## Output

For `list`: the groups, positions, tab ids and titles. For a change: the new order, in one short list, or the planned order after a `--dry-run`.

## Failure handling

| What happens | Do |
| --- | --- |
| The script refuses: the Orca version is not 1.4.x, or cannot be read | Nothing was changed. Tell the user the version the script found and that the skill knows Orca's runtime RPC only for 1.4.x. Offer the manual way: Orca's actions « Move active tab left / right » (`tab.moveLeft`, `tab.moveRight`) have no shortcut by default; the user binds them in Settings > Shortcuts. Run again with `--allow-unknown-version` only on the user's word. |
| The script refuses: a runtime method is missing | Orca's internal API changed. Nothing was changed, and `--allow-unknown-version` does not help. Say so, and offer the manual way. |
| Another call to the runtime RPC fails, or the runtime file or its socket cannot be read | It is an internal API of Orca and may change with Orca versions. Say so, and offer the manual way. |
| The script cannot find the workspace | Pass `--worktree PATH`, or `id:<worktreeId>`. |
| The order is not what was asked after a move | Report the order the script found; do not retry blindly. |
