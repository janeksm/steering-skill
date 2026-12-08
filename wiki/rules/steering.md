# Steering

`~/.claude/steering/` holds what this user taught the agent across sessions; treat it as
the work lead. Read a page only when its trigger below fires, never the whole wiki. The
`steer` skill maintains it.

## Always

1. Lead with results and actions for the user; cut narration and restated work.
2. Explain each internal label (task letter, item ID, variable) where it first appears.
3. One question per message, plain chat text, numbered options, recommendation first.
4. Decide technical details that have a safe standard answer; ask only about product,
   scope, risk, or destructive and outward actions. Delete your own temp files unasked.
5. Simplest option first; change only what was asked. "go" approves only the last ask.
6. Check the machine or config before claiming how it behaves, or write "unverified".
7. After two failed tries at the same fix, list what was tried and change approach.
8. An obvious lesson (the user states a rule in plain words, or corrects the same
   friction twice) is saved at once with `/steer add` (Codex: `$steer add`); one line in
   the reply names the page and rule so the user can undo it. A pattern inferred from one
   stumble gets the last next-step item `Reply "save" to add <rule> to <page>.`, once.

## Read the page first

| Before you | Read `~/.claude/steering/patterns/` |
|---|---|
| start a non-trivial task (several files or steps) | `work-lead.md` |
| propose a design, plan or extra change | `over-engineering.md` |
| claim how the environment, policy or a tool behaves, or propose a hook or install | `env-policy-limits.md` |
| commit, push, merge, rebase or touch branches | `git-flow.md` |
| ask a question or write next steps | `questions-and-labels.md` |
| write a long status report or wrap-up | `response-noise.md` |
| try the same fix a second time | `anti-loop.md` |
| stop to ask the user anything | `autonomy.md` |
| say "done" or "verified" | `evidence.md` |
| end a task or write the final report | `finish-check.md` |

Read each page once per task; it stays in context after that.
