# Architecture decision records

ADRs 0001–0016 record existing decisions. An accepted decision describes the intended architecture and can precede implementation.

| ADR | Decision |
|---|---|
| [0001](0001-blood-for-the-core.md) | Blood for the core and a Linux canvas gate for the desktop |
| [0002](0002-curl-and-caddy-handle-tls.md) | curl and Caddy handle TLS |
| [0003](0003-two-ways-to-run-a-model.md) | Two provider loop types and fail-closed tool control |
| [0004](0004-hands-on-work-happens-on-runners.md) | Hands-on work happens on Runners |
| [0005](0005-study-reference-projects-without-copying.md) | Study reference projects without copying |
| [0006](0006-modular-daemon.md) | Modular daemon and distributed Runners |
| [0007](0007-one-daemon-links-the-owners-machines.md) | One authoritative daemon links the owner's machines |
| [0008](0008-another-machine-can-take-over.md) | Machine takeover |
| [0009](0009-durable-task-and-run-recovery.md) | Durable Task and Run recovery |
| [0010](0010-cli-audit-trail.md) | Redacted, append-only audit trail |
| [0011](0011-github-polling-and-task-admission.md) | GitHub polling and Task admission |
| [0012](0012-runner-assignment-and-command-execution.md) | Runner assignment and command execution |
| [0013](0013-checks-reviews-and-human-merge.md) | Checks, reviews and human merge |
| [0014](0014-provider-interface-and-accounts.md) | Provider interface and accounts |
| [0015](0015-first-launch-and-bots.md) | First launch, Bot identity and chat-first delegation |
| [0016](0016-daemon-modules-and-stored-data.md) | Daemon modules and stored data |
| [0017](0017-clients-project-daemon-state.md) | Accepted. Clients present daemon-owned state |
| [0018](0018-linked-issues-keep-source-ownership.md) | Accepted. Linked Issues keep source ownership |
| [0019](0019-versioned-repository-workflows.md) | Proposed. Versioned repository Workflows |
| [0020](0020-project-pinned-factories.md) | Proposed. Project-pinned Factories |
| [0021](0021-conversation-runs-have-no-task.md) | Accepted. Conversation Runs without a Task |
| [0022](0022-cap-command-output-at-64-kib.md) | Accepted. One combined 64 KiB output bound, superseding ADR 0012's per-end allowance |
| [0023](0023-owner-client-access.md) | Accepted. Owner-client access separate from Runner pairing |
