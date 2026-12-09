#!/bin/sh
# Tests for setup/sync.sh in throwaway homes. Run: sh setup/test-sync.sh
set -u
here=$(cd "$(dirname "$0")" && pwd)
t=$(mktemp -d)
fails=0
fail() { echo "FAIL: $1"; fails=$((fails + 1)); }
cleanup() {
  for l in "$t"/*/claude/steering; do
    [ -L "$l" ] || continue
    rm -f "$l" 2>/dev/null || MSYS_NO_PATHCONV=1 cmd /c rmdir "$(cygpath -w "$l")"   # a junction: never rm -r
  done
  rm -rf "$t"
}
trap cleanup EXIT

# home <name>: fresh Claude and Codex homes, a data folder, CLAUDE.md and two output styles
home() {
  h=$t/$1
  mkdir -p "$h/claude/output-styles" "$h/codex"
  cp -r "$here/../wiki" "$h/data"
  printf '# Prefs\n\nPREF-A\n' > "$h/claude/CLAUDE.md"
  printf '{\n  "outputStyle": "Terse",\n  "model": "x"\n}\n' > "$h/claude/settings.json"
  printf -- '---\nname: Terse\ndescription: d\n---\n\n# Style\n\nSTYLE-B\n' > "$h/claude/output-styles/terse.md"
  printf -- '---\nname: Other\n---\nSTYLE-X\n' > "$h/claude/output-styles/other.md"
}
sync() { CLAUDE_HOME=$h/claude CODEX_HOME=$h/codex STEER_DATA=$h/data sh "$here/sync.sh" "$@"; }
count() { grep -c -- "$1" "$h/codex/AGENTS.md" || true; }
line() { grep -n -- "$1" "$h/codex/AGENTS.md" | head -1 | cut -d: -f1; }

# 1. the profile block holds CLAUDE.md and the active style, without frontmatter
home profile
printf 'keep me\n' > "$h/codex/AGENTS.md"
sync >/dev/null || fail "1 sync exit"
[ "$(head -1 "$h/codex/AGENTS.md")" = "keep me" ] || fail "1 text outside the blocks kept first"
[ "$(count PREF-A)" = 1 ] || fail "1 CLAUDE.md in the block"
[ "$(count STYLE-B)" = 1 ] || fail "1 active style in the block"
[ "$(count STYLE-X)" = 0 ] || fail "1 other style left out"
[ "$(count 'name: Terse')" = 0 ] || fail "1 style frontmatter removed"
[ "$(count '<!-- profile:begin -->')" = 1 ] || fail "1 one profile block"
[ "$(count '<!-- steer:begin -->')" = 1 ] || fail "1 one steer block"

# 2. a second run changes nothing; an edit to CLAUDE.md shows in --check
out=$(sync --check) || fail "2 check after sync: $out"
printf 'PREF-NEW\n' >> "$h/claude/CLAUDE.md"
out=$(sync --check) && fail "2 check misses the CLAUDE.md edit"
echo "$out" | grep -q "codex/AGENTS.md" || fail "2 check names AGENTS.md"
sync >/dev/null; [ "$(count PREF-NEW)" = 1 ] || fail "2 edit reaches Codex"

# 3. an existing block is replaced where it stands
home inplace
printf 'before\n<!-- profile:begin -->\nold\n<!-- profile:end -->\nafter\n' > "$h/codex/AGENTS.md"
sync >/dev/null || fail "3 sync exit"
[ "$(count '^old$')" = 0 ] || fail "3 old block content removed"
b=$(line '^before$'); p=$(line PREF-A); a=$(line '^after$')
[ "$b" -lt "$p" ] && [ "$p" -lt "$a" ] || fail "3 block kept its place ($b $p $a)"

# 4. --no-profile writes no profile block; no CLAUDE.md writes none either
home noprof
sync --no-profile >/dev/null || fail "4 sync exit"
[ "$(count 'profile:begin')" = 0 ] || fail "4 --no-profile"
home nofile
rm "$h/claude/CLAUDE.md"
sync >/dev/null || fail "4b sync exit"
[ "$(count 'profile:begin')" = 0 ] || fail "4b no CLAUDE.md, no block"

# 5. an unknown or built-in style: CLAUDE.md only
home builtin
printf '{"outputStyle": "Explanatory"}\n' > "$h/claude/settings.json"
sync >/dev/null || fail "5 sync exit"
[ "$(count PREF-A)" = 1 ] && [ "$(count STYLE-)" = 0 ] || fail "5 CLAUDE.md only"

# 6. a broken profile marker stops the run before any write
home broken
printf 'a <!-- profile:begin --> b\n' > "$h/codex/AGENTS.md"
sync >/dev/null 2>&1 && fail "6 inline marker accepted"
[ "$(cat "$h/codex/AGENTS.md")" = 'a <!-- profile:begin --> b' ] || fail "6 file changed"

# 7. reversed steer markers stop the run; --check --init creates nothing
home reversed
printf 'x\n<!-- steer:end -->\n<!-- steer:begin -->\n' > "$h/codex/AGENTS.md"
sync >/dev/null 2>&1 && fail "7 reversed markers accepted"
home preview
CLAUDE_HOME=$h/claude CODEX_HOME=$h/codex sh "$here/sync.sh" --check --init "$h/new" >/dev/null
[ -e "$h/new" ] && fail "7 --check --init created the folder"

[ "$fails" -eq 0 ] && echo "sync tests OK" || { echo "$fails failed"; exit 1; }
