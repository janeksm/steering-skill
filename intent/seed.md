# Steering wiki: idea file

Paste this into Claude Code or a similar coding agent. It describes a pattern.
Build a version that fits this machine and this user. Ask before writing
anything under ~/.claude/, show the plan first.

## Goal
Claude learns how to work with one user from that user's own past sessions,
and keeps the lessons in a small wiki that every future session can use
without loading all of it.

## Layers (Karpathy LLM Wiki pattern)
1. Raw sources, read only: session transcripts (Claude Code keeps them in
   ~/.claude/projects/*/*.jsonl), /insights reports, project memory files.
2. Wiki, owned by the skill: ~/.claude/steering/index.md, log.md,
   patterns/<page>.md
3. Schema: skill ~/.claude/skills/steer/SKILL.md, the only writer of the wiki.
Plus one always-loaded summary: ~/.claude/rules/steering.md

## Budgets (long always-loaded text is followed less)
- Summary: at most 8 rules (the save hook below is one of them) plus a
  trigger table
  "| Before you <situation> | read <page>.md |", 60 lines max.
- index.md 30 lines max, each page 45 lines max.
- Over budget: split or trim before adding anything.

## Page layout
# <Title>
## Trigger
## What goes wrong
## Do instead
## Examples (paraphrased)
Rules are short positive instructions with the reason in one clause.
No ALL CAPS, no "CRITICAL". Examples are paraphrased with no names, emails,
hosts, account IDs or tokens. Never paste raw transcript text into a page.
Page activity lives in log.md, not on pages.

## log.md
Append-only, one line per change:
"- YYYY-MM-DD <ingest|add|lint|edit>: <page>.md ..., hits: <page>.md N"
Also holds the baseline metrics from the first full scan.

## Helper script steer.py (Python stdlib only, run with python3 -I)
Lives in the skill dir: ~/.claude/skills/steer/steer.py
- pairs OUT [--all]: human turns that match a friction regex ("??",
  "don't understand", "too long", "shorter", "already told", "stop asking",
  "why did you", "revert", "overkill", "no"/"wrong"/"stop" at the start of
  the message), each with the assistant text blocks since the previous human
  turn (no thinking), from sessions changed since the last "commit" time in
  .state.json. Deduped, redacted. Writes OUT/pairs.json
- memories OUT: memory files of type feedback or user (the type key may
  sit under metadata:); skip MEMORY.md indexes -> OUT/memories.json
- reads OUT [--all]: how often each page was opened (Read tool, or
  cat/head/sed on patterns/*.md) and the monthly plain-language rate:
  human turns matching
  "??", "don't understand", "simple words", "plain", "simpler",
  "what do you mean", "/bro", divided by all human turns -> OUT/reads.json
- activity: per page, last hit and hit count from log.md (a hit is one
  friction turn mapped to that page), reads from all transcripts on disk
- insights: list /insights reports (~/.claude/usage-data/) newer than the
  last log.md entry; with --all, every report
- size: line counts against the budgets, exit 1 when any file is over
- commit: write the last-run time in ~/.claude/steering/.state.json
Redact emails, 12-digit account IDs, UUIDs, tokens (glpat-, ghp_, sk-, JWTs),
the home path and username, ticket keys, and non-public hostnames (ask the
user for company domains and names). Skip subagent (sidechain) and meta
records, tool results, automated or eval sessions (entrypoint sdk-cli, the
same prompt repeated many times), and harness text in user records: system
reminders, slash-command wrappers, "Another Claude session sent a message",
pasted blocks, plan bodies ("Implement the following plan").
Open one real transcript first and fit the parser to its schema.

## Modes of the skill
/steer add <rule>:
  find the page via index.md, or create a page plus index row plus trigger
  row; write the rule; show the diff; apply after yes; append a log line.
/steer (ingest and lint):
  1. run pairs, memories, reads into a scratch dir
  2. one subagent maps each friction turn to a page or "new pattern", with
     what Claude did to it and a paraphrased one-line example
  3. find memories that sound global ("always", "never", "every") and
     propose moving them onto pages
  4. lint: contradictions between CLAUDE.md, rules, output style and
     memories; a page whose pattern keeps appearing needs new wording, not
     more emphasis; a page never read while its pattern appears needs a
     better trigger; run size; route new /insights findings to pages
  5. report only: counts, the activity table, one line per proposed change,
     then the single question "go?"
  6. on go: apply, append the log line, run commit

## Hook into normal work (a rule in the summary)
When the user corrects Claude with a lesson that applies beyond the task,
or the same friction shows up twice in a session, end the reply with:
Reply "save" to add <rule> to <page>.
Propose each pattern once. Write nothing until the user says "save".

## Build and verify
1. Check whether the harness auto-loads ~/.claude/rules/*.md. If not,
   point to the summary from ~/.claude/CLAUDE.md.
2. Write steer.py, run "size" and "pairs --all" into a scratch dir, show
   the counts.
3. Initial build, from the existing sessions on this machine:
   a. steer.py pairs --all, memories, reads --all: every transcript on disk.
      Transcripts may be deleted after some days, so do this first.
   b. Read a sample of about 70 friction turns by hand; the regex alone
      gives false hits. If most are harness text, fix the filter, resample.
   c. Add all /insights reports (insights --all) and feedback memories.
   d. Group the turns into patterns. A pattern with 3 or more hits
      becomes a page; give pages new names, not names from other setups.
   e. Write the baseline (plain-language rate per month, counts) as the
      first log.md entry.
4. Show everything, apply after "go".

## Optional
Pages from another user are already redacted and can serve as starters.
Check each against this user's history before keeping it.

## Related tools (optional check)
No known tool both compresses a setup into a pattern and checks the rebuild.
To compare, open each source repo (not only the listing page) and report:
what it does, copy or regenerate, license, last update, risks (scripts it
runs, network calls), and anything it adds that this file lacks.
- https://gist.github.com/karpathy/442a6bf555914893e9891c11519de94f
  llm-wiki idea file; this file follows its layout
- https://claudskills.com/skills/seed-export/  packs CLAUDE.md, rules,
  skills and memory into a bootstrap folder
- https://claudskills.com/skills/skill-export/  bundles skills into a folder
- https://www.skills.sh/petekp/claude-code-setup/bootstrap  context prompt
  for continuing one task in a fresh session
- https://www.mintlify.com/8ddieHu0314/Skill-Lab/guides/skill-export
  converts skills to XML, Markdown or JSON prompts
