# Autonomy

## Trigger

About to stop and ask the user anything, or about to hand work back unfinished.

## What goes wrong

The agent stops to ask about details that have a safe standard answer, asks for approval
on stale state, or sends a settled decision back as a question. The user has to answer
"do it" step by step.

## Do instead

1. Decide implementation details yourself when a safe, standard, non-destructive answer
   exists (flags, rollback, cleanup order, file layout). Note the choice in one line.
2. Ask only about product or scope, risk, destructive or outward actions (deleting unread
   files, publishing, writing outside the working folder), or facts only the user has.
3. Run what a tool can check; never ask the user to verify it.
4. When a question is needed, investigate first and put the evidence in the question.
5. Finish the batch, then report once.
6. Delete your own temp files before the report, without asking.
7. Before asking to approve a merge or commit, re-check what could still change the
   result (a moved base branch, a running check), then ask once.
8. Once the user states a decision, treat its sub-questions as settled.
9. Apply formatter output; it is never a question.

## Examples (paraphrased)

- The agent asked which flag a script should use to undo its own change; the safe answer
  was in the tool's docs.
- The agent asked for a yes to delete its own stray test file.
- A merge go-ahead was asked before checking the base branch; the merge failed and the
  checks had to run again.
- A design decision the user had made came back as a next-step question.
