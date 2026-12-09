# Decisions

Choices that the code does not show, with the reason.

- **Two repos: public skill, private data.** The skill, the idea and generic starter pages
  are shareable. A user's own pages hold real examples from their work, and a concrete
  example teaches better than a scrubbed one, so they stay whole in a private repo instead
  of being split into public and private halves.
- **One wiki for Claude Code and Codex.** The lessons are about the user, not the tool.
  Both read and write `~/.claude/steering`, a link to the data folder.
- **Copies for the skill, a link for the wiki.** `sync.sh` copies `skill/` into each tool,
  so an edit in the repo goes live only through sync. The wiki is linked, because the skill
  writes to it from either tool.
- **Learning stays on the machine.** `/steer` needs session logs, and cloud sessions keep
  theirs in the cloud. Cloud sessions can read the data repo through a GitHub connector.
- **Codex: composer turns only.** Subagent, safety-review and `codex exec` sessions are
  automated. Compressed archived logs need zstd, which is not in the Python standard library.
- **Codex gets the Claude Code profile.** Codex has no `CLAUDE.md` and no output styles.
  `sync.sh` writes `~/.claude/CLAUDE.md` and the active output style into a marked block in
  `~/.codex/AGENTS.md`, word for word, so one edit plus a sync reaches both tools. A hand-made
  copy goes stale. `--no-profile` turns it off.
- **Wiki writes are pushed at once.** The gate is before the write: a rule the user states is
  saved, an inferred one waits for "save", and `/steer` waits for "go". After that, a person
  adds nothing by approving a commit, and an unpushed wiki goes stale on the other machine.
  `publish.sh` commits only the paths the write named, so a page another session is still
  editing stays out. `log.md` uses `merge=union`, because both machines append to it.
- **Budgets by line count** (rules 60, index 30, page 45). Short pages get read; long
  ones get skimmed. `steer.py size` and the pre-commit hook enforce them.
