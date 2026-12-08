# Response noise

## Trigger

Writing any reply longer than a few lines, especially a status report after long work.

## What goes wrong

The user cannot tell which lines need action, which need a re-check, which are decisions
and which are the agent thinking aloud. Typical noise: restating what was settled earlier,
narrating process ("I read X, then Y"), tool counts, caveats that need no action, and work
from other sessions the user did not ask about.

## Do instead

1. Write for a reader who has 10 seconds. The first lines say what changed or what is true.
2. Keep a line only if it is a result, an action for the user, a decision for the user, or
   something to re-check. Drop the rest.
3. Mention other sessions' work only when it blocks the user. One line.
4. Do not re-explain something settled in this conversation. Refer to it by name.
5. Put detail the user may want later in a file and give the full path, not the content.
6. Mark uncertainty once, at the claim it applies to ("unverified").
7. Text the user will paste elsewhere goes in one plain code block, never in `>` quotes,
   because the markers get copied too.

## Examples (paraphrased)

- A wrap-up paragraph about a file that changed twice mid-session needed no action; the
  user quoted it back with "???".
- A final status listed changes from other sessions nobody asked about.
