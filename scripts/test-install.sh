#!/bin/sh
# Test install.sh against a temporary HOME. It never touches the real home folder.
set -eu

REPO=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd -P)
TMP=$(mktemp -d "${TMPDIR:-/tmp}/mstack-test.XXXXXX")
trap 'rm -rf "$TMP"' EXIT
export HOME="$TMP/home"
unset CODEX_HOME XDG_CONFIG_HOME 2>/dev/null || true
mkdir -p "$HOME"

fails=0
ok() { printf 'ok    %s\n' "$1"; }
bad() { printf 'FAIL  %s\n' "$1"; fails=$((fails + 1)); }
check() { # description, then a command that must succeed
  what=$1; shift
  if "$@" >/dev/null 2>&1; then ok "$what"; else bad "$what"; fi
}
install() { sh "$REPO/install.sh" "$@" </dev/null; }
is_link_to_repo() { [ -L "$1" ] && [ "$(readlink "$1")" = "$REPO/skills/$(basename "$1")" ]; }
count() { find "$1" -mindepth 1 -maxdepth 1 | wc -l | tr -d ' '; }
SKILLS=$(for d in "$REPO"/skills/*/; do [ -f "${d}SKILL.md" ] && basename "$d"; done | wc -l | tr -d ' ')

# 1. No harness: nothing to do, nothing created.
out=$(install)
check "no harness found: says so" sh -c 'printf "%s" "$1" | grep -q "No agent harness found"' sh "$out"
check "no harness found: home untouched" [ "$(count "$HOME")" = 0 ]

# 2. Detection: only harnesses that exist are set up.
mkdir -p "$HOME/.claude" "$HOME/.agents" "$HOME/.codex" "$HOME/.cursor"
install --dry-run >/dev/null
check "dry run creates nothing" [ ! -e "$HOME/.claude/skills" ]
install >/dev/null
check "claude: all skills linked" [ "$(count "$HOME/.claude/skills")" = "$SKILLS" ]
check "agents: all skills linked" [ "$(count "$HOME/.agents/skills")" = "$SKILLS" ]
check "cursor: all skills linked" [ "$(count "$HOME/.cursor/skills")" = "$SKILLS" ]
check "codex's own folder skipped when the shared folder exists" [ ! -e "$HOME/.codex/skills" ]
check "gemini not set up when not found" [ ! -e "$HOME/.gemini" ]
check "links point at the repo" is_link_to_repo "$HOME/.claude/skills/curate-doc"
check "linked skill is readable" [ -f "$HOME/.claude/skills/curate-doc/SKILL.md" ]

# 3. Idempotent.
before=$(ls -la "$HOME/.claude/skills")
out=$(install)
check "second run changes nothing" [ "$before" = "$(ls -la "$HOME/.claude/skills")" ]
check "second run reports already linked" sh -c 'printf "%s" "$1" | grep -q "already linked"' sh "$out"

# 4. A folder that is not ours is never overwritten without --force.
rm "$HOME/.claude/skills/curate-doc"
mkdir "$HOME/.claude/skills/curate-doc"
echo mine > "$HOME/.claude/skills/curate-doc/SKILL.md"
out=$(install)
check "foreign folder kept" [ "$(cat "$HOME/.claude/skills/curate-doc/SKILL.md")" = mine ]
check "foreign folder reported as skipped" sh -c 'printf "%s" "$1" | grep -q "skip    curate-doc"' sh "$out"
install --force --dry-run >/dev/null
check "--force --dry-run keeps the foreign folder" [ "$(cat "$HOME/.claude/skills/curate-doc/SKILL.md")" = mine ]
install --force >/dev/null
check "--force replaces it with the link" is_link_to_repo "$HOME/.claude/skills/curate-doc"
check "--force keeps the old folder in the backup" sh -c 'grep -rqx mine "$HOME"/.mstack/backup/*/claude/curate-doc/SKILL.md'

# 5. A link that reaches the repo through another folder is accepted as installed.
rm "$HOME/.cursor/skills/orca-report"
ln -s "$HOME/.agents/skills/orca-report" "$HOME/.cursor/skills/orca-report"
out=$(install --harness cursor)
check "chained link left in place" [ "$(readlink "$HOME/.cursor/skills/orca-report")" = "$HOME/.agents/skills/orca-report" ]
check "chained link reported" sh -c 'printf "%s" "$1" | grep -q "already reaches this repo"' sh "$out"

# 6. --copy, then back to links.
install --harness cursor --copy >/dev/null
check "--copy makes real folders" [ -d "$HOME/.cursor/skills/curate-doc" ]
check "--copy does not leave links" [ ! -L "$HOME/.cursor/skills/curate-doc" ]
check "--copy marks its folders" [ -f "$HOME/.cursor/skills/curate-doc/.mstack-copy" ]
check "--copy copies scripts" [ -f "$HOME/.cursor/skills/orca-reorder-tabs/orca_tabs.py" ]
install --harness cursor --copy >/dev/null
check "--copy twice still works" [ -f "$HOME/.cursor/skills/curate-doc/SKILL.md" ]
install --harness cursor >/dev/null
check "link mode replaces mstack's copies" is_link_to_repo "$HOME/.cursor/skills/curate-doc"

# 7. Explicit harness and skill selection.
install --harness gemini --skill curate-doc,orca-report >/dev/null
check "--harness sets up a harness that was not found" is_link_to_repo "$HOME/.gemini/skills/curate-doc"
check "--skill installs only the named skills" [ "$(count "$HOME/.gemini/skills")" = 2 ]
check "unknown harness is refused" sh -c '! sh "$1/install.sh" --harness nope </dev/null' sh "$REPO"
check "unknown skill is refused" sh -c '! sh "$1/install.sh" --skill nope </dev/null' sh "$REPO"

# 8. Uninstall removes only what mstack installed.
mkdir "$HOME/.claude/skills/someone-elses"
echo theirs > "$HOME/.claude/skills/someone-elses/SKILL.md"
rm "$HOME/.agents/skills/orca-request-close"
mkdir "$HOME/.agents/skills/orca-request-close"
echo mine > "$HOME/.agents/skills/orca-request-close/SKILL.md"
install --uninstall --dry-run >/dev/null
check "uninstall dry run removes nothing" is_link_to_repo "$HOME/.claude/skills/curate-doc"
install --uninstall >/dev/null
install --uninstall --harness gemini >/dev/null
check "uninstall removes mstack's links" [ ! -e "$HOME/.claude/skills/curate-doc" ]
check "uninstall keeps other skills" [ "$(cat "$HOME/.claude/skills/someone-elses/SKILL.md")" = theirs ]
check "uninstall keeps a same-named folder that is not ours" [ "$(cat "$HOME/.agents/skills/orca-request-close/SKILL.md")" = mine ]
check "uninstall leaves the chained link" [ -L "$HOME/.cursor/skills/orca-report" ]
check "uninstall empties gemini" [ "$(count "$HOME/.gemini/skills")" = 0 ]
check "the repo's skills are untouched" [ -f "$REPO/skills/curate-doc/SKILL.md" ]

# 9. A skill that changed name: what an earlier install left under the old name goes away.
rm -rf "$HOME/.claude" "$HOME/.agents" "$HOME/.cursor" "$HOME/.gemini" "$HOME/.codex" "$HOME/.mstack"
mkdir -p "$HOME/.claude/skills" "$HOME/.agents/skills" "$HOME/.cursor/skills"
ln -s "$REPO/skills/watch-workers" "$HOME/.agents/skills/watch-workers"            # mstack's own old link
ln -s "../../.agents/skills/watch-workers" "$HOME/.claude/skills/watch-workers"    # a link through the shared folder
ln -s "$REPO/skills/curate-docs" "$HOME/.agents/skills/curate-docs"
ln -s "$REPO/skills/orca-curate-doc" "$HOME/.agents/skills/orca-curate-doc"     # a later name of the same skill
ln -s "$REPO/skills/orca-revise-doc-lite" "$HOME/.agents/skills/orca-revise-doc-lite"
ln -s "../../.agents/skills/orca-revise-doc-lite" "$HOME/.claude/skills/orca-revise-doc-lite"
ln -s "$REPO/skills/mine-conversation" "$HOME/.agents/skills/mine-conversation"   # a prefix taken back
ln -s "../../.agents/skills/mine-conversation" "$HOME/.claude/skills/mine-conversation"
mkdir "$HOME/.cursor/skills/watch-workers"                                         # someone's own folder
echo mine > "$HOME/.cursor/skills/watch-workers/SKILL.md"
install --dry-run >/dev/null
check "old name: dry run removes nothing" [ -L "$HOME/.agents/skills/watch-workers" ]
out=$(install)
check "old name: mstack's old link is removed" [ ! -L "$HOME/.agents/skills/watch-workers" ]
check "old name: the new name is linked" is_link_to_repo "$HOME/.agents/skills/orca-watch-workers"
check "old name: a second renamed skill is handled too" sh -c '[ ! -L "$1/curate-docs" ] && [ -f "$1/curate-doc/SKILL.md" ]' sh "$HOME/.agents/skills"
check "old name: a link through another harness folder is removed" [ ! -L "$HOME/.claude/skills/watch-workers" ]
check "old name: a skill renamed twice loses both old names" sh -c '[ ! -L "$1/curate-docs" ] && [ ! -L "$1/orca-curate-doc" ]' sh "$HOME/.agents/skills"
check "old name: a dropped prefix is handled in both folders" sh -c '[ ! -L "$1/.agents/skills/orca-revise-doc-lite" ] && [ ! -L "$1/.claude/skills/orca-revise-doc-lite" ] && [ -f "$1/.claude/skills/revise-doc-lite/SKILL.md" ]' sh "$HOME"
check "old name: a prefix taken back is handled in both folders" sh -c '[ ! -L "$1/.agents/skills/mine-conversation" ] && [ ! -L "$1/.claude/skills/mine-conversation" ] && [ -f "$1/.agents/skills/orca-mine-conversation/SKILL.md" ] && [ -f "$1/.claude/skills/orca-mine-conversation/resolve.py" ]' sh "$HOME"
check "old name: the new name resolves there" [ -f "$HOME/.claude/skills/orca-watch-workers/SKILL.md" ]
check "old name: removal is reported" sh -c 'printf "%s" "$1" | grep -q "remove  watch-workers (renamed to orca-watch-workers)"' sh "$out"
check "old name: a folder that is not ours is kept" [ "$(cat "$HOME/.cursor/skills/watch-workers/SKILL.md")" = mine ]
check "old name: no dangling link is left" sh -c '[ -z "$(find "$1/.claude/skills" "$1/.agents/skills" "$1/.cursor/skills" -type l ! -exec test -e {} \; -print)" ]' sh "$HOME"
install --force >/dev/null
check "old name: --force moves a folder that is not ours to the backup" sh -c '[ ! -e "$1/.cursor/skills/watch-workers" ] && grep -rqx mine "$1"/.mstack/backup/*/cursor/watch-workers/SKILL.md' sh "$HOME"
ln -s "$REPO/skills/watch-workers" "$HOME/.agents/skills/watch-workers"
mkdir "$HOME/.cursor/skills/curate-docs"
echo "installed by mstack" > "$HOME/.cursor/skills/curate-docs/.mstack-copy"
install --uninstall >/dev/null
check "old name: uninstall removes mstack's old link" [ ! -L "$HOME/.agents/skills/watch-workers" ]
check "old name: uninstall removes mstack's old copy" [ ! -e "$HOME/.cursor/skills/curate-docs" ]
check "old name: uninstall removes the new name too" [ ! -e "$HOME/.agents/skills/orca-watch-workers" ]

# 10. A skill that left mstack: what an earlier install left under its names goes away.
rm -rf "$HOME/.claude" "$HOME/.agents" "$HOME/.cursor" "$HOME/.mstack"
mkdir -p "$HOME/.claude/skills" "$HOME/.agents/skills" "$HOME/.cursor/skills"
GONE=orca-open-in-obsidian
check "removed skill: it is not in the repo" [ ! -e "$REPO/skills/$GONE" ]
ln -s "$REPO/skills/$GONE" "$HOME/.agents/skills/$GONE"                   # mstack's own link, now dangling
ln -s "../../.agents/skills/$GONE" "$HOME/.claude/skills/$GONE"           # a link through the shared folder
ln -s "$REPO/skills/orca-obsidian" "$HOME/.agents/skills/orca-obsidian"   # an earlier name of the same skill
mkdir "$HOME/.cursor/skills/$GONE"                                        # someone's own folder
echo mine > "$HOME/.cursor/skills/$GONE/SKILL.md"
install --dry-run >/dev/null
check "removed skill: dry run removes nothing" [ -L "$HOME/.agents/skills/$GONE" ]
install --skill orca-report >/dev/null
check "removed skill: a --skill selection leaves it" [ -L "$HOME/.agents/skills/$GONE" ]
out=$(install)
check "removed skill: mstack's link is removed" [ ! -L "$HOME/.agents/skills/$GONE" ]
check "removed skill: a link through another harness folder is removed" [ ! -L "$HOME/.claude/skills/$GONE" ]
check "removed skill: its earlier name is removed too" [ ! -L "$HOME/.agents/skills/orca-obsidian" ]
check "removed skill: removal is reported" sh -c 'printf "%s" "$1" | grep -q "remove  orca-open-in-obsidian (no longer in mstack)"' sh "$out"
check "removed skill: a folder that is not ours is kept" [ "$(cat "$HOME/.cursor/skills/$GONE/SKILL.md")" = mine ]
check "removed skill: no dangling link is left" sh -c '[ -z "$(find "$1/.claude/skills" "$1/.agents/skills" "$1/.cursor/skills" -type l ! -exec test -e {} \; -print)" ]' sh "$HOME"
check "removed skill: the other skills are linked" [ "$(count "$HOME/.agents/skills")" = "$SKILLS" ]
install --force >/dev/null
check "removed skill: --force still keeps a folder that is not ours" [ "$(cat "$HOME/.cursor/skills/$GONE/SKILL.md")" = mine ]
ln -s "$REPO/skills/$GONE" "$HOME/.agents/skills/$GONE"
mkdir "$HOME/.claude/skills/open-in-obsidian"
echo "installed by mstack" > "$HOME/.claude/skills/open-in-obsidian/.mstack-copy"
install --uninstall >/dev/null
check "removed skill: uninstall removes mstack's link" [ ! -L "$HOME/.agents/skills/$GONE" ]
check "removed skill: uninstall removes mstack's copy" [ ! -e "$HOME/.claude/skills/open-in-obsidian" ]
check "removed skill: uninstall keeps a folder that is not ours" [ "$(cat "$HOME/.cursor/skills/$GONE/SKILL.md")" = mine ]

echo
if [ "$fails" -eq 0 ]; then echo "install test passed"; else echo "install test failed: $fails"; exit 1; fi
