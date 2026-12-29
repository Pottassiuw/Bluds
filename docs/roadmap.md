# Roadmap

Bluds gives developers bots that work on code by themselves, under rules the developer controls. The first milestone is Bluds opening a correct pull request in its own repository.

What sets it apart: from issue to tested pull request, with its own harness, rules the daemon enforces instead of only asking for, and an MIT license.

This page records what is decided. Open questions live in GitHub Issues. Terms are defined in the [glossary](../GLOSSARY.md), and the reasons behind the hardest choices in the [ADRs](adr/).

## Phases

1. **Pilot:** the harness in the terminal with OpenAI, and Blood running on a Raspberry Pi 4. See the [spec](phase-1.md).
2. **Daemon:** permanent bots, governance, approvals in the CLI, and Claude.
3. **Issue to pull request:** GitHub events, runners and checks.
4. **Factory:** delegation by the orchestrator, workflows, and the remaining roles.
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

### Bots

- The orchestrator exists from the first start. After a provider is connected, it interviews the user and proposes a team, which one approval creates. The interview can be skipped.
- The first templates are orchestrator, implementer, reviewer and bug investigator.
- Any bot can create bots. A new bot needs the user's approval by default, and never gets more permission than its creator.
- Subagents need no approval. They share the budget of their run, and nesting has a depth limit.
- Each bot has one continuous chat. Each run has its own log, opened from that chat.

### Governance

- Three modes: restricted, autonomous with limits, and full access. The default is autonomous with limits: own branch, no push to the main branch, and a budget.
- Budgets count tokens, time and attempts. They count money only with an API key. A run stops after three failed attempts at the same problem.
- Text from issues, pull requests and webhooks is data, never instructions.
- People merge by default. A repository can allow bots to merge when all of these hold: another bot reviewed the change, review and tests cover the exact commit, no finding is open, and the risk is low. The daemon checks them and does the merge.
- Isolation is required before issues from other people can start a run.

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
- Approvals arrive in the CLI first, then the desktop app, then a phone channel.
