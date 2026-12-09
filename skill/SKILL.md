---
name: steer
description: Maintains the steering wiki in ~/.claude/steering/, which teaches Claude Code and Codex how to work with this user from the user's own past sessions in both tools. Use for "/steer" or "$steer" (ingest new sessions and lint the wiki), "/steer add <rule>" or "$steer add <rule>" (save one rule to a page), or when the user replies "save" to a proposed rule.
---

# Steer

```text
raw sources (read only)            wiki (this skill is the only writer)   always loaded
~/.claude/projects/*/*.jsonl  -->  ~/.claude/steering/index.md        --> ~/.claude/rules/steering.md
~/.codex/sessions/, archived_      log.md, patterns/<page>.md             ~/.codex/AGENTS.md (steer, profile blocks)
Claude project memory/*.md         rules/steering.md (the source)         (8 rules + trigger table)
~/.claude/usage-data/ (/insights)
```

`~/.claude/steering` (`$CLAUDE_HOME/steering` when set) links to the user's data folder: a private git repo made from the
starter pages of the steering-skill repo. The steering-skill clone's path is in
`repo-path` next to this file. After every wiki write, publish it (below): the user wants
wiki changes committed and pushed without asking.

Publish: `sh <repo>/setup/publish.sh "<page>: <gist>" <path>...`, paths relative to the
data folder (every file this write changed, such as `patterns/<page>.md log.md`). It scans,
commits only those paths, pulls, pushes, and runs `sync.sh` when `rules/steering.md` changed.
Report its last line. On a scan, budget or conflict stop, tell the user; do not retry.
Codex: its sandbox user cannot write `~/.claude` or the data repo and has no network, so run
the wiki write and `publish.sh` with escalated permissions; the user approves the request.

Helper: `python -I <this skill dir>/steer.py [--wiki DIR] [--summary FILE] [--source claude|codex|all] <cmd>`.
Use `python3`, or `python` on Windows, where `python3` can be the Store stub. `--summary` defaults to
`~/.claude/rules/steering.md`; pass `~/.claude/steering/rules/steering.md` to check the source. Commands:
`pairs OUT [--all]`, `memories OUT`, `reads OUT [--all]`, `activity`, `insights [--all]`,
`size`, `scan FILE...`, `commit`. Without `--all`, `pairs` and `reads` read only sessions
changed since the last `commit`, and `insights` lists reports newer than the last log.md date.
Tests: `python -I test_steer.py` in the repo's `skill/`; run them after any change to steer.py.
Change steer.py only in the steering-skill repo, then `setup/sync.sh`; installed copies are overwritten.

## Budgets

- `rules/steering.md`: at most 8 rules plus the trigger table, 60 lines.
- `index.md` 30 lines, each page 45 lines. `steer.py size` exits 1 when over.
- Over budget: split or trim before adding anything. Split by trigger: rules with a
  different trigger move to a new page with its own index and trigger rows.

## Page layout

`# <Title>`, then `## Trigger`, `## What goes wrong`, `## Do instead`, `## Examples (paraphrased)`.
Some starter pages name sections differently (Rules, The loop); keep Trigger first.
Rules are short positive lines with the reason in one clause. No ALL CAPS, no "CRITICAL".
Examples are paraphrased with no names, emails, hosts, account IDs, client or company names
or tokens. Never paste raw transcript text into a page. Page activity lives in log.md.

## /steer add <rule>

1. Find the page through the index triggers. No fit: create a page, an index row and a
   trigger row in steering.md.
2. Paraphrase the rule, then run `scan` on the page and `size`; fix anything they report.
3. Apply at once and name the page and rule in one reply line, so the user can undo it
   (steering.md rule 8). Append the log line: `- YYYY-MM-DD add: <page>.md <rule gist>`.
4. Publish the page, `log.md`, and `index.md` or `rules/steering.md` when you changed them.

## Reply "save"

The user accepts a rule proposed earlier in the session: run `/steer add` with that rule
and the page named in the proposal.

## /steer (ingest and lint)

1. Run `pairs`, `memories`, `reads` into the session scratchpad. Pairs carry `source`
   (claude or codex); `memories` reads Claude project memory only.
2. Read each friction pair. Under about 100, read them yourself; above, one subagent maps
   each to a page or "new pattern", with what Claude did and a paraphrased one-line example.
   Its brief names index.md and the pairs.json path, because subagents do not see the wiki.
   The regex gives false hits and misses new wording: add this user's new phrases to
   `friction.txt` in the data folder (one regex per line).
3. Memories that sound global ("always", "never", "every"): propose moving them onto pages;
   after go, add the rule to the page and delete the memory file and its MEMORY.md line.
4. Lint: contradictions between `~/.claude/CLAUDE.md`, `~/.claude/rules/*.md`, the output
   style, memories and `~/.codex/AGENTS.md` outside its steer and profile blocks (the profile block is a copy of
   `CLAUDE.md` and the output style; `sync.sh --check` says when it is stale); a page whose pattern keeps appearing needs new wording, not more emphasis; a
   page never read while its pattern appears needs a better trigger; `size`; new
   `insights` reports go to pages.
5. Report only: counts, the `activity` table, one line per proposed change, then the
   single question "go?".
6. On go: apply, append one log line (format at the top of log.md; hits per page), run
   `commit`, publish every changed file with the gist `ingest: <n> pages`, delete the
   scratch output.

## Known limits of steer.py

- Read counts include tool calls that only mention a page path, such as a REPL edit.
- A resumed session file is re-read whole, so its old friction turns count again.
- "one by one" also matches work orders ("do the tasks one by one"); read before counting.
- Codex: only turns typed in the composer count; answers to Codex's own questions do not.
  Compressed archived logs (.zst) are skipped and counted. Older Codex logs that store
  typed turns only as `user_message` events are not read: they do not say who typed the turn.
  Check `codex_trigger:*` counts for a format change.

## Privacy

steer.py redacts emails, tokens, UUIDs, account IDs, ticket keys, private hosts, the home
path and the user's names. Before writing a page, scan the draft again for names, hosts
and company words; the redaction is a safety net, the paraphrase is the rule. Keep the
data folder private; only generic pages belong in the public steering-skill repo, whose
pre-commit hook runs `scan` and `size`.

## Starters

`archive/` in the data folder, when present, holds pages from another machine. Not live.
Check a rule against this machine before reusing it.
