# Install prompt for Claude Code or Codex

Paste everything below the line into a new Claude Code or Codex session on the machine
where you want the skill. The agent checks the machine, shows a plan, and installs only
after your yes.

---

Install the steer skill from the steering-skill repo on this machine, for the agent tools
installed here (Claude Code, Codex, or both). Read the repo's README.md and
setup/sync.sh first. Ask me where the repo is cloned if you cannot find it.

1. Probe, do not assume, and report in a short table:
   - which of `~/.claude` and `~/.codex` exist;
   - the Python command that runs (`python3 --version`, or `python --version` on
     Windows, where `python3` can be a Store stub);
   - whether `~/.claude/steering` exists, and whether it is a link or a plain folder;
   - whether `~/.codex/AGENTS.md` exists and already has a steer or profile block;
   - whether `~/.claude/CLAUDE.md` exists and which output style `~/.claude/settings.json` sets.
     sync.sh copies both into Codex; name that in the plan, with `--no-profile` to skip it.
2. Ask me one question: where my data folder (my own wiki, kept private) is, or whether
   to create one with `--init <dir>` from the starter pages. Recommend a sibling folder
   `steering-skill-data` next to the repo.
3. Run `sh setup/sync.sh --check --data <dir>` for an existing data folder, or
   `sh setup/sync.sh --check --init <dir>` for a new one, and show what it would change.
   Show the plan and wait for my yes. Use `--migrate` only if `~/.claude/steering` is a
   plain folder, and say that it keeps a backup.
4. After the yes: run sync.sh with the same options but without `--check`, then `sh setup/sync.sh --check` again (expect "in sync"),
   then `cd skill && <python> -I test_steer.py`.
5. Check your own side: does this session list the `steer` skill? (Codex: sync.sh installs
   to `~/.codex/skills/steer`; if `/skills` does not list it, check whether this Codex
   version reads `~/.agents/skills` instead, and tell me.) Does a new session load the
   steering rules? Run one dry ingest into a temp folder:
   `<python> -I <skill dir>/steer.py pairs <tmp> --all` and report its stats lines.
6. Report what was installed, what you could not check, and what I must do (for example:
   start a new session, create the private repo for the data folder and push it).

Rules: edit nothing outside the repo and the data folder yourself; sync.sh does the
installs. Never copy session text into the public repo. Do not commit or push.
One question at a time, numbered options, your recommendation first.
