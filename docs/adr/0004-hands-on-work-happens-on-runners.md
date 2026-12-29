# Hands-on work happens on runners

The daemon decides what to do and talks to models. Files, commands and tests always go through a runner, even when the runner is the same machine as the daemon. This keeps one path to secure and lets a small always-on server hand heavy work to a stronger computer.

## Consequences

- Runners connect to the daemon, so a personal computer never opens a port.
- A run on a single machine still goes through the runner interface. That is deliberate, not leftover indirection.
