# Steering wiki index

How the agent should work with this user, learned from past sessions. The `steer` skill
is the only writer. The always-loaded summary is `rules/steering.md`.

Each page has: trigger, what goes wrong, what to do instead, examples (paraphrased).
Activity per page: `steer.py activity`, derived from `log.md`.

| Page | Read before | One line |
|---|---|---|
| [work-lead](patterns/work-lead.md) | starting a non-trivial task | The loop: understand, pick pages, plan, execute, verify, report, learn |
| [response-noise](patterns/response-noise.md) | any reply longer than a few lines | Keep results, actions, decisions and re-checks; cut the rest |
| [questions-and-labels](patterns/questions-and-labels.md) | a question or next steps | One question, every label explained |
| [over-engineering](patterns/over-engineering.md) | a design, plan or extra change | Simplest option first; change only what was asked |
| [env-policy-limits](patterns/env-policy-limits.md) | a claim about the machine or a tool | Template: this machine's facts; probe before claiming |
| [git-flow](patterns/git-flow.md) | any git action | Template: commit, push and merge habits |
| [anti-loop](patterns/anti-loop.md) | a second failed try | Stop after two, list tries, change approach |
| [autonomy](patterns/autonomy.md) | stopping to ask | Decide safe details; ask product, scope, risk |
| [evidence](patterns/evidence.md) | saying "done" or "verified" | Prove it with a check that can fail |
| [finish-check](patterns/finish-check.md) | the final report | End with Done, Left, Cleaned, Not run |

Raw sources: `~/.claude/projects/*/*.jsonl`, `~/.codex/sessions/`, `~/.codex/archived_sessions/`,
`~/.claude/usage-data/` (`/insights`). History: [log.md](log.md).
