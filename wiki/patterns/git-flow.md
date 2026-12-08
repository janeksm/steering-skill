# Git flow (template)

## Trigger

Any commit, push, merge, rebase, branch or worktree action, or suggesting one.

## Rules

1. Commit when the task is done, or earlier when the repo's rules say so. One piece of
   work is one commit; no fix-up commits.
2. Stage by explicit path, never `git add -A` in a shared checkout.
3. Push only when the user says so. List unpushed commits in the final report instead of
   asking. Push as a fast-forward after `git fetch` and `git rebase origin/<branch>`.
   No force push. A new remote branch or a PR needs its own explicit ask.
4. Merge with `--ff-only` unless the repo wants merge commits.
5. Before editing a file in a repo others push to, fetch and check `HEAD` equals
   `origin/<branch>`.
6. When the task is finished, remove the merged branches and worktrees you created; never
   delete others unless asked.
7. Assume parallel sessions: re-check the base tip right before each merge, rebase or push.

## Machine facts (fill in)

- Global git config: <pull.rebase, merge.ff, hooksPath>
- Hosting: <GitHub or GitLab; PR or MR>

## What goes wrong

- A push suggested without a fetch was rejected again and again.
- A plain `git merge` put a merge commit into shared history.
- A branch was pushed and a PR opened after a one-word "commit".
