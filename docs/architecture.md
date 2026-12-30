# Architecture from request to pull request

The accepted [ADRs](adr/README.md) are authoritative. This walkthrough describes the intended Phase 2–3 design and supports [issue #30](https://github.com/Pottassiuw/Bluds/issues/30). The [roadmap](roadmap.md) distinguishes pilot code, prototype evidence and future work.

## Deployment boundary

```mermaid
flowchart LR
    Owner["Owner"] --> CLI["CLI / TUI"]
    Owner --> Desktop["Desktop"]
    CLI --> API["Daemon API"]
    Desktop --> API
    API --> Daemon["Blood daemon: policy, work, Bots and integrations"]
    Daemon --> DB[("SQLite and redacted evidence")]
    Daemon --> Provider["Provider integration on daemon machine"]
    Daemon --> GitHub["GitHub"]
    Runner["Runner: worktree, commands and Checks"] -->|"Outbound connection"| Daemon
    DB -. "Encrypted state copy" .-> Standby["Standby with independent sign-ins"]
```

Deploy one active Blood daemon per installation. Caddy and curl handle TLS as in [ADR 0002](adr/0002-curl-and-caddy-handle-tls.md). Even a co-located Runner uses the same execution boundary. The daemon owns decisions and evidence. Runners own workspace execution and durable receipts, and receive no provider or GitHub credentials. Standbys copy encrypted state and require their own local configuration and sign-ins. Follow ADRs [0004](adr/0004-hands-on-work-happens-on-runners.md), [0007](adr/0007-one-daemon-links-the-owners-machines.md) and [0008](adr/0008-another-machine-can-take-over.md).

## Client contract

[ADR 0017](adr/0017-clients-project-daemon-state.md) defines responsibility. The [Phase 2 owner client contract](phase-2.md#owner-client-contract) specifies local and remote authority, versioned reads, request receipts and preconditions. On disconnect, show stale data. On incompatible or superseded state, discard cursors and reload an authoritative snapshot. Graphical clients can later use the same rules and add notifications if measurements justify them.

The headless install has no windowing, animation assets, GPU, browser engine or desktop package dependency. Candidate desktop stacks should exercise the same narrow client contract against fixture data and a headless daemon. Start with the Linux Blood canvas prototype specified in [ADR 0001](adr/0001-blood-for-the-core.md). Compare native UI with a web-based shell only if the prototype falls short or a material trade-off needs testing. Native may have a smaller runtime but needs evidence for accessibility, text and graph interaction. A web shell offers mature semantics and layout tooling but must demonstrate Linux distribution compatibility, memory and secure process separation from daemon credentials. Ship only after the [accessibility and client budgets](design/system.md#acceptance-and-performance) pass. Asset format and rendering stack stay open.

## Request to merge

| Step | Daemon responsibility and stored decision | Authority |
|---|---|---|
| Owner plans in chat | `api` receives the request. `bots` records author, Conversation and proposed scope. Owner confirms the goal and Repository or edits the Orchestrator's Task breakdown | [0015](adr/0015-first-launch-and-bots.md) |
| Alternatively, owner labels an Issue | `github` verifies pinned owner and repository IDs, authorship, edits and label actor. It commits the admission result and cursor with the Task. The Task keeps the issue snapshot as untrusted data | [0011](adr/0011-github-polling-and-task-admission.md), [0016](adr/0016-daemon-modules-and-stored-data.md) |
| Both paths admit a Task | `work` owns the same Task entry, queue and Run lifecycle. `policy` checks scope and budgets. Missing Implementer or independent Reviewer surfaces an owner wait | [0009](adr/0009-durable-task-and-run-recovery.md), [0015](adr/0015-first-launch-and-bots.md) |
| Runner starts on the owner's PC | `runners` binds one eligible Runner/worktree and proxies Git. `providers` and `bots` resolve account, model and Bot version. `work` journals effects before dispatch. `audit` records results | [0012](adr/0012-runner-assignment-and-command-execution.md), [0014](adr/0014-provider-interface-and-accounts.md), [0010](adr/0010-cli-audit-trail.md) |
| A local Check fails | Keep the branch and evidence. Apply the local attempt limit. A missing Check definition, broken base or exhausted attempts waits for the owner. Passing Checks on the exact clean commit allow push and PR creation | [0013](adr/0013-checks-reviews-and-human-merge.md) |
| Actions complete and Reviewer finds a problem | `github` records external Actions and status evidence for the head. The independent Reviewer records a Finding at that commit. The Implementer fixes or disputes it. A Fix Round that changes the head repeats local Checks, Actions and review in order | [0013](adr/0013-checks-reviews-and-human-merge.md) |
| Hand off to owner | When ready, the Task waits for owner review. Only the owner merges on GitHub for Phase 3. `github` reconciles the remote outcome and `work` records terminal state, including missing evidence if merged early | [0013](adr/0013-checks-reviews-and-human-merge.md) |

Per [ADR 0016](adr/0016-daemon-modules-and-stored-data.md), each module owns its tables. `store` supplies transactions, migration and standby copies. `work` depends on neither GitHub nor chat. The API reads through module interfaces. Phase 4 adds the already planned workflows module. Start with `bots` owning Rooms, `github` owning linked Issue reads, `providers` owning Account status and `policy` resolving repository and Factory rules. Project is a grouping in the product. Finalize its storage ownership when cross-repository membership has a concrete consumer.

## Governance and evidence

Owner limits in the daemon, repository rules on the default branch, Bot permissions and Run limits are applied in that order. Each layer can only tighten. The [owner policy decision](https://github.com/Pottassiuw/Bluds/issues/5#issuecomment-8197883026), [ADR 0009](adr/0009-durable-task-and-run-recovery.md) and [ADR 0010](adr/0010-cli-audit-trail.md) define scope and enforcement.

The default is autonomous with limits alongside restricted and full-access modes. Every mode protects credentials, audit history, permission changes and repository boundaries. The default asks for Bot creation, new dependencies, unlisted network destinations, CI or rule changes and budget increases. Deployment always asks. An approval cannot make an unsupported operation available, including Phase 3 push of GitHub workflow files. Normal edits, tests, push to a Task branch and opening a PR are eligible subject to existing limits.

The owner sees the requested operation, winning rule, scope, exact target and expiry. A once approval is consumed durably with its operation. Task scope is an allowance evaluated against current policy. An unanswered request expires after 24 hours and counts as denied. The Task waits without losing work. Changes and revocations affect the next operation and interrupt a newly forbidden active command. Approval and merge-readiness indicators describe different evidence and decisions.

The CLI establishes an accessible timeline before desktop adds the same authorized view. Keep logs on demand and preserve redaction, retention, truncation and unavailable-evidence markers. The daemon writes intent and its audit record before an external effect. It commits domain state with the corresponding audit record and publishes change notices after commit.

## Recovery walkthrough

The [eight acceptance scenarios for issue #30](issue-30-scenarios.md) trace both admission origins through normal completion, daemon restart, Runner disconnection and quota exhaustion. They record the module, durable checkpoint, evidence, duplicate prevention and resume conditions for each path. [ADR 0009](adr/0009-durable-task-and-run-recovery.md#recovery-precedence) governs simultaneous blockers and lease handoff.

## Decision scope

| Topic | Disposition |
|---|---|
| Client responsibility, cross-client state and graphics isolation | One boundary in ADR 0017. ADR 0023 and the Phase 2 spec define authenticated snapshots and command outcomes |
| Room persistence and Bot collaboration | Extend author-attributed chat in ADR 0015. Reassess only if room authorization or lifecycle needs an independent data boundary |
| Issue ownership | ADR 0018 records the source-of-truth decision. Reopening sync requires a demonstrated need and an explicit source conflict policy |
| Workflow representation and Factory lifecycle | Proposed in ADRs 0019 and 0020 because versioning affects activation, policy and recovery |
| Provider Accounts | ADR 0014 remains the authority. Validate isolated refresh and concurrent Runs before changing behavior |
| Native vs. web desktop, assets and rendering | Keep ADR 0001's Blood-first prototype gate. Reversible art representation belongs in the brief. Choose toolkit and asset delivery only after the Linux and accessibility evidence |

## Contract resolutions for issue #30

| Gap | Resolution |
|---|---|
| Chat-only Run ownership and audit | A Conversation Run belongs to its turn and uses the common Run lifecycle without a Task or worktree lease. [ADR 0021](adr/0021-conversation-runs-have-no-task.md), [Phase 2 Run contract](phase-2.md#conversation-and-task-runs) |
| Runner and audit output limits | Limit stdout and stderr to a combined 64 KiB per command or Check. Apply the bound after each redaction stage. [ADR 0022](adr/0022-cap-command-output-at-64-kib.md) |
| Owner-client identity, revocation and retries | Use installation-scoped owner credentials separate from Runner keys, authenticated snapshots and durable command receipts. [ADR 0023](adr/0023-owner-client-access.md), [owner client contract](phase-2.md#owner-client-contract) |
| Git relay and remote effects | Phase 2 records operation, Repository and commit identities and local evidence. Prove safe ref updates and ambiguous-response recovery before enabling GitHub writes in Phase 3. [Git relay gate](phase-2.md#phase-3-git-relay-gate) |
