# steering-skill

An agent skill for [Claude Code](https://code.claude.com) and
[Codex](https://developers.openai.com/codex) that learns how you like to work from your own
past sessions, and keeps the lessons as a small wiki both tools read.

You correct an agent: "one question at a time", "explain that label", "don't ask, just
pick the safe default". The next session forgets. This skill reads your session logs,
finds the turns where you pushed back, and turns them into short rules with a trigger.
The agent reads a rule page only when its trigger fires, so only a short summary is
always in context.

```text
session logs (read only)          your wiki (private data repo)         loaded every session
~/.claude/projects/*/*.jsonl -->  index.md, log.md, patterns/*.md  -->  ~/.claude/rules/steering.md
~/.codex/sessions/                rules/steering.md                     ~/.codex/AGENTS.md
                                  (8 rules + trigger table)             (steer block)
                       /steer or $steer: find friction, propose page changes, lint
```

## Contents

- [How it works](#how-it-works)
- [Install](#install)
- [Use](#use)
- [Adapt it](#adapt-it)
- [Privacy](#privacy)
- [Repo layout](#repo-layout)

## How it works

1. **Always loaded:** 8 short rules and a trigger table, such as "before you commit, read
   `git-flow.md`". Claude Code loads them from `~/.claude/rules/`, Codex from
   `~/.codex/AGENTS.md`.
2. **Read on trigger:** one page per situation (`questions-and-labels`, `evidence`,
   `finish-check`, ...). Each page has a trigger, what goes wrong, what to do instead,
   and paraphrased examples.
3. **Learning:** `/steer` (Claude Code) or `$steer` (Codex) runs `steer.py`. It pulls the
   turns where you pushed back ("??", "too long", "I already said", "stop"), with the
   agent reply before each, and redacts names, emails, tokens and paths. The agent maps
   them to pages and proposes changes. Nothing changes without your "go".
4. **Quick saves:** when you state a rule in plain words, the agent saves it at once with
   `/steer add` and names the page, so you can undo it.
5. **Publish:** after every wiki write the agent runs `setup/publish.sh`. It scans the
   change, commits only the files that write touched, pulls, pushes to your private repo,
   and reinstalls the rules when they changed. A conflict is aborted and reported.
6. **Budgets:** rules 60 lines, index 30, each page 45. `steer.py size` enforces them;
   a page over budget is split by trigger.

The design follows the LLM Wiki pattern (raw sources, a wiki the skill owns, a schema):
see [intent/seed.md](intent/seed.md) for the original idea file this skill was built from, and
[intent/decisions.md](intent/decisions.md) for the choices behind this version.

## Install

Needs: Python 3 (standard library only; tested on 3.12), `sh` (Git Bash on Windows), git, and
Claude Code, Codex or both.

```sh
git clone https://github.com/janeksm/steering-skill.git
cd steering-skill
sh setup/sync.sh --init ../steering-skill-data   # your own wiki, from the starter pages
```

Then push `../steering-skill-data` to a **private** repo: it will hold real examples
from your work. Start a new agent session to load the rules.

Or let the agent do it: paste [setup/install-prompt.md](setup/install-prompt.md) into
Claude Code or Codex. It checks the machine, shows a plan, and installs after your yes.

<details>
<summary><code>setup/sync.sh</code> options</summary>

- `--init <dir>`: create the data folder from `wiki/` as a new git repo, then install.
- `--data <dir>`: the data folder to use. Default: `$STEER_DATA`, then the folder
  `~/.claude/steering` already links to, then `../steering-skill-data`.
- `--check`: list what would change and write nothing; exit 1 if anything would. With
  `--init <dir>` it previews a first install without creating the folder.
- `--migrate`: `~/.claude/steering` is a plain folder from an older install; copy its
  extras into the data folder, keep a backup, and link.
- `--no-profile`: leave `~/.claude/CLAUDE.md` and the output style out of `~/.codex/AGENTS.md`.
- `CLAUDE_HOME`, `CODEX_HOME`: override `~/.claude` and `~/.codex`.

</details>

What it writes:

| Path | What |
|---|---|
| `~/.claude/steering` | link (a junction on Windows) to your data folder |
| `~/.claude/skills/steer/`, `~/.codex/skills/steer/` | `SKILL.md`, `steer.py`, `agents/`, and `repo-path` (where this clone is) |
| `~/.claude/rules/steering.md` | copy of `<data>/rules/steering.md` |
| `~/.codex/AGENTS.md` | the same rules between `steer:begin` and `steer:end` markers, and `~/.claude/CLAUDE.md` plus the active output style (from `outputStyle` in `~/.claude/settings.json`) between `profile:begin` and `profile:end`; the rest of the file is kept |
| this repo's `core.hooksPath` | `setup/hooks`, the pre-commit privacy scan |

Run `sync.sh` again after you pull this repo, edit `rules/steering.md`, or change
`~/.claude/CLAUDE.md` or your output style. Codex does not follow `@` imports in the copied `CLAUDE.md`.

## Use

| What | Claude Code | Codex |
|---|---|---|
| Read new sessions, propose page changes, lint the wiki | `/steer` | `$steer` |
| Save one rule now | `/steer add <rule>` | `$steer add <rule>` |
| Accept a rule the agent proposed | reply `save` | reply `save` |

Run `/steer` every week or two. The first run reads every session; later runs read only
sessions changed since the last run.

## Adapt it

- **Pages:** `wiki/` holds generic starter pages. Edit them in your data folder: keep
  what fits, delete what does not, and let `/steer` add your own.
- **Templates:** `env-policy-limits` and `git-flow` have placeholders for your machine.
- **Friction wording:** `FRICTION` in `skill/steer.py` lists generic pushback phrases.
  Add your own (typos, other languages) to `friction.txt` in your data folder, one regex
  per line.
- **Other tools:** the skill is plain Markdown plus a Python script. A tool that reads
  `SKILL.md` skills and an always-loaded instructions file can use it; add a reader for
  its session format in `steer.py`.

## Privacy

- Session logs never leave the machine. `steer.py` writes only redacted extracts to a
  scratch folder of your choice.
- Pages hold paraphrased lessons, not transcript text.
- Your data folder is yours to keep private. This public repo holds only generic pages,
  and its pre-commit hook runs `steer.py scan` on the staged content of every file except
  `steer.py` and the tests (which hold the redaction patterns and fake data). The hook
  also refuses `.state.json`.
- Cloud sessions have no `~/.claude` or `~/.codex`. They can read a private data repo
  through a GitHub connector; learning still happens on your machine.

## Repo layout

| Folder | What is in it |
|---|---|
| `intent/` | `seed.md` (the original idea file), `decisions.md` (how this version differs, and why) |
| `skill/` | `SKILL.md`, `steer.py`, `test_steer.py`, `agents/openai.yaml` (Codex display) |
| `wiki/` | starter pages, rules and index, copied by `--init` |
| `setup/` | `sync.sh`, `publish.sh`, their tests, `install-prompt.md`, `hooks/pre-commit` |

Tests: `cd skill && python3 -I test_steer.py` (on Windows: `python -I test_steer.py`), and
`sh setup/test-sync.sh` and `sh setup/test-publish.sh`.
