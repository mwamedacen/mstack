#!/bin/sh
# mstack installer: put the skills of this repo into each agent harness's skills folder.
# POSIX sh; no dependency beyond the standard utilities.
set -eu

usage() {
  cat <<'EOF'
Usage: ./install.sh [options]

Links every skill of this repo into the skills folder of each agent harness
found on this machine, and says which harnesses it set up.

Options:
  --harness LIST   Only these harnesses, comma-separated (see --list). A harness
                   named here is set up even when it was not detected.
  --skill LIST     Only these skills, comma-separated. Default: all.
  --copy           Copy the skills instead of linking them (for a harness or a
                   sandbox that does not follow symlinks). Re-run to refresh.
  --dry-run        Print what would be done and change nothing.
  --uninstall      Remove what this installer put in place, and nothing else.
  --force          Replace a skill folder that mstack did not install. The
                   existing one is moved to ~/.mstack/backup/<time>/, never deleted.
                   Without --force such a folder is left alone (and you are
                   asked, when the terminal is interactive).
  --list           Show the harnesses, their skills folders and the skills, then exit.
  -h, --help       Show this help.

Safe to run again: a skill already installed is left as it is.

A skill that changed name: what an earlier install left under the old name is
removed (a link to this repo, a copy this installer made, or a link that now
leads nowhere). Anything else under the old name is left alone, or moved to the
backup folder with --force.

A skill that left mstack: its link or copy is removed the same way, when all
skills are installed or uninstalled (no --skill). A folder under its name that
mstack did not install is always left alone, even with --force.
EOF
}

# ---- where things are ------------------------------------------------------

REPO=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd -P)
SRC_ROOT="$REPO/skills"
MARKER=".mstack-copy"

# Skills that changed name: "old:new", space-separated, where new is the name the skill has
# today (a skill renamed twice has one entry per old name). A link or copy that an earlier
# install left under the old name is removed when the new name is installed or uninstalled.
RENAMED="watch-workers:orca-watch-workers curate-docs:curate-doc orca-curate-doc:curate-doc mine-conversation:orca-mine-conversation orca-revise-doc-lite:revise-doc-lite orca-shutdown-request:orca-request-close orca-shutdown-worker:orca-close-worker orca-tab-order:orca-reorder-tabs"
# Skills that left the repo, under every name they were installed with, space-separated.
# A link or copy that an earlier install left under such a name is removed on install and
# on uninstall. Nothing replaces it, so a folder mstack did not install is never moved.
REMOVED="orca-open-in-obsidian orca-obsidian open-in-obsidian"
CONFIG="${XDG_CONFIG_HOME:-$HOME/.config}"

# name | skills folder | folder whose presence means the harness is installed | label
harness_table() {
  cat <<EOF
claude|$HOME/.claude/skills|$HOME/.claude|Claude Code
agents|$HOME/.agents/skills|$HOME/.agents|shared folder read by Codex and other harnesses
codex|${CODEX_HOME:-$HOME/.codex}/skills|${CODEX_HOME:-$HOME/.codex}|Codex (its own folder)
cursor|$HOME/.cursor/skills|$HOME/.cursor|Cursor
gemini|$HOME/.gemini/skills|$HOME/.gemini|Gemini CLI
antigravity|$HOME/.gemini/antigravity/skills|$HOME/.gemini/antigravity|Antigravity
opencode|$CONFIG/opencode/skills|$CONFIG/opencode|OpenCode
pi|$HOME/.pi/agent/skills|$HOME/.pi|Pi
factory|$HOME/.factory/skills|$HOME/.factory|Factory
kiro|$HOME/.kiro/skills|$HOME/.kiro|Kiro
EOF
}

# ---- options ---------------------------------------------------------------

MODE=link
ACTION=install
DRY=0
FORCE=0
HARNESSES=
SKILLS=
LIST=0

while [ $# -gt 0 ]; do
  case "$1" in
    --harness) [ $# -ge 2 ] || { echo "--harness needs a value" >&2; exit 2; }; HARNESSES="$2"; shift 2 ;;
    --harness=*) HARNESSES="${1#--harness=}"; shift ;;
    --skill) [ $# -ge 2 ] || { echo "--skill needs a value" >&2; exit 2; }; SKILLS="$2"; shift 2 ;;
    --skill=*) SKILLS="${1#--skill=}"; shift ;;
    --copy) MODE=copy; shift ;;
    --dry-run) DRY=1; shift ;;
    --uninstall) ACTION=uninstall; shift ;;
    --force) FORCE=1; shift ;;
    --list) LIST=1; shift ;;
    -h|--help) usage; exit 0 ;;
    *) echo "Unknown option: $1" >&2; usage >&2; exit 2 ;;
  esac
done

[ -d "$SRC_ROOT" ] || { echo "No skills folder at $SRC_ROOT" >&2; exit 1; }

all_skills() {
  for d in "$SRC_ROOT"/*/; do
    [ -f "${d}SKILL.md" ] && basename "$d"
  done
}

if [ -n "$SKILLS" ]; then
  SKILL_LIST=$(printf '%s' "$SKILLS" | tr ',' '\n')
  for s in $SKILL_LIST; do
    [ -f "$SRC_ROOT/$s/SKILL.md" ] || { echo "No such skill: $s" >&2; exit 2; }
  done
else
  SKILL_LIST=$(all_skills)
fi

if [ "$LIST" -eq 1 ]; then
  echo "Harnesses:"
  harness_table | while IFS='|' read -r name dir probe label; do
    if [ -d "$probe" ]; then found="found"; else found="not found"; fi
    printf '  %-12s %-10s %s  (%s)\n' "$name" "$found" "$dir" "$label"
  done
  echo "Skills:"
  for s in $(all_skills); do echo "  $s"; done
  exit 0
fi

# ---- which harnesses -------------------------------------------------------

if [ -n "$HARNESSES" ]; then
  TARGETS=
  for h in $(printf '%s' "$HARNESSES" | tr ',' '\n'); do
    line=$(harness_table | grep "^$h|" || true)
    [ -n "$line" ] || { echo "Unknown harness: $h (see --list)" >&2; exit 2; }
    TARGETS="$TARGETS$line
"
  done
else
  # Every harness found. Codex reads the shared ~/.agents/skills folder, so its
  # own folder is skipped when the shared one is set up, to avoid listing a skill twice.
  TARGETS=$(harness_table | while IFS='|' read -r name dir probe label; do
    [ -d "$probe" ] || continue
    if [ "$name" = codex ] && [ -d "$HOME/.agents" ]; then continue; fi
    printf '%s|%s|%s|%s\n' "$name" "$dir" "$probe" "$label"
  done)
fi

if [ -z "$TARGETS" ]; then
  echo "No agent harness found under $HOME. Name one with --harness (see --list)."
  exit 0
fi

# ---- helpers ---------------------------------------------------------------

say() { printf '%s\n' "$*"; }
run() {
  if [ "$DRY" -eq 1 ]; then return 0; fi
  "$@"
}
resolved() { (CDPATH= cd -P -- "$1" 2>/dev/null && pwd -P) || true; }

# What is at $1, for the source folder $2: none | ours-link | ours-copy | via-link | foreign
state_of() {
  dest=$1; src=$2
  if [ -L "$dest" ]; then
    if [ "$(readlink "$dest")" = "$src" ]; then echo ours-link
    elif [ "$(resolved "$dest")" = "$src" ]; then echo via-link
    else echo foreign; fi
  elif [ -d "$dest" ]; then
    if [ -f "$dest/$MARKER" ]; then echo ours-copy; else echo foreign; fi
  elif [ -e "$dest" ]; then echo foreign
  else echo none; fi
}

# Where a chain of links ends, whether or not the end exists.
chain_end() {
  p=$1; hops=0
  while [ -L "$p" ] && [ "$hops" -lt 16 ]; do
    t=$(readlink "$p")
    case "$t" in /*) p=$t ;; *) p="$(dirname "$p")/$t" ;; esac
    hops=$((hops + 1))
  done
  d=$(resolved "$(dirname "$p")")
  if [ -n "$d" ]; then printf '%s/%s\n' "$d" "$(basename "$p")"; else printf '%s\n' "$p"; fi
}

# True when $1 is the place of the skill $2 in the skills folder of some harness.
is_harness_slot() {
  harness_table | while IFS='|' read -r _n slot_dir _p _l; do
    slot=$(resolved "$slot_dir")
    [ -n "$slot" ] && [ "$1" = "$slot/$2" ] && echo yes
  done | grep -q yes
}

# What is at $1, the place of a skill under its old name $2:
# none | ours-link | ours-copy | stale-link | foreign
old_state_of() {
  dest=$1; old=$2; oldsrc="$SRC_ROOT/$old"
  if [ -L "$dest" ]; then
    if [ "$(readlink "$dest")" = "$oldsrc" ]; then echo ours-link; return; fi
    if [ ! -e "$dest" ]; then
      # A link that leads nowhere: ours if it led to this repo, directly or through
      # the same skill in another harness's folder.
      end=$(chain_end "$dest")
      if [ "$end" = "$oldsrc" ] || is_harness_slot "$end" "$old"; then echo stale-link; return; fi
    fi
    echo foreign
  elif [ -d "$dest" ]; then
    if [ -f "$dest/$MARKER" ]; then echo ours-copy; else echo foreign; fi
  elif [ -e "$dest" ]; then echo foreign
  else echo none; fi
}

# Deal with what an earlier install left in folder $2 under the name $1, which no skill of
# this repo has any more. $3: harness name. $4: why, for the message. $5: "replaced" when
# another name took its place (then --force moves a folder that is not ours to the backup).
clean_gone_name() {
  old=$1
  [ -e "$SRC_ROOT/$old" ] && return 0
  old_dest="$2/$old"
  case "$(old_state_of "$old_dest" "$old")" in
    none) ;;
    ours-link|stale-link)
      say "  remove  $old ($4)"; run rm -f "$old_dest"; old_n=$((old_n + 1)) ;;
    ours-copy)
      say "  remove  $old ($4)"; run rm -rf "$old_dest"; old_n=$((old_n + 1)) ;;
    foreign)
      if [ "$5" = replaced ] && [ "$ACTION" = install ] && [ "$FORCE" -eq 1 ]; then
        say "  backup  $old -> $BACKUP_ROOT/$3/$old ($4)"
        run mkdir -p "$BACKUP_ROOT/$3"
        run mv "$old_dest" "$BACKUP_ROOT/$3/$old"
        old_n=$((old_n + 1))
      else
        say "  leave   $old ($4; not installed by mstack)"
      fi ;;
  esac
}

# The old names of skill $1, in folder $2 ($3: harness name).
clean_old_name() {
  for pair in $RENAMED; do
    [ "${pair#*:}" = "$1" ] || continue
    clean_gone_name "${pair%%:*}" "$2" "$3" "renamed to $1" replaced
  done
}

# The names of skills that left the repo, in folder $1 ($2: harness name).
clean_removed() {
  for gone in $REMOVED; do
    clean_gone_name "$gone" "$1" "$2" "no longer in mstack" removed
  done
}

STAMP=$(date +%Y%m%d-%H%M%S)
BACKUP_ROOT="$HOME/.mstack/backup/$STAMP"

confirm() {
  # $1: question. True when --force, or when a person answers yes.
  [ "$FORCE" -eq 1 ] && return 0
  [ "$DRY" -eq 1 ] && return 1
  if [ -t 0 ] && [ -t 1 ]; then
    printf '%s [y/N] ' "$1"
    read -r answer || answer=
    case "$answer" in y|Y|yes|YES) return 0 ;; esac
  fi
  return 1
}

put() {
  # $1 src, $2 dest
  if [ "$MODE" = link ]; then
    run ln -s "$1" "$2"
  else
    run cp -R "$1" "$2"
    run sh -c 'printf "%s\n" "$1" > "$2"' sh "installed by mstack from $1" "$2/$MARKER"
  fi
}

remove_ours() {
  # $1 dest, $2 state (ours-link | ours-copy)
  if [ "$2" = ours-link ]; then run rm -f "$1"; else run rm -rf "$1"; fi
}

# ---- do it -----------------------------------------------------------------

[ "$DRY" -eq 1 ] && say "Dry run: nothing is changed."

SUMMARY=
SKIPPED_TOTAL=0
OLDIFS=$IFS
IFS='
'
for target in $TARGETS; do
  IFS='|' read -r name dir probe label <<EOF
$target
EOF
  IFS=$OLDIFS
  done_n=0; kept_n=0; skipped_n=0; old_n=0
  say ""
  say "$name ($label): $dir"
  if [ "$ACTION" = install ] && [ ! -d "$dir" ]; then
    say "  create $dir"
    run mkdir -p "$dir"
  fi
  # Skills that left the repo: only when every skill is handled, not for a --skill selection.
  if [ -z "$SKILLS" ] && [ -d "$dir" ]; then clean_removed "$dir" "$name"; fi
  for skill in $SKILL_LIST; do
    src="$SRC_ROOT/$skill"
    dest="$dir/$skill"
    state=$(state_of "$dest" "$src")
    [ -d "$dir" ] && clean_old_name "$skill" "$dir" "$name"
    if [ "$ACTION" = uninstall ]; then
      case "$state" in
        ours-link|ours-copy) say "  remove  $skill"; remove_ours "$dest" "$state"; done_n=$((done_n + 1)) ;;
        none) ;;
        via-link) say "  leave   $skill (a link mstack did not create; it points to this repo through another folder)"; kept_n=$((kept_n + 1)) ;;
        *) say "  leave   $skill (not installed by mstack)"; kept_n=$((kept_n + 1)) ;;
      esac
      continue
    fi
    case "$state" in
      none)
        say "  $MODE    $skill"; put "$src" "$dest"; done_n=$((done_n + 1)) ;;
      ours-link)
        if [ "$MODE" = link ]; then say "  ok      $skill (already linked)"; kept_n=$((kept_n + 1))
        else say "  copy    $skill (replaces mstack's link)"; remove_ours "$dest" "$state"; put "$src" "$dest"; done_n=$((done_n + 1)); fi ;;
      ours-copy)
        if [ "$MODE" = copy ]; then say "  copy    $skill (refreshes mstack's copy)"
        else say "  link    $skill (replaces mstack's copy)"; fi
        remove_ours "$dest" "$state"; put "$src" "$dest"; done_n=$((done_n + 1)) ;;
      via-link)
        say "  ok      $skill (already reaches this repo through $(readlink "$dest"))"; kept_n=$((kept_n + 1)) ;;
      foreign)
        if confirm "  $dest exists and was not installed by mstack. Move it to the backup folder and replace it?"; then
          say "  backup  $skill -> $BACKUP_ROOT/$name/$skill"
          run mkdir -p "$BACKUP_ROOT/$name"
          run mv "$dest" "$BACKUP_ROOT/$name/$skill"
          say "  $MODE    $skill"; put "$src" "$dest"; done_n=$((done_n + 1))
        else
          say "  skip    $skill (exists and is not mstack's; use --force to move it aside and replace it)"
          skipped_n=$((skipped_n + 1))
        fi ;;
    esac
  done
  SKIPPED_TOTAL=$((SKIPPED_TOTAL + skipped_n))
  old_note=
  if [ "$old_n" -gt 0 ]; then old_note=", $old_n old name(s) removed"; fi
  if [ "$ACTION" = uninstall ]; then
    SUMMARY="$SUMMARY
  $name: $done_n removed, $kept_n left in place$old_note"
  else
    SUMMARY="$SUMMARY
  $name: $done_n installed, $kept_n already in place, $skipped_n skipped$old_note"
  fi
  IFS='
'
done
IFS=$OLDIFS

say ""
if [ "$ACTION" = uninstall ]; then
  say "Uninstall summary:$SUMMARY"
  [ -d "$HOME/.mstack/backup" ] && say "Folders moved aside by --force are in $HOME/.mstack/backup; move one back to restore it."
else
  say "Harnesses set up:$SUMMARY"
  [ "$SKIPPED_TOTAL" -gt 0 ] && say "$SKIPPED_TOTAL skill folder(s) were left alone because mstack did not install them. Run with --force to move them aside and replace them."
  [ "$MODE" = link ] && say "Skills are links to $SRC_ROOT: keep this folder, and run ./install.sh again if you move it."
fi
[ "$DRY" -eq 1 ] && say "Dry run: nothing was changed."
exit 0
