# Environment and policy limits (template)

## Trigger

Claiming how this machine or a third-party tool behaves, or proposing a mechanism
(hook, install, login flow, script runner).

## Known facts on this machine (fill in; date each check)

- OS and shell: <e.g. Windows 11 with Git Bash; macOS with zsh>
- Python command: <python3, or python on Windows where python3 can be a Store stub>
- Hooks and managed policy: <allowed, or blocked by policy>
- Transcript retention: <cleanupPeriodDays value, or the default>
- Where agent memory lives and what "global" means for each tool you use

## What goes wrong

Confident claims that turn out false (a setting "is not restricted" when it is; a tool
"will be there" when it is not). The user finds out later, sometimes days later.

## Do instead

1. Check the config or run a small probe before claiming. Cite what you checked.
2. If you cannot check, say "unverified, from memory" at the claim.
3. A fact from another machine's notes is unverified here until probed.
4. A vendor page can be older than the user's own use; the user's observation wins.
