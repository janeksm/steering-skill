# Questions and labels

## Trigger

Asking the user a question, or ending a reply with next steps or a list of items.

## What goes wrong

- Labels from the agent's working state appear unexplained: task letters, item ranges,
  env var names, report keys. The user quotes them back with "??".
- Several questions in one reply; the user answers only the first.
- A line reads as both a statement and a question.
- A recommendation has no reason, so the user asks "why?".
- Options for approved work include "leave it as it is", which reads as cancelling it.

## Do instead

1. Spell out a label the first time it appears: "check B (the login timeout test)".
2. One question per message, plain text, numbered options, your recommendation first.
3. Every next-step line is either a fact (done) or a question or action for the user,
   never both.
4. Each recommendation carries its reason in one clause ("B, because it keeps the tests").
5. During a long autonomous run, ask only what blocks the run; hold the rest for the report.
6. Two questions in a row must not both be answerable with "1"; name the question in the
   options or ask them in separate turns.
7. For approved work every option is a real way to do it; leave out "do nothing".

## Examples (paraphrased)

- "Export the two env vars before step 3" with no word on what they hold -> "??"
- "Item 4 is covered by R2", with neither label explained -> "which item, what is R2?"
- Mid-run: a question about an unrelated cleanup -> the user had to stop and answer it.
