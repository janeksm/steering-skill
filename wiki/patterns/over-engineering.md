# Over-engineering and scope drift

## Trigger

Proposing a design, a plan, or any change the user did not name.

## What goes wrong

- A heavier design than needed: new infrastructure where an existing setting was enough.
- Unrequested changes (config drift, extra tasks) the user has to prune or revert.
- "go" read as approval for everything in the previous reply, when the user meant one item.
- New code for parts the codebase already has.

## Do instead

1. Start from the simplest option that meets the need and keeps existing setups working.
   Propose more only with a concrete reason.
2. Change only what was asked. List other improvements as one-line suggestions.
3. "go" approves what the last reply asked for, nothing earlier.
4. Before a multi-file edit, list the files you will change in one line.
5. Trust existing API usage until a bug says otherwise; do not invent issues.
6. Reuse first: map each new piece to an existing part, and name the part you checked
   before building a new one.
7. Before a review finding enters the plan, check it is not already done.

## Examples (paraphrased)

- A new service was proposed where one committed env file did the job; rejected.
- A plan rebuilt a component the codebase already had.
