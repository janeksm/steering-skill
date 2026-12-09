#!/bin/sh
# Tests for setup/publish.sh with a throwaway bare repo as the remote. Run: sh setup/test-publish.sh
set -u
here=$(cd "$(dirname "$0")" && pwd)
t=$(mktemp -d)
fails=0
fail() { echo "FAIL: $1"; fails=$((fails + 1)); }
cleanup() {
  l=$t/claude/steering
  if [ -L "$l" ]; then rm -f "$l" 2>/dev/null || MSYS_NO_PATHCONV=1 cmd /c rmdir "$(cygpath -w "$l")"; fi   # a junction: never rm -r
  rm -rf "$t"
}
trap cleanup EXIT
export CLAUDE_HOME=$t/claude CODEX_HOME=$t/codex GIT_AUTHOR_NAME=t GIT_AUTHOR_EMAIL=t@t GIT_COMMITTER_NAME=t GIT_COMMITTER_EMAIL=t@t
mkdir -p "$CLAUDE_HOME" "$CODEX_HOME"

# remote, this machine's data folder (d) and the other machine's clone (o)
git init -q --bare -b main "$t/remote.git"
cp -r "$here/../wiki" "$t/d"
( cd "$t/d" && git init -q -b main && git add -A && git commit -qm init && git remote add origin "$t/remote.git" && git push -q -u origin main ) || fail "setup"
git clone -q "$t/remote.git" "$t/o"
sh "$here/sync.sh" --data "$t/d" --no-profile >/dev/null || fail "setup sync"
pub() { sh "$here/publish.sh" --data "$t/d" "$@"; }
remote_log() { git --git-dir="$t/remote.git" log --format=%s main; }
other() { ( cd "$t/o" && git pull -q --rebase && "$@" && git commit -qam other && git push -q ); }

# 1. a written page and log.md are committed and pushed under the gist
echo "- rule one" >> "$t/d/patterns/evidence.md"; echo "- add: evidence" >> "$t/d/log.md"
pub "evidence: rule one" patterns/evidence.md log.md >/dev/null || fail "1 exit"
[ "$(remote_log | head -1)" = "docs(wiki): evidence: rule one" ] || fail "1 pushed with the gist"

# 2. a page another session is editing, not named, stays out
echo "- half written" >> "$t/d/patterns/anti-loop.md"
echo "- rule two" >> "$t/d/patterns/evidence.md"
pub "evidence: rule two" patterns/evidence.md >/dev/null || fail "2 exit"
git -C "$t/d" diff --quiet -- patterns/anti-loop.md && fail "2 other page committed"
git -C "$t/d" checkout -q -- patterns/anti-loop.md

# 3. nothing to publish: no commit
n=$(remote_log | wc -l)
pub "nothing" patterns/evidence.md | grep -q "nothing to publish" || fail "3 message"
[ "$(remote_log | wc -l)" = "$n" ] || fail "3 no commit"

# 4. a scan hit in a page or in the gist: no commit
echo "- mail bob@corp.example" >> "$t/d/patterns/evidence.md"
pub "evidence: mail" patterns/evidence.md >/dev/null 2>&1 && fail "4 page with an email published"
git -C "$t/d" checkout -q -- patterns/evidence.md
echo "- rule three" >> "$t/d/patterns/evidence.md"
pub "ask bob@corp.example" patterns/evidence.md >/dev/null 2>&1 && fail "4 gist with an email published"
[ "$(remote_log | wc -l)" = "$n" ] || fail "4 no commit"
git -C "$t/d" checkout -q -- patterns/evidence.md

# 5. a long gist is cut so the subject stays at 50 chars
echo "- rule four" >> "$t/d/patterns/evidence.md"
pub "evidence: a very long gist that goes on and on past the limit" patterns/evidence.md >/dev/null || fail "5 exit"
[ "$(remote_log | head -1 | wc -c)" -le 51 ] || fail "5 subject over 50 chars"

# 6. a rules change, made here or pulled from the other machine, is installed
echo "Local rule." >> "$t/d/rules/steering.md"
pub "rules: local" rules/steering.md >/dev/null || fail "6 exit"
grep -q "Local rule." "$CLAUDE_HOME/rules/steering.md" || fail "6 local rules installed"
other sh -c 'echo "Pulled rule." >> rules/steering.md'
echo "- rule five" >> "$t/d/patterns/evidence.md"
pub "evidence: rule five" patterns/evidence.md >/dev/null || fail "6b exit"
grep -q "Pulled rule." "$CLAUDE_HOME/rules/steering.md" || fail "6 pulled rules installed"

# 7. log.md lines appended on both machines merge without a conflict
other sh -c 'echo "- other machine" >> log.md'
echo "- this machine" >> "$t/d/log.md"
pub "log: both" log.md >/dev/null || fail "7 log.md conflict"
remote_tip=$(git --git-dir="$t/remote.git" show main:log.md)
echo "$remote_tip" | grep -q "other machine" && echo "$remote_tip" | grep -q "this machine" || fail "7 both lines kept"

# 8. a real conflict: rebase aborted, no markers, commit kept local
other sh -c 'sed -i "1s/.*/# Theirs/" patterns/evidence.md'
sed -i "1s/.*/# Ours/" "$t/d/patterns/evidence.md"
pub "evidence: title" patterns/evidence.md >/dev/null 2>&1 && fail "8 conflict not reported"
[ -d "$t/d/.git/rebase-merge" ] || [ -d "$t/d/.git/rebase-apply" ] && fail "8 rebase left open"
grep -q '^<<<<<<<' "$t/d/patterns/evidence.md" && fail "8 conflict markers in the page"
[ "$(head -1 "$t/d/patterns/evidence.md")" = "# Ours" ] || fail "8 local commit kept"
git -C "$t/d" reset -q --hard origin/main

# 9. push fails: commit kept, exit 0; the next run pushes it with no new paths
mv "$t/remote.git" "$t/away.git"
echo "- rule six" >> "$t/d/patterns/evidence.md"
pub "evidence: rule six" patterns/evidence.md 2>&1 | grep -q "kept local" || fail "9 message"
mv "$t/away.git" "$t/remote.git"
pub "flush" | grep -q "pushed" || fail "9 flush"
[ "$(remote_log | head -1)" = "docs(wiki): evidence: rule six" ] || fail "9 stuck commit pushed"

# 10. git cannot read the repo (another user, broken .git): an error, never "nothing to publish"
mkdir -p "$t/bad/.git"   # a .git that git cannot read, like a repo owned by another user
out=$(sh "$here/publish.sh" --data "$t/bad" "x" log.md 2>&1) && fail "10 exit 0 on an unreadable repo"
echo "$out" | grep -q "nothing to publish" && fail "10 said nothing to publish"

[ "$fails" -eq 0 ] && echo "publish tests OK" || { echo "$fails failed"; exit 1; }
