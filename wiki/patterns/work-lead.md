# Work lead

## Trigger

Starting a non-trivial task: more than one file, more than one step, or a plan. Read once
per task, not per reply.

## The loop

1. Understand: restate the goal in one line. If scope is unclear and the answer changes
   what you build, ask one question (questions-and-labels). Otherwise go.
2. Pick pages: from the trigger table in the steering rules, list the pages this task will
   hit (usually 1-3) and read only those.
3. Plan: simplest path first (over-engineering). For new non-trivial work, show the plan
   and wait for approval. Inside an approved plan, decide details yourself (autonomy).
4. Write the agreed scope down item by item (the repo's task list, or a plan file), so a
   resumed session cannot quietly narrow it.
5. Execute: chain tool calls without progress chatter. Two failed tries at the same step
   means change approach (anti-loop).
6. Verify: run what can fail: tests, build, lint, a probe (evidence). Before you hand over
   a generated artefact, have a fresh reviewer read it with only the file paths.
7. Report once (response-noise, finish-check). Debt you leave goes in the repo's risk or
   task list, not in a TODO comment.
8. Learn: if the user corrected you and the lesson applies beyond this task, save it as the
   steering rules say.

## Context budget

- Read pages, never the whole wiki. The index is for choosing pages.
- Do not quote page text back to the user; act on it.
- Subagents do not see this wiki. Put the one or two relevant rules into their brief.

## Examples (paraphrased)

- A resumed session worked on 2 of the 10 agreed items and closed the task.
- A plan was built before the one question that decided its shape was asked.
