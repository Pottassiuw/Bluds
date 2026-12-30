# Phase 2 daemon specification

Implementation has started with the [local Conversation](#verify-the-local-conversation). The [Phase 1 pilot](phase-1.md) remains available. This is the implementation contract following [issue #30](https://github.com/Pottassiuw/Bluds/issues/30). The [architecture walkthrough](architecture.md) connects it to the Phase 3 Issue-to-PR path.

## Done when

An owner can install a headless daemon, connect a supported plan, approve a team, ask a Bot a question, and confirm a Task for a trusted enrolled Repository. An eligible Runner works on a dedicated branch, asks for approval where required and returns Check evidence and a local result. The owner can close the CLI, reconnect to the same state and inspect a redacted audit trail. Forced restart, Runner disconnect, provider quota and a lost command response are covered by the [acceptance cases](#acceptance).

Use one Blood daemon and SQLite. Phase 2 enables persistent Bots, chat, policy, approvals, a co-located Runner over the normal Runner interface and the first owner API. Preserve support for outbound remote Runners. Exercise the PC Runner against the Pi daemon before claiming that deployment supported. Remote Git fetch and push, pulling work from Issues, opening a PR, reviewer Findings on a PR, Fix Rounds and takeover execution ship in Phase 3. Standby replication and automatic takeover are outside the immediate slice. Advanced Factory and desktop work remain in their later phases. The GitHub step in setup can remain deferred. Phase 2 has no dependency on GitHub sign-in.

## Service and first launch

- Run the daemon as a dedicated OS user with private state, cache, logs and credential directories. Keep exactly one writer instance per installation. Use a stable installation ID and initial epoch. Local setup identifies the owner UID, configures the service and shows any privileged installation steps before execution. The approval CLI can run over SSH using the same local owner access.
- Persist setup progress with an idempotent creation step, including the initial Orchestrator. Resume at the first incomplete step after restart. Connect a supported Provider Account, offer the optional interview, then show the editable team proposal. One owner confirmation commits the selected Bots and settings together with its audit record. The owner can skip the interview and keep only the Orchestrator. [ADR 0015](adr/0015-first-launch-and-bots.md)
- A Bot has a stable ID. Owner changes produce a new immutable Bot version. Capture the Bot version, Provider Account, resolved model, Role and budget when a Run starts. Re-evaluate current policy before every operation. Removing a Bot stops its Runs and archives its Conversation. Preserve the distinction between capabilities a Bot may use and permissions it may grant.
- Start with the existing OpenAI loop behind the per-Run provider interface. Enable supported Claude Code and Antigravity versions only when confinement, supported sign-in and tool control are verified for that host. Provider programs get an account-specific sandbox and approved tool interface. On loss of control, refuse further calls and cancel in-flight work according to the provider and recovery ADRs. Store no provider sign-in in either SQLite database or on the Runner. [ADR 0003](adr/0003-two-ways-to-run-a-model.md), [ADR 0014](adr/0014-provider-interface-and-accounts.md)

## Owner client contract

The local owner control socket is the bootstrap and recovery entry point. The daemon binds a filesystem Unix socket in a protected runtime directory and verifies the configured owner UID against the kernel peer credential. A Runner or provider sandbox cannot reach it. Use a distinct remote HTTPS listener or route set behind Caddy and keep the upstream private. Remote owner access is opt-in. The daemon derives authority from the enrolled credential and route, never forwarded user headers, IP address or a Runner identity. [ADR 0023](adr/0023-owner-client-access.md)

1. The owner creates a named remote client invitation from the local socket. It is bound to the installation and owner-client purpose, expires after ten minutes, is single use and is invalidated by daemon restart. The recipient verifies the intended TLS endpoint and installation before exchange. Use the existing TLS boundary under [ADR 0002](adr/0002-curl-and-caddy-handle-tls.md).
2. The exchange returns one opaque bearer credential through HTTPS. Treat it as an owner credential. No credential in command arguments, URLs, logging, audit payloads, SQLite or provider sandboxes. The CLI uses a private credential file. The daemon keeps the verifier in its private machine-local credential store and non-secret client ID, expiry and revocation metadata in `state.db`. A grant is usable only after its verifier and committed enrollment record both exist. Consume the invitation with enrollment. If the exchange response is lost, list and revoke the incomplete client enrollment locally and issue a new invitation. Never redisplay the secret.
3. Use a 30-day absolute lifetime for remote credentials in Phase 2. Re-enroll locally when needed. The owner can list and revoke clients. Check access on every request and again inside the transaction for mutations, including expiry and client status. A revoke ordered before a mutation rejects it. An already committed decision stands and its actor remains visible. Disabling the remote owner API revokes its active grants and invitations. Re-enabling requires new enrollments. Revoking a client leaves authorized daemon work running. Revoking a Runner uses the Runner key path and pauses affected Runs.
4. Use pinned installation ID and protocol major version on connection. Mutations carry the current expected installation and epoch. Refuse a mismatch. Record `owner` and the presenting client ID or local access in the audit event. Local and remote clients act on the same owner state. Phase 3 copies only non-secret owner-client metadata and requires remote re-enrollment after takeover. No hosted login is needed.

### Requests and results

- Use JSON request/response contracts under `/v1/owner`, including on the local owner socket. Keep Runner routes under their own credential class and preserve the existing Runner wire contract. Prefer paged reads and refresh after commands. Return committed revisions, stable IDs and opaque page cursors. When an ordered snapshot expires, returns a stale cursor, or belongs to another installation or epoch, reload from the first page. Read by ID before acting on a stale detail. Phase 2 requires no owner event stream.
- Provide setup and team state, Bots and Conversations, Tasks and Runs, Approvals, Runner eligibility, Provider Accounts and redacted audit timelines and logs. Mutations cover onboarding, confirmed Task admission, posting a turn, changing owner limits, deciding an Approval, cancelling or resuming work, and managing enrolled access. Keep UI and direct CLI commands on the same handlers. Return stable outcome codes for denied, expired, stale target, unsupported and temporarily unavailable cases.
- Every owner mutation has a client-generated request ID. Store a compact receipt scoped to the installation and owner authority in the same transaction as the state change and audit. Record a fingerprint of the canonical non-secret command and its preconditions. For sign-in commands, fingerprint the attempt ID and action, and attach no submitted credential. Reusing the ID with the same command returns its earlier committed outcome or handle. Reusing it for a different command is a conflict. Lookup after response loss requires current owner access and can use a replacement credential. Keep receipts through Phase 2 so a stale duplicate cannot become a fresh write. Audit rejected decisions as appropriate without exposing an unauthenticated read of object existence.
- Approvals, invitation use, team acceptance, proposal confirmation, and edits compare the target state or revision when committing. A reply means the request committed, with a terminal outcome or ID to inspect. It does not mean a queued operation completed. Authentication exchanges return secrets once. Provider sign-in code submissions reference a one-time daemon-owned attempt and have no secret in command receipts. If completion is ambiguous, query the attempt and require explicit restart of sign-in when its completion cannot be established.
- A disconnected CLI can show already displayed views as stale. It cannot confirm work locally or invent a new request ID to retry an uncertain mutation. Authenticated callers can query the original receipt or refresh the affected record before deciding what to do.

## Stored state and transactions

| Owner module | Durable content used in Phase 2 |
|---|---|
| `work` | Tasks, Runs, queue, worktree lease, operation intents and recovery state |
| `policy` | Owner limits, authorization revisions, approvals, Task allowances and owner-client grants |
| `bots` | Setup progress, immutable Bot versions, team proposals, Conversation turns, Task proposals and Run links |
| `providers` | Provider Account metadata, budget usage inputs and account readiness. Local sign-in state remains machine-local |
| `runners` | Enrollment, revocation, Repository bindings, Runner assignments, last known eligibility and receipt linkage |
| `audit` | Redacted summaries and provenance, compact audit events and blob references |
| `store` | SQLite transactions, migrations and backup. Prepare state for the Phase 3 standby model |
| `api` | Owner command receipts and protocol surface. Ask owner modules for their data |
| `github` | Phase 3 integration. The Phase 2 Task entry is usable without it |

One module owns each table. `state.db` uses WAL with `synchronous = FULL` and one serialized writer. Maintain a monotonic `change_seq` for committed changes and the existing per-Task sequence for operations. Use `local.db` for machine-local caches and evidence paths. Required atomic changes belong to the same database. Before migration, take a consistent SQLite backup, gate readiness and dispatch until migration succeeds, and restore the backup when migration fails. Older binaries refuse newer schemas. [ADR 0016](adr/0016-daemon-modules-and-stored-data.md), [SQLite WAL](https://sqlite.org/wal.html)

Commit state and evidence in this order:

1. Write the accepted owner request or trigger reference, its domain change and audit together. For a turn, write its owner message with the Conversation Run link. For confirming a plan, commit the accepted proposal revision with its Task admissions. Issue admission in Phase 3 adds its verified event and cursor to the same Task transaction.
2. Before dispatch, write operation intent with the current authorization decision and consume any single-use Approval in the same transaction. Record dispatch and its durable Runner delivery sequence before sending to the Runner. Use the [acceptance barrier](adr/0009-durable-task-and-run-recovery.md#runner-acceptance-barrier) even for a co-located Runner. An intent with no dispatch record can continue with the same operation ID after policy and precondition checks. Write usage with the Run's budget checkpoint.
3. The Runner durably records acceptance before starting a journaled effect. Commit terminal operation metadata and audit before acknowledging the receipt. Redact before committing or displaying any evidence. Write any stored bulk result atomically before referencing it or record why it is unavailable. A crash can leave an unreferenced blob for cleanup. It cannot leave a committed pointer that pretends the write succeeded.
4. Publish in-process notices only after commits. Use stored records to rebuild the queue, pending Approval and receipt state on restart. No second event database or broker is needed.

## Conversation and Task Runs

| | Conversation Run | Task Run |
|---|---|---|
| Admission | One explicit owner turn or retry. `bots` records the durable link to `work`'s Run ID | Owner confirmation admits one Task per approved proposal item. `work` admits it through the same entry that Phase 3 Issue intake uses |
| Context | The current Conversation, Bot version, an older-history summary, recent messages and explicit authorized references | Task goal, pinned Repository, Bot version, applicable policy, budget, worktree and prior Run handoff |
| Tools | Interview proposes a team. Normal chat may answer, propose and read redacted metadata or use typed Runner reads on an enrolled Repository's pinned revision. A busy Bot uses a redacted progress snapshot. No access to the active worktree, shell, project writes or operation approvals | Structured tools authorized per operation. Commands, file writes and Checks run on the Task's pinned Runner |
| Capacity | At most one live reply per Conversation. A busy Bot may reply using a separate short read-only slot, still counted against provider and daemon concurrency | One active Task slot per Bot by default. Per-Bot, Repository, Runner and daemon concurrency caps, plus provider capacity. Waiting Tasks free the Bot's slot |
| Interruption | Preserve the owner message and terminal error or interrupted state. A retry creates a new Run for the same turn on owner action. No automatic resending after restart | Reconcile the operations and worktree lease first. Resume as a fresh Run, with settled outcomes and a redacted handoff |
| Evidence | One durable assistant message on success plus Run result, Bot/account/model, timestamps, usage and denied reads keyed by Run ID. Store the final message and Run completion atomically. Partial output cannot become a completed answer after restart | One Task timeline ordered by sequence across Runs, including decisions, command evidence, approvals, handoffs and latest outcome |

Conversation Runs need no Task or worktree lease. Show quota, sign-in or provider failure on the affected turn without creating a waiting Task. Check account capacity before offering a busy reply. Keep authorized Conversation messages until owner deletion or archival according to ADR 0015. Optional bulk transcripts for terminal Conversation Runs use ADR 0010's age and size policy, with terminal Run as the pruning unit. History persists when those blobs expire. Task timelines link to a related turn by reference. [ADR 0021](adr/0021-conversation-runs-have-no-task.md)

When the owner changes active work from chat, record the intended change separately from the message. The owner can stage it for the next Run or cancel the current Run and apply the change after reconciliation. Keep the Task's worktree. Changed goal or target invalidates related pending approval preconditions.

## Task execution and governance

1. **Enroll a Repository.** Start with an owner-selected, trusted local Git source already present on an eligible Runner. The owner identifies the default ref and confirms the repository mapping. The Runner exposes a controlled read of the committed default-branch policy and base revision. The daemon evaluates those rules. Worktree content and model output cannot edit the daemon's effective policy. A missing or invalid required policy or Check definition blocks the corresponding operation with an owner-facing reason. When the current default-branch rules cannot be verified, wait before authorizing new effects. A stable Repository ID and approved base are part of admission. Phase 2 does not require remote fetch or write credentials.
2. **Admit and queue.** The Orchestrator presents the goal, Repository, role bindings and budget. Confirming an exact proposal revision creates Tasks atomically with their origin and audit. Deduplication arises from the accepted proposal item and owner receipt. Use the strictest of daemon, default-branch Repository, Bot and Run limits. At dispatch, select an eligible Runner and bind the Task's worktree and `bluds/<task_id>` branch. Keep them across Runs and waits. Record the lease and dispatch intent before effect. Use the existing priority, fairness and aging rules in [ADR 0009](adr/0009-durable-task-and-run-recovery.md).
3. **Run isolated work.** Use the same Runner protocol for local and remote, authenticated outbound SSE control plus HTTP POST/GET. Follow sandbox, file confinement, egress, resource controls and sanitized Git settings from [ADR 0012](adr/0012-runner-assignment-and-command-execution.md). A failed self-check makes the Runner ineligible, including when the OS reports a configured memory limit without enforcing it. Only report Pi Runner support after [#28](https://github.com/Pottassiuw/Bluds/issues/28) verifies the actual setting. The daemon can run on a Pi with an eligible remote Runner.
4. **Evaluate each effect.** Default to autonomous with limits. Enforce owner ceilings, current policy revisions, operation and target scope, approved repository or network access, time, tokens and attempt budgets. Apply the permanent protections from [the governance decision](https://github.com/Pottassiuw/Bluds/issues/5#issuecomment-8197883026). Journal every command and mutation first. Re-check policy before dispatch and before applying an Approval. A changed rule can deny or cancel a now-forbidden operation. A revoked Runner starts nothing new.
5. **Decide an Approval.** The Task waits with a redacted description, target version, rule and expiry. End the current Run and free its slot. Allow once, allow for the Task where policy permits, or deny. An unanswered request expires after 24 hours and counts as denied. The first valid decision commits. After denial or expiry, leave the Task waiting for the owner. Resuming under the same rules requires a fresh decision for any gated operation. For a once approval, use the [pending Run and lease contract](adr/0009-durable-task-and-run-recovery.md#approvals-on-resume). The approved operation, budget and result belong to that pending Run. Start its provider loop only after the result commits and current authorization is checked. A Task allowance cannot lift a ceiling and is re-evaluated for every operation.
6. **Return local evidence.** Record configured Check results and the tested commit or explicitly dirty worktree. A clean commit can be checked on a detached worktree to exercise the future push gate. Report a passing Check only for the state it covered. Keep the local result on the Task branch with a visible diff and evidence. Failed Checks follow the budget and owner wait paths. Phase 3 applies [ADR 0013](adr/0013-checks-reviews-and-human-merge.md) to clean-commit pushes, external checks, review, fixes and merge.

## Command output and audit

Apply [ADR 0022](adr/0022-cap-command-output-at-64-kib.md). Bound each command or Check result to 65,536 bytes of redacted output across both streams. Track chunk stream and observation order. For a truncated result keep up to 32,768 bytes at each end, respecting display-safe encoding boundaries. Truncation metadata is separate. Use bounded capture and redact across chunk boundaries before retaining output. The daemon re-redacts and re-applies the total cap before storage, model handoff or display. If either redaction stage cannot safely produce a payload, return unavailable evidence with the reason. Result upload uses a bounded HTTP request referenced by `op_id`. SSE frame sizing is independent.

The Runner result hash refers to its redacted result. Use the Runner receipt identity and this hash for duplicate uploads and reconciliation. The blob hash in the audit record refers to final daemon-redacted bytes. The daemon acknowledges only after storing the operation result and redacted evidence or an explicit unavailable marker. The Runner retains bounded result bytes until acknowledgement and the compact receipt for 24 hours thereafter. Keep credential values and unmanaged full output out of CLI history and audit. Follow [ADR 0010](adr/0010-cli-audit-trail.md) for storage limits, terminal Task pruning, audit scrub and disk failure. A denied read is auditable even when an ordinary allowed read skips the operation journal.

## Recovery

[ADR 0009](adr/0009-durable-task-and-run-recovery.md#recovery-precedence) defines the canonical order of simultaneous blockers. The CLI displays Runner availability, Run state, Task wait reason, lease hold and last known operation state separately. A reconnect can trigger reconciliation. A report of connectivity alone changes none of the durable operation results. Closing the owner CLI does not pause work.

| Simultaneous failure | Required Phase 2 result |
|---|---|
| Provider quota ends while Runner is disconnected after dispatch | After reconciliation fails to prove the effect, show `unknown_outcome` and retain the worktree lock. Keep quota as a separate blocker. A reconnect without a matching receipt cannot move the Task to quota wait. Once the daemon reconciles the operation and confirms the old writer stopped, quota still blocks dispatch |
| Owner cancels while Runner is offline and credential expires | Keep Run `cancelling` and the worktree locked. Show unknown outcome if a dispatched effect is unresolved. Sign-in on another client cannot clear either hold. After confirmed stop and effect reconciliation, honor the recorded cancellation. A later owner-requested retry still checks sign-in |
| Runner reconnects during daemon restart after a rule changed | Rebuild and compare the barrier and receipts before permitting a new lease. Reject stale delivery or revoke the forbidden operation. When an unused Approval is invalidated before intent, do not consume it. After consumption, the old Approval remains used even if the unsent intent is cancelled |
| Sign-in and quota both hold a Task after effect reconciliation | Show `sign_in` first. Reauthentication alone leaves `quota` in effect. Any unresolved owner decision continues to block after both account conditions clear |
| Delayed delivery after acknowledged receipt expires, including after Runner restart | Reject execution using the persisted barrier. If the daemon has an unresolved outcome, the stale reply does not settle it. Reject gaps without queuing them. Retirement fills only the missing position for that specific binding |
| Restore an older daemon backup with a live Runner, or detect a restored Runner journal | Disable affected dispatches. Reconcile live barriers and evidence, refuse to reset a barrier to match a copy, and fence a Runner with rolled-back state before re-enrollment. Never assume a missing command is safe to replay |

Respect the [account concurrency gate](adr/0014-provider-interface-and-accounts.md#account-concurrency-gate), including renewal during busy replies and recovery. Phase 2 proves restart reconciliation and backup/restore correctness under one daemon. The [Phase 3 scenarios](issue-30-scenarios.md) cover both Task origins and the PR handoff. [ADR 0008](adr/0008-another-machine-can-take-over.md) still governs future takeover.

## Phase 3 Git relay gate

The Phase 2 Runner contract carries stable Repository, Task, Runner, operation and commit identities and can provide local exact-commit evidence. Both origins in #30 converge at the same admission interface. The relay uses those identities in Phase 3, with the daemon holding the repository credential. Before enabling writes, verify ordinary fast-forward pushes and merges, new branch creation, packed and thin objects, stale remote heads, failed proof, disconnect after acceptance, and retry after reconciliation. Require the configured Check evidence for the exact intended commit and proof for the permitted ref update. If the daemon cannot establish ancestry or determine the remote outcome, refuse the push or wait for the owner. For branch creation, check absence of the expected Task ref and bind the new head to the authorized commit and enrolled Repository. A size-limit approval cannot substitute for that proof. The relay specification and executable validation belong to Phase 3 under [ADR 0012](adr/0012-runner-assignment-and-command-execution.md) and [ADR 0013](adr/0013-checks-reviews-and-human-merge.md).

## Delivery order

1. Boot the service with checked migrations, local owner access, receipts and a read-only status command.
2. Add persistent Bots, setup, plan-based OpenAI and Conversation Runs with deterministic provider fixtures. Prove client closure, explicit turn retry and audit retention.
3. Add trusted Repository enrollment and normal Runner transport, local Task admission, eligible execution, the Approval boundary and recovery. Validate disconnection and cancellation before broadening provider support.
4. Enable remote owner access and supported external provider programs after credential and sandbox verification. Produce the PC Runner and Pi daemon evidence. Feed any missing Git relay data contracts into Phase 3.

## Acceptance

| Case | Pass condition |
|---|---|
| Headless setup | Clean Linux daemon startup, resumable setup, no graphical or hosted service dependencies, atomic team approval |
| Owner identity | Wrong local UID, Runner credential, wrong installation, expired or reused code, expired credential and disabled remote access cannot act as owner. Revocation races are ordered with mutations. Audit attributes the client without recording the secret |
| Durable decisions | Losing a response and resending the same request ID cannot duplicate a Task, create a second reply or consume an Approval twice. Two clients racing on one decision see the committed result or a stale-target error |
| Conversation isolation | A busy Bot can report progress when capacity permits. Its reply has no worktree lease or shell, and failure or restart leaves visible evidence without duplicate assistant messages. Pruning optional blobs preserves history |
| Runner isolation | A trusted local Task writes only in its worktree using an eligible Runner. Invalid sandbox, offline Runner and failed authorization produce visible reasons and no dispatch |
| Audit bounds | Mixed streams below, at and above the limit, multibyte text and redaction across chunk boundaries stay within the final byte cap. Show truncation and unavailable evidence. Duplicate upload after lost acknowledgement preserves one result |
| Fault recovery | Forced exits before intent, after intent, after Runner acceptance and before daemon acknowledgement recover safely. A missing receipt leaves work paused. Verify Approval expiry and changed-policy cancellation with controlled clocks and scripted events |
| Provider readiness | Replay quota, expired sign-in, disconnect and misconfigured tool controls. Other accounts continue. Validate supported same-provider account concurrency under [#31](https://github.com/Pottassiuw/Bluds/issues/31) before enabling it |
| Platform and scale | Record measured startup, queue delay, recovery and RSS separately for Pi daemon, PC Runner and co-located tests. Use the [roadmap targets](roadmap.md#scale) and keep throughput results distinct from release guarantees |


## Verify the local Conversation

Build with Blood 0.0.26 from the checkout root. The CLI uses curl with Unix socket support. The integration test uses Python's standard library.

```sh
mkdir -p build
(cd cli && blood build -o ../build/bluds)
python3 tests/test_local_daemon.py -v
blood test
```

For a headless service, run the binary as a dedicated Linux user. Give the service a private state directory with mode `0700` and a runtime directory with mode `0750` owned by the service user and a group that includes the owner. The socket is created with mode `0660` and inherits the service's group in a standard systemd layout. The daemon checks `--owner-uid` against the kernel peer UID on every connection.

A systemd service can use the following settings with an existing `bluds` service user, an owner-access group, and the configured owner's numeric UID in place of `1000`. The executable path must point to the installed binary.

```ini
[Service]
User=bluds
Group=bluds-owner
UMask=0077
StateDirectory=bluds
StateDirectoryMode=0700
RuntimeDirectory=bluds
RuntimeDirectoryMode=0750
ExecStart=/usr/local/bin/bluds daemon --state-dir /var/lib/bluds --socket /run/bluds/owner.sock --owner-uid 1000
```

For the scripted demonstration, add `--test-reply-file /var/lib/bluds/test-reply` to the daemon command. Start with that file absent. Use `bluds status` to read the installation ID and epoch, then post a turn.

```sh
bluds ask --installation-id INSTALLATION_ID --epoch 1 --request-id demo-1 "Is the daemon running?"
bluds conversation
bluds tasks
```

The `ask` command exits with the committed turn and Run IDs. Publish one UTF-8 reply of up to 4 KiB by renaming a file into the configured path inside the service's state directory. `bluds conversation` then shows the answer. Restart the daemon to read the same result and use `bluds receipt demo-1` to recover the original command receipt. If a restart interrupts a turn, publish a reply and explicitly retry against the last Run shown in the Conversation.

```sh
bluds retry --installation-id INSTALLATION_ID --epoch 1 --request-id demo-retry-1 --expected-run-id RUN_ID TURN_ID
bluds audit
```

The local Conversation and audit views show recent entries. Scripted replies are opt-in. Live Provider Account onboarding and Task execution arrive in later slices.
