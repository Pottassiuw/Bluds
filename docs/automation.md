# Workflows and Factories

Status: proposed Phase 4 runtime and Phase 5 desktop behavior. [ADR 0019](adr/0019-versioned-repository-workflows.md) and [ADR 0020](adr/0020-project-pinned-factories.md) record open architecture choices. Begin with repository TOML, a daemon module and the CLI.

## Workflow model

A Workflow is a versioned definition. A Workflow Execution is one trigger occurrence at a pinned revision. It owns progress through blocks and links to Tasks and Runs created by the daemon. A Bot never edits the active definition through ordinary execution. A Project Workflow with code changes names the target Repository for each Task.

| Blocks | Behavior |
|---|---|
| Event triggers | Start with an explicit owner invocation and admitted engineering events such as a Task result. Evaluate schedules and webhooks after the first reliable flow. A GitHub Issue trigger still satisfies ADR 0011 |
| Conditions and branching | Evaluate typed event fields and durable results. Pick declared branches and record skipped blocks. No arbitrary evaluation of external text |
| Bot and Task blocks | Bot blocks select an authorized Bot or Role and explicit input context. Code-changing work calls the shared Task entry and owns a Task worktree. A later action can reference the Task and wait for its result |
| Checks and approvals | Inspect exact-commit evidence, invoke named Checks through the existing Runner path when supported, or wait for a daemon policy approval. The graph can require stronger evidence. It cannot waive the push or human merge gate |
| Parallel and join | Fan out independent branches under normal concurrency limits. Join on all required branches reaching their declared successful state, distinguishing skipped optional branches from failed required ones. Use one writer for a Task worktree |
| Failure and retry | Stop, wait for the owner or follow a declared failure branch. Retry only bounded, settled outcomes with backoff and a durable counter. An ambiguous external result must be reconciled before retry |
| Notifications and reuse | Send owner-facing summaries through the Inbox or CLI initially. Use immutable, validated reusable definitions and Factory templates. Defer general-purpose connectors, scripts and arbitrary loops |

### Activation and execution

- Read definitions from the default branch and validate on draft save and again before activation. Check schema compatibility, stable unique IDs, ports, edge references, reachable triggers, condition types, Role and Repository bindings, budgets and approval references. Reject graph cycles, including recursion through reused definitions. Bounded retries use the step policy. Handle a chain of separate triggered executions with same-cause deduplication and a configured chain or rate ceiling.
- Pin the normalized semantic revision and provenance commit when admitting an execution. Editing a draft or repositioning blocks cannot change active work. A validated later revision applies to future trigger occurrences. If a change is invalid, show the failing definition and pause new admission for that Workflow until the owner corrects or explicitly restores an eligible revision. Current revocations and stricter policy still apply to earlier executions.
- Use a durable receipt keyed by Workflow identity and stable trigger occurrence, independent of the selected revision. An owner command has a request identity, a scheduled occurrence has a schedule identity and due time, and a GitHub event uses source IDs under ADR 0011. Atomically admit the execution and its receipt, with a source cursor where applicable. After a replay, recover the prior execution rather than admit the event under a newer revision.
- Record block transitions, inputs and output references in SQLite. Keep an execution/block dispatch identity that resolves to existing Task or operation IDs across retries and restarts. Persist progress and effect intent before dispatch, reconcile uncertain effects under [ADR 0009](adr/0009-durable-task-and-run-recovery.md), and rebuild pending work from stored state after restart. Reuse current operation journals, audit and takeover fencing. A replayed graph block cannot create a second Task, approve twice or push a branch twice. Missing standby receipts require reconciliation before work continues.
- Bound active executions, fan-out and queued work per Workflow and Project, within global, Repository, Bot, Runner and Provider Account limits. Claim one runnable block per occurrence. Dependents wait until predecessor results are durable. Cancel through the daemon, propagate to the execution's owned work within policy, and show whether a linked Task continues or has stopped. An execution waiting on the owner consumes no active Runner slot.
- The policy module evaluates actions at dispatch and when an approval is used. Preserve provenance for the trigger, definition revision, effective rule, Task, Run and external result. Test restart immediately before and after effect dispatch, duplicate trigger delivery, quota and offline waits, approval expiry, tightened policy and ambiguous takeover.

## Infinite canvas

**Edit mode.** Add and connect typed blocks, edit settings in an inspector and preview validation errors by block and edge. Provide pan, zoom, fit, search, keyboard navigation, add/connect controls and a linear outline for editing without dragging. Show executable diffs, base revision and separately preview layout edits. Saving creates a draft against a known Git revision. Hand off to a normal reviewed default-branch change. A stale base produces a conflict with a reload/diff action. A desktop client uses the daemon's validation and activation paths.

**Observe mode.** Open the execution's pinned definition with current or historical block states, timing, dependencies, current Bot and exact wait reasons. Surface branches that were skipped, retry limits, failed outputs and pending Approvals. Drill into Task, Run, log and audit evidence without losing the graph context. Offer the same evidence through an accessible chronological outline. Actions such as cancel, retry or approve are authorized commands with live preconditions. A stale or disconnected view shows its last confirmed state. Closing either mode leaves daemon work running.

**Layout.** Propose an optional repo-sidecar file for coordinates and group cosmetics keyed by stable block IDs. Old or missing layout can fall back to deterministic placement. Discard orphan positions from the rendered view. Selection, viewport, temporary overlays and panel width are client-local. The executable TOML and pinned execution state remain legible in a text client. Set a prototype graph size and use the [canvas budget](design/system.md#acceptance-and-performance) to test both modes.

## Factory lifecycle

A Factory packages policy, Roles, Task templates, Checks and Workflows. Start with a named local package, using default-branch repository TOML plus referenced definitions. Show content revision and provenance. A Project adoption shows which enrolled Repositories accept that revision and where their restrictions differ.

1. **Create and inspect.** Define Roles and grant ceilings, Task templates, named Checks, required review and Workflow templates. Show a read-only preview of the resulting policy. Select a repository scope and describe when the factory applies.
2. **Adopt.** Compare current and proposed effective rules, bindings, Check commands and scopes. Validate missing Roles, no independent Reviewer, invalid workflow references and attempted relaxations. Review a repository change and record the resolved revision for newly admitted work.
3. **Use and observe.** The Task view shows applied revision, prerequisites, remaining evidence, role assignments and escalation. The daemon authorizes operations using current limits. A Factory can tighten policy through the repository layer. It cannot authorize more than the owner, Bot or Run permits.
4. **Upgrade and roll back.** Compare versions before applying. Include changed policy, permissions, Check commands, templates, activation behavior and affected Repositories. Show active Tasks and executions staying pinned to their starting definitions, subject to the current safety rules and Checks required for any new push. Validate the merged revision before new adoption. Roll back future work via a reviewed repository change and retain historical version links.

| Rule or evidence | Proposed scope |
|---|---|
| Definition of Ready | Repository and goal specified, risk classified, role bindings present, and any required owner confirmation obtained before scheduling |
| Definition of Done | Required Checks and review on the current commit, no open Finding or conflict, plus project-specific evidence. Present readiness and recorded merge as distinct states |
| Risk and escalation | Owner-configured levels can require stronger approval, tighter budgets and escalation on blocked or disputed work. Unclassified high-impact work pauses for the owner |
| Independent review | Preserve separate Implementer and Reviewer. Additional review or evidence needs a defined policy and ownership |
| Fix Round and attempts | Keep the Phase 3 ceiling and separate counters in ADR 0013. Factories may tighten automatic rounds and escalate when exhausted |
| Repository restrictions | Respect default-branch policy, allowed repositories, scoped network egress and sensitive-file rules. Reject attempts to broaden an inherited ceiling |

The acceptance fixture is one repo adopting a small Factory, upgrading it with a visible effective diff, continuing a pinned execution under current revocation rules and rolling back subsequent work. Keep remote registry, cross-installation distribution and multi-tenant policy out of initial scope.
