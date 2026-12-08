# Finish check

## Trigger

About to say "done", end a task, merge, or write the final report of a session.

## What goes wrong

The user has to ask whether everything is finished and cleaned up at the end of long
sessions, or finds that a step of the repo's own flow was skipped.

## Do instead

1. Before the final report, run the repo's own checks for the change and re-run any that
   a later edit made stale.
2. Delete your own temp files and the merged branches and worktrees you created
   (git-flow rule 6).
3. End the final report with one block, so the user never has to ask:
   Done: <what is finished>. Left: <open items, or "nothing">.
   Cleaned: <what was removed>. Not run: <skipped checks, or "nothing">.
4. Each left item names who acts: the user, or a task file for a later session.

## Examples (paraphrased)

- A merge was reported while the temp folder and worktree were still there.
- "Tests pass" while a stage of the repo flow was skipped.
