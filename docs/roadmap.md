# Roadmap

Bluds gives developers bots that work on code by themselves, under rules the developer controls. The first milestone is Bluds opening a correct pull request in its own repository.

What sets it apart: from issue to tested pull request, with its own harness, rules the daemon enforces instead of only asking for, and an MIT license.

This page records what is decided. Open questions live in GitHub Issues. Terms are defined in the [glossary](../GLOSSARY.md), and the reasons behind the hardest choices in the [ADRs](adr/).

## Phases

1. **Pilot:** the harness in the terminal with OpenAI, and Blood running on a Raspberry Pi 4. See the [spec](phase-1.md).
2. **Daemon:** permanent bots, governance, approvals in the CLI, and Claude.
3. **Issue to pull request:** GitHub events, runners and checks.
4. **Factory:** delegation by the orchestrator, workflows started by many kinds of events, rooms with several bots, and the remaining roles.
5. **Desktop:** the app and the workflow canvas. A canvas prototype on Linux can start during phase 2.
6. **Memory:** local, optional and replaceable, stored in SQLite with vectors, without MCP.

## Decided

### Product

- For developers. Open source, and anyone can contribute.
- A daemon does the work and keeps running when the apps are closed. The CLI and the desktop app are its clients. A web client may come later.
- Any provider. OpenAI comes first, then Claude.
- English first, then Portuguese.
- Dark theme in red and black, light theme in red and white.
- Linux is a main platform for every client.

### Scale

Phases 2 and 3 prioritize independent self-hosted installations and concurrent bots for one owner across many repositories and runners. Start with a [modular daemon and distributed runners](adr/0006-modular-daemon.md). Shared company installations and a hosted SaaS are longer-term goals.

These are targets to test, not measured results:

- **Concurrent bots:** 5 to 7 with the daemon on a Raspberry Pi 4, and 100 with the daemon on the owner's PC.
- **Repositories and runners:** the pilot uses the owner's real projects and machines. The code sets no fixed limit on either.
- **Speed:** 95% of internal API operations finish in under 200 ms, not counting external calls. Work starts within 2 seconds when a runner has room.
- **Overload:** work waits in a queue that survives restarts, with priorities, fair sharing, and concurrency limits per bot and per repository.
- **Recovery:** the daemon resumes work within 30 seconds of a restart, and checks what happened to interrupted operations before repeating any.
- **Changing the design:** replace SQLite or split out a service only when a benchmark shows that it misses a target after optimization.
- **Later multi-user use:** identity, authorization and data access go through their own interfaces from the start. Multiple users and isolation between organizations come later.

### Linked machines

- One daemon links all of the owner's machines, with [no Bluds account](adr/0007-one-daemon-links-the-owners-machines.md) in phases 2 and 3. Other machines join as runners.
- Any of the owner's machines can run the daemon. If the server fails, [another machine can take over](adr/0008-another-machine-can-take-over.md). Runners obey only one daemon at a time.
- The takeover is automatic with three or more always-on machines. With fewer, the owner confirms it with one command. Copying and the manual takeover come in phase 3, and the automatic one right after.
- A machine joins with a single-use code that expires after 10 minutes, then uses its own key. The owner can revoke that key from the CLI, which pauses the machine's runs.
- One view shows machines, bots, tasks, queues, costs and approvals, and which machine each run is on.

### Bots

- The orchestrator exists from the first start. After a provider is connected, it interviews the user and proposes a team, which one approval creates. The interview can be skipped.
- The first templates are orchestrator, implementer, reviewer and bug investigator.
- Any bot can create bots. A new bot needs the user's approval by default, and never gets more permission than its creator [may grant](adr/0015-first-launch-and-bots.md).
- Subagents need no approval. They share the budget of their run, and nesting has a depth limit.
- Each bot has one continuous chat. Each run has its own log, opened from that chat.
- Work starts from [chat first](adr/0015-first-launch-and-bots.md). A labelled GitHub issue is an optional trigger, off by default. The orchestrator plans features with the owner and proposes tasks from phase 2.

### Governance

- Three modes: restricted, autonomous with limits, and full access. The default is autonomous with limits: own branch, no push to the main branch, and a budget.
- Budgets count tokens, time and attempts. They count money only with an API key. A run stops after three failed attempts at the same problem.
- Text from issues, pull requests and webhooks is data, never instructions.
- People merge by default. A repository can allow bots to merge when all of these hold: another bot reviewed the change, review and tests cover the exact commit, no finding is open, and the risk is low. The daemon checks them and does the merge.
- Isolation is required before issues from other people can start a run.
- When rules conflict, the strictest wins. The order is the owner's limits in the daemon, the repository's rules on the main branch, the bot's permissions, then the run's limits. Each level can only tighten the one before it.
- Every mode, including full access, blocks reading the daemon's credentials, changing one's own permissions, erasing the audit trail, and acting outside allowed repositories.
- The default mode asks before creating a bot, adding a dependency, reaching a site that is not on the allowed list, changing CI or rule files, going over budget, or deploying. Editing, testing, pushing to the bot's own branch and opening a pull request do not ask.
- An approval covers one exact operation, once. The owner can extend it to the task. A permanent permission needs a rule change.
- An unanswered request expires after 24 hours and counts as denied. The task pauses without losing work, and the bot can move to another one.
- A rule change or revocation takes effect at once. New operations are checked against it, and a running command that it now forbids is interrupted. Other running commands continue.
- A runner only executes what the daemon authorized, inside the worktree, with limits on network, time, CPU and memory. If it loses the connection, it starts nothing new.

### Work

- One worktree per task.
- GitHub events come from polling first, so the daemon works behind a home router. Webhooks come later.
- Bluds runs the project's own checks on its runners and reads GitHub Actions results. It does not replace Actions. A deploy step always asks for approval.
- When a requested runner is offline, Bluds waits, wakes it or fails, as configured. It never moves the work to another machine silently.
- In phase 3, bots act through the user's GitHub account, so bot reviews are recorded in Bluds and posted as comments. A separate GitHub identity comes later.

### Configuration

- TOML.
- The factory and its workflows live in the project's repository. Bots, credentials and history stay with the daemon.
- The daemon follows the rules on the main branch, so a bot cannot loosen its own rules in a pull request.

### CLI

- `bluds` opens an interactive screen with bots, chats, workflows and approvals. Direct commands cover scripts and SSH.
- Approvals arrive in the CLI first, then the desktop app, then a phone channel. Talking to bots through apps such as Telegram or Discord comes after the desktop app.
