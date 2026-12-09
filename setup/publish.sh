#!/bin/sh
# Publishes wiki changes: checks, commits and pushes the data folder, then installs the
# rules if they changed. The steer skill runs it after every wiki write.
#
#   sh setup/publish.sh [--data <dir>] "<gist>" [<path>...]
#
# <path>: the wiki files this write changed, relative to the data folder. Only these are
# committed, so a page another session is still editing stays out. With no paths, only
# commits not yet pushed are pushed.
# The data folder: --data <dir>, $STEER_DATA, then the folder ~/.claude/steering links to.
#
# Steps: scan the gist and the paths (steer.py scan) and the budgets (steer.py size);
# commit "docs(wiki): <gist>"; pull --rebase; run sync.sh when rules/steering.md differs
# from the installed copy; push. A rebase conflict is aborted and reported (exit 1).
# Offline or no remote: the commit stays local and the next run pushes it (exit 0).
set -eu
repo=$(cd "$(dirname "$0")/.." && pwd)
claude=${CLAUDE_HOME:-$HOME/.claude}
die() { echo "publish: $1" >&2; exit 1; }
usage() { sed -n '2,15p' "$0" | sed 's/^# \{0,1\}//'; exit "$1"; }

data=${STEER_DATA:-}
case "${1:-}" in
  --data) [ $# -ge 2 ] || usage 2; data=$2; shift 2 ;;
  -h|--help) usage 0 ;;
esac
[ $# -ge 1 ] || usage 2
gist=$1; shift
[ -n "$data" ] || data=$claude/steering
[ -e "$data/.git" ] || die "$data is not a git repo"
cd "$data"
# a sandbox user or a broken .git makes every git call fail; say so instead of "nothing to publish"
err=$(git status --porcelain 2>&1 >/dev/null) || die "git cannot read $data: $(echo "$err" | head -1)"
py=python; command -v python >/dev/null 2>&1 || py=python3
steer() { $py -I "$repo/skill/steer.py" --wiki "$data" "$@"; }
# never wait for a password prompt: a session would hang
export GIT_TERMINAL_PROMPT=0 GCM_INTERACTIVE=never

# 50-char subject: "docs(wiki): " is 12
subject="docs(wiki): $(printf '%s' "$gist" | tr '\n' ' ' | cut -c1-38)"

changed=
for p in "$@"; do
  [ -n "$(git status --porcelain -- "$p")" ] && changed="$changed $p"
done
upstream=$(git rev-parse --abbrev-ref --symbolic-full-name '@{u}' 2>/dev/null || true)
ahead=0
[ -n "$upstream" ] && ahead=$(git rev-list --count "$upstream..HEAD")
if [ -z "$changed" ] && [ "$ahead" -eq 0 ]; then echo "nothing to publish"; exit 0; fi

if [ -n "$changed" ]; then
  tmp=$(mktemp)
  printf '%s\n' "$subject" > "$tmp"
  # shellcheck disable=SC2086  # wiki paths have no spaces
  steer scan "$tmp" $changed >/dev/null || { steer scan "$tmp" $changed; rm -f "$tmp"; die "paraphrase the lines above; nothing committed"; }
  rm -f "$tmp"
  steer --summary "$data/rules/steering.md" size >/dev/null || die "over budget, run: steer.py size; nothing committed"
  # shellcheck disable=SC2086
  git add -- $changed
  # shellcheck disable=SC2086
  git commit -q -m "$subject" -- $changed
fi

pushed=0
if [ -z "$upstream" ]; then
  echo "publish: no remote; commit kept local"
elif ! git fetch -q 2>/dev/null; then
  echo "publish: offline; $(git rev-list --count "$upstream..HEAD") commit(s) kept local, the next publish pushes them"
else
  if ! git rebase -q --autostash "$upstream" >/dev/null 2>&1; then
    git rebase --abort 2>/dev/null || true
    die "conflict with the remote; rebase aborted, commit kept local. Resolve by hand: cd $data && git pull --rebase"
  fi
  if git push -q 2>/dev/null; then pushed=1; else
    echo "publish: push failed; $(git rev-list --count "$upstream..HEAD") commit(s) kept local, the next publish pushes them"
  fi
fi

if [ -d "$claude" ] && ! cmp -s "$data/rules/steering.md" "$claude/rules/steering.md"; then
  sh "$repo/setup/sync.sh" --data "$data" >/dev/null && echo "publish: rules installed (sync.sh)"
fi
[ "$pushed" -eq 1 ] && echo "publish: pushed to $upstream"
exit 0
