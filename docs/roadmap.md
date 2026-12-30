# Roadmap

The first engineering milestone is Bluds opening a correct pull request in its own repository. The change must pass repository Checks on a clean copy of the exact commit, gather external evidence and independent review, and reach an owner-controlled merge handoff. Use the [architecture walkthrough](architecture.md) to stage this work.

## Phases

| Phase | Delivery | Exit evidence |
|---|---|---|
| 1. Pilot | Blood and OpenAI in the terminal, plus a Pi 4 HTTP/SQLite pilot | Both [pilot tracks](phase-1.md) recorded as passing |
| 2. Daemon | [Daemon specification](phase-2.md). One authoritative Blood daemon, durable state, persistent Bots, continuous chat, owner policy and CLI approvals. Prepare standby-compatible storage. Validate supported provider integrations | An owner can delegate and resume work through CLI, verify evidence, revoke permissions and close clients without stopping the daemon. Test account and recovery boundaries |
| 3. Issue to pull request | Isolated distributed Runners, optional GitHub polling, exact-commit Checks and independent review. Add state copy and manual takeover. Automatic takeover follows under ADR 0008 | Bluds opens a correct PR in this repository. Replay and recovery cases produce a deduplicated Task, correct Fix Rounds and human merge |
| 4. Factory | Versioned Factory packages, constrained Workflows, Orchestrator delegation under policy, multi-Bot Rooms and additional Roles | One repository adopts and upgrades a Factory, runs a versioned Workflow through CLI and survives restart with visible execution evidence |
| 5. Desktop | Linux-first Home, Crew, Work, provider and governance surfaces and an infinite canvas for Edit and Observe | Shared daemon state and approvals, accessible Compact and canvas outline, graphics fallback and measured client budgets |
| 6. Memory | Local, optional and replaceable memory. Existing direction uses SQLite with vectors and excludes MCP | Establish value and owner control of stored preferences/context before choosing more indexing or retrieval infrastructure |

English first, then Portuguese. Keep the CLI usable for SSH and scripting throughout all phases. Phone approvals and external chat integrations follow the desktop. Shared company installations, multi-owner authorization and hosted SaaS are longer-term decisions.

## Status and evidence

| Status | What is known |
|---|---|
| Implemented in the repository | Blood workspace pinned to 0.0.26, CLI `login` and `fix`, OpenAI plan sign-in and streaming, local Git worktree loop, protected-path checks and local Run log under pilot constraints |
| Recorded pilot results | Three of three live example repairs with tests intact and a bounded failure. Separate Pi 4 HTTP/SQLite test persisted state across restart. [Phase 1 evidence](phase-1.md#recorded-evidence) |
| Prototype evidence | x86-64 Runner isolation and transport, x86-64 provider tool enforcement, and headless Antigravity sign-in on the Pi 4. The later Pi transport prototype exercised seven Runner connections. The same machine did not enforce the Runner memory cgroup limit and had no durable state test. [#7](https://github.com/Pottassiuw/Bluds/issues/7), [#8](https://github.com/Pottassiuw/Bluds/issues/8), [#9](https://github.com/Pottassiuw/Bluds/issues/9), [#16](https://github.com/Pottassiuw/Bluds/issues/16), [#24](https://github.com/Pottassiuw/Bluds/issues/24), [#28](https://github.com/Pottassiuw/Bluds/issues/28) |
| Decided | [ADRs 0001–0018](adr/README.md) describe the intended runtime and client boundaries. Phase 3 uses plan accounts under ADR 0014 and owner-only merge under ADR 0013 |
| Proposed | [Workflow and Factory models](automation.md), Rooms, desktop navigation, Gothic Engineering, client budgets and landing rendering feasibility |
| Unverified | Production daemon and standby recovery, Pi Runner memory gate, provider account separation and concurrent renewal, clean-commit Git relay integration, desktop platform and accessibility |
| Deferred | Metered API keys, first-party native Issue tracking and bidirectional sync, third-party issue admission, general-purpose automation, hosted infrastructure, skill installation pending governance and full Memory |

The older roadmap floated automatic low-risk merge and different provider billing assumptions. Phase 3 is governed by ADRs [0013](adr/0013-checks-reviews-and-human-merge.md) and [0014](adr/0014-provider-interface-and-accounts.md). Runtime authorization and audit behavior are summarized in the [architecture](architecture.md#governance-and-evidence).

## Decided

| Area | Reference |
|---|---|
| <a id="product"></a>Product | [Vision and principles](product/vision.md) |
| <a id="linked-machines"></a>Linked machines | [Deployment and takeover](architecture.md#deployment-boundary) |
| <a id="bots"></a>Bots | [First launch and Bot identity](adr/0015-first-launch-and-bots.md) |
| <a id="governance"></a>Governance | [Owner limits and approval handling](architecture.md#governance-and-evidence) |
| <a id="work"></a>Work | [Request to merge](architecture.md#request-to-merge) |
| <a id="configuration"></a>Configuration | [Daemon and repository TOML ownership](adr/0016-daemon-modules-and-stored-data.md#where-settings-live) |
| <a id="cli"></a>CLI | [Future CLI and desktop handoff](design-brief.md#exploration-and-handoff) |

### Scale

These are existing engineering targets to test against real projects, from [issue #3](https://github.com/Pottassiuw/Bluds/issues/3).

- 5 to 7 concurrent Bots with a Raspberry Pi 4 daemon, and 100 on the owner's PC. No fixed repository or Runner limit is planned.
- At least 95% of internal API operations in under 200 ms, excluding external calls. Work starts within 2 seconds when an eligible Runner has room.
- The queue survives restart and uses priorities, fair sharing and concurrency limits. Restart recovery targets 30 seconds, with reconciliation before repeating operations. Unknown effects wait for the owner even when they exceed that target.
- Benchmark latency, contention, queue delay and resource use before replacing SQLite or splitting a service. Keep one process and distributed Runners until optimization fails to meet a target. [ADR 0006](adr/0006-modular-daemon.md)
- Keep authorization and data access inside their existing boundaries. Add organization isolation and multi-owner storage only with a separate decision.

## Parallel design exploration

From Phase 2, brand and character studies, tokens, landing prototypes, desktop interaction fixtures, canvas experiments and rendering feasibility may run apart from the daemon delivery path. Use the [design brief](design-brief.md) and [proposed backlog](backlog-proposals.md). Release claims follow runtime evidence. Phase 5 is the production desktop and canvas milestone. Branding and renderer experiments do not gate the first PR.
