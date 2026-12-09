#!/bin/sh
# Installs the steer skill for Claude Code and Codex on this machine. Run again after any
# change in this repo or in the data folder's rules/steering.md.
#
#   sh setup/sync.sh --init <dir>   first run: create your wiki (the data folder) from the
#                                   starter pages in wiki/, as a new git repo, then install
#   sh setup/sync.sh [--data <dir>] install or update
#   sh setup/sync.sh --check        list what would change, write nothing (exit 1 if anything would);
#                                   with --init <dir>, preview a first install
#   sh setup/sync.sh --migrate      when ~/.claude/steering is already a plain folder: copy its
#                                   archive/, local/ and .state.json into the data folder (never
#                                   overwriting), keep the old folder as steering.bak-<time>, link
#   sh setup/sync.sh --no-profile   leave ~/.claude/CLAUDE.md and the output style out of Codex
#
# The data folder is your own wiki (keep it private). Found in this order: --data <dir>,
# $STEER_DATA, the folder ~/.claude/steering links to, then ../steering-skill-data.
#
# What it does:
#   ~/.claude/steering          -> link to the data folder (a junction on Windows)
#   ~/.claude/skills/steer/     <- skill/ (SKILL.md, steer.py, agents/)
#   ~/.codex/skills/steer/      <- the same, if ~/.codex exists
#   ~/.claude/rules/steering.md <- <data>/rules/steering.md
#   ~/.codex/AGENTS.md          <- the same rules between steer:begin and steer:end markers, and
#                                  ~/.claude/CLAUDE.md plus the active output style between
#                                  profile:begin and profile:end (skip with --no-profile);
#                                  the rest of that file is kept
#   git core.hooksPath          -> setup/hooks in this repo (the pre-commit privacy scan)
# CLAUDE_HOME and CODEX_HOME override ~/.claude and ~/.codex.
set -eu
repo=$(cd "$(dirname "$0")/.." && pwd)
claude=${CLAUDE_HOME:-$HOME/.claude}
codex=${CODEX_HOME:-$HOME/.codex}

usage() { sed -n '2,16p' "$0" | sed 's/^# \{0,1\}//'; exit "$1"; }
die() { echo "sync: $1" >&2; exit 1; }

mode=install data=${STEER_DATA:-} init= check=0 profile=1
while [ $# -gt 0 ]; do
  case "$1" in
    --check) check=1 ;;
    --migrate) mode=--migrate ;;
    --no-profile) profile=0 ;;
    --data) [ $# -ge 2 ] || usage 2; data=$2; shift ;;
    --init) [ $# -ge 2 ] || usage 2; init=$2; shift ;;
    -h|--help) usage 0 ;;
    *) usage 2 ;;
  esac
  shift
done
[ "$check" -eq 1 ] && [ "$mode" = "--migrate" ] && die "--check and --migrate together: run --check alone first"
[ "$check" -eq 1 ] && mode=--check

blocks="steer profile"   # marked blocks this script owns in ~/.codex/AGENTS.md
check_markers() {
  f=$codex/AGENTS.md
  [ -f "$f" ] || return 0
  for n in $blocks; do
    # each begin needs its own end after it, no nesting; else the replace would drop text
    # markers must stand alone on their line: the replace drops whole marker lines
    awk -v n="$n" '$0 ~ n ":(begin|end)" && $0 !~ "^[ \t]*<!-- " n ":(begin|end) -->[ \t]*$" {bad=1}
         $0 ~ "<!-- " n ":begin -->" {if(open)bad=1; open=1} $0 ~ "<!-- " n ":end -->" {if(!open)bad=1; open=0}
         END{exit (bad||open)}' "$f" || die "$f has unmatched, misordered or inline $n:begin/$n:end markers; fix them by hand"
  done
}

check_markers   # before --init writes anything

shown=   # the data path to print when it differs from the folder read (--check --init)
if [ -n "$init" ]; then
  [ -e "$init" ] && die "$init already exists; use --data $init"
  if [ "$mode" = "--check" ]; then
    echo "data: would create $init from the starter pages"
    data=$repo/wiki shown=$init
  else
    cp -r "$repo/wiki" "$init"
    git -C "$init" init -q
    echo "data: created $init from the starter pages; commit it to a private repo"
    data=$init
  fi
fi
if [ -z "$data" ] && [ -L "$claude/steering" ] && [ -f "$claude/steering/rules/steering.md" ]; then data=$claude/steering; fi
if [ -z "$data" ] && [ -d "$repo/../steering-skill-data" ]; then data=$repo/../steering-skill-data; fi
[ -n "$data" ] || die "no data folder: run with --init <dir> to create one, or --data <dir>"
[ -f "$data/rules/steering.md" ] || die "$data has no rules/steering.md; is it a steering data folder?"
data=$(cd "$data" && pwd)
shown=${shown:-$data}

changes=0
unlinked=0
note() { changes=$((changes + 1)); echo "$1"; }
on_windows() { case "$(uname -s)" in MINGW*|MSYS*|CYGWIN*) return 0;; esac; return 1; }
# pwd -W gives the Windows path on Git Bash, so /tmp and %TEMP% compare equal
real() { (cd "$1" && { pwd -W 2>/dev/null || pwd -P; }); }
same_dir() { [ -d "$1" ] && [ "$(real "$1")" = "$(real "$2")" ]; }

link_data() {
  dest=$claude/steering
  if same_dir "$dest" "$data"; then return; fi
  if [ -L "$dest" ]; then
    note "steering: relink $dest -> $shown"
    [ "$mode" = "--check" ] && return
    rm -f "$dest" 2>/dev/null || MSYS_NO_PATHCONV=1 cmd /c rmdir "$(cygpath -w "$dest")"
  elif [ -e "$dest" ]; then
    if [ "$mode" != "--migrate" ]; then
      note "steering: $dest is a plain folder; run with --migrate"
      unlinked=1
      return
    fi
    # pages that differ from the data folder stay only in the backup: list them
    diff -rq "$dest" "$data" 2>/dev/null | grep -e "^Only in $dest" -e "^Files $dest" | grep -v '\.state\.json' \
      | sed 's/^/steering: differs, check the backup: /' || true
    for part in archive local; do
      [ -d "$dest/$part" ] || continue
      (cd "$dest/$part" && find . -type f | sed 's|^\./||') | while read -r f; do
        if cmp -s "$dest/$part/$f" "$data/$part/$f"; then :
        elif [ -e "$data/$part/$f" ]; then echo "steering: kept data copy, skipped $part/$f"
        else mkdir -p "$(dirname "$data/$part/$f")"; cp "$dest/$part/$f" "$data/$part/$f"; fi
      done
    done
    if [ -f "$dest/.state.json" ] && [ ! -e "$data/.state.json" ]; then cp "$dest/.state.json" "$data/"; fi
    bak="$dest.bak-$(date +%Y%m%d-%H%M%S)"
    mv "$dest" "$bak"
    echo "steering: old folder kept as $bak; delete it after checking"
  fi
  note "steering: link $dest -> $shown"
  [ "$mode" = "--check" ] && return
  mkdir -p "$claude"
  if on_windows; then
    MSYS_NO_PATHCONV=1 cmd /c mklink /J "$(cygpath -w "$dest")" "$(cygpath -w "$data")" >/dev/null
  else
    ln -s "$data" "$dest"
  fi
}

put_skill() {
  dest=$1/skills/steer
  [ -d "$1" ] || return 0
  tmp=$(mktemp -d)
  cp "$repo/skill/SKILL.md" "$repo/skill/steer.py" "$tmp/"
  cp -r "$repo/skill/agents" "$tmp/"
  real "$repo" > "$tmp/repo-path"   # SKILL.md: where to edit the skill and run sync.sh
  if ! diff -r "$tmp" "$dest" >/dev/null 2>&1; then
    note "skill: update $dest"
    if [ "$mode" != "--check" ]; then rm -rf "$dest"; mkdir -p "$(dirname "$dest")"; cp -r "$tmp" "$dest"; fi
  fi
  rm -rf "$tmp"
}

put_file() {
  if ! cmp -s "$1" "$2"; then
    note "rules: update $2"
    if [ "$mode" != "--check" ]; then mkdir -p "$(dirname "$2")"; cp "$1" "$2"; fi
  fi
}

# put_block <file> <name> <content>: replace the named block where it stands, or append it
put_block() {
  t=$(mktemp)
  if grep -q "<!-- $2:begin -->" "$1"; then
    awk -v n="$2" -v src="$3" '$0 ~ "<!-- " n ":begin -->" {while ((getline l < src) > 0) print l; skip=1; next}
      skip && $0 ~ "<!-- " n ":end -->" {skip=0; next} !skip' "$1" > "$t"
  else
    { if [ -s "$1" ]; then cat "$1"; echo; fi; cat "$3"; } > "$t"
  fi
  mv "$t" "$1"
}

# the file of the output style named in settings.json (outputStyle), if it is a custom one
active_style() {
  s=$(sed -n 's/.*"outputStyle"[[:space:]]*:[[:space:]]*"\([^"]*\)".*/\1/p' "$claude/settings.json" 2>/dev/null | head -1)
  [ -n "$s" ] || return 0
  for f in "$claude"/output-styles/*.md; do
    [ -f "$f" ] || continue
    awk -v s="$s" '{sub(/\r$/, "")} NR == 1 && $0 != "---" {exit} NR > 1 && $0 == "---" {exit}
      NR > 1 && sub(/^name:[ \t]*/, "") && $0 == s {found = 1; exit} END {exit !found}' "$f" && { echo "$f"; return 0; }
  done
  return 0
}

put_codex_rules() {
  [ -d "$codex" ] || return 0
  dest=$codex/AGENTS.md
  work=$(mktemp) steer=$(mktemp) prof=$(mktemp)
  if [ -f "$dest" ]; then cp "$dest" "$work"; fi
  {
    echo "<!-- steer:begin -->"
    echo "<!-- Written by steering-skill setup/sync.sh from the data folder's rules/steering.md; edit there. -->"
    cat "$data/rules/steering.md"
    echo "<!-- steer:end -->"
  } > "$steer"
  put_block "$work" steer "$steer"
  if [ "$profile" -eq 1 ] && [ -f "$claude/CLAUDE.md" ]; then
    style=$(active_style)
    {
      echo "<!-- profile:begin -->"
      echo "<!-- Written by steering-skill setup/sync.sh from ~/.claude/CLAUDE.md${style:+ and the output style in $(basename "$style")}; edit those, then run sync.sh. -->"
      cat "$claude/CLAUDE.md"
      if [ -n "$style" ]; then echo; awk 'NR == 1 && /^---/ {fm = 1; next} fm && /^---/ {fm = 0; next} !fm' "$style"; fi
      echo "<!-- profile:end -->"
    } > "$prof"
    put_block "$work" profile "$prof"
  fi
  put_file "$work" "$dest"
  rm -f "$work" "$steer" "$prof"
}

hooks() {
  if [ "$(git -C "$repo" config core.hooksPath || true)" != "setup/hooks" ]; then
    note "git: core.hooksPath -> setup/hooks"
    [ "$mode" = "--check" ] || git -C "$repo" config core.hooksPath setup/hooks
  fi
}

link_data
put_skill "$claude"
put_skill "$codex"
[ -d "$claude" ] && put_file "$data/rules/steering.md" "$claude/rules/steering.md"
put_codex_rules
if [ -d "$repo/.git" ]; then hooks; fi
[ "$changes" -eq 0 ] && echo "in sync"
[ "$mode" = "--check" ] && [ "$changes" -gt 0 ] && exit 1
exit "$unlinked"
