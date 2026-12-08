# Evidence

## Trigger

Saying "done", "verified" or "works", editing docs to apply a stated fact, or building
against a field, code or limit that a doc names.

## Do instead

1. After changing a check, seed a defect and show it fails, then show it passes. A green
   run alone proves nothing: a check that checks nothing also passes.
2. Before editing docs to apply a fact, check whether they already say it; if so, show
   where and ask which file was meant.
3. Pull a shared repo before reading its files; local clones go stale.
4. Label a third-party tool claim with its source, or "unverified".
5. Before calling a new skill or prompt done, have a fresh agent review it; the author
   misses gaps a first-time reader hits.
6. Before calling a doc value wrong, check which environment the doc covers.
7. Before calling a UI change done, screenshot it and compare it with its sibling pages.
8. When saying a system defines a rule, quote the exact source; a test guide or a plan
   is not a contract.

## Examples (paraphrased)

- "Tests pass" for a new guard that never ran on a bad input.
- A doc value called wrong was right for another environment.
