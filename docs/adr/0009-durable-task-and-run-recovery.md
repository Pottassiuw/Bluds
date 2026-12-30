# Durable Task and Run recovery

For Task-free Conversation Runs see [ADR 0021](0021-conversation-runs-have-no-task.md). [ADR 0022](0022-cap-command-output-at-64-kib.md) specifies the exact output cap.

Bluds runs as a single Blood daemon backed by SQLite, with runners on separate machines and model loops that may be run by unmodified CLIs such as Claude Code and Antigravity. When a daemon crashes, loses a connection, or fails over under [ADR 0008](0008-another-machine-can-take-over.md), resuming safely matters more than resuming fast: a dropped command must never run twice without knowing whether the first attempt finished.

## Decisions

### Three durable state machines

- **Task** (owns one worktree, branch, and at most one pull request): `queued` -> `active` <-> `waiting` (`approval`, `quota`, `sign_in`, `offline_runner`, `unknown_outcome`, `owner_decision`, `checks`, `owner_review`) -> `done` | `failed` | `cancelled`.
- **Run** (one Bot attempt): `pending` -> `running` -> `cancelling` -> `succeeded` | `failed` | `interrupted` | `cancelled`. Waiting lives only on the Task. A pause ends the active provider loop. A Run may remain `cancelling` while its stop is unconfirmed. A fresh Run resumes when unblocked. [ADR 0013](0013-checks-reviews-and-human-merge.md) defines `checks` and `owner_review`, and [ADR 0014](0014-provider-interface-and-accounts.md) defines `sign_in`.
- **Operation** (every `run_command` and every mutating file, git, or GitHub call): `intended` (with approval marked used if required) -> `dispatched` -> `succeeded` | `failed` | `cancelled` | `unknown`. Pure read-only operations skip the journal.
- **Subagents** share their parent Run's lifecycle and cancellation token and get no separate recovery state (only an optional `subagent_id` tag on operations for tracing).

### Operation IDs, fencing, and durability

- Each journaled operation gets a globally unique `op_id` (UUIDv7), the daemon's takeover `epoch` from [ADR 0008](0008-another-machine-can-take-over.md), and a monotonic per-Task sequence number (`task_seq`).
- The daemon's SQLite database runs in `WAL` mode with `synchronous = FULL` so a power cut cannot drop committed `approval_used` or `op_intended` rows, and maintains a monotonic `change_seq` for Phase 3 standby copying.
- Each Runner journals acceptance durably before starting an effect. It keeps capped stdout/stderr under [ADR 0022](0022-cap-command-output-at-64-kib.md) until the daemon acknowledges the result, then retains a compact receipt for 24 hours. The [Runner acceptance barrier](#runner-acceptance-barrier) survives receipt collection.
- On handshake, a runner reports every unacked operation in its journal, even if the server has never seen that `op_id` (closing the standby replication lag gap in [ADR 0008](0008-another-machine-can-take-over.md)). Unknown-to-server operations block new work on the affected Task and worktree until reconciled or cleared by the owner.

### Runner acceptance barrier

Use one contiguous persistent delivery sequence per paired Runner identity and authority epoch. This is separate from `task_seq` (audit order) and SSE `seq` (transport replay). The daemon allocates a sequence with the durable dispatch record and binds it to the immutable operation ID, target, fingerprint and Run lease. Retransmissions keep the same binding. The Runner stores the highest accepted authority epoch and highest consecutively accepted or retired delivery sequence for that epoch.

- In the current epoch, the next sequence can be accepted only with current authority, a valid matching lease and available journal capacity. Persist both the acceptance record and the sequence advance atomically before any spawn or mutation. A crash after acceptance does not authorize starting the operation again. Report a conclusive result if recoverable, otherwise report uncertainty. Once acceptance is recorded the daemon can deliver the next sequence without waiting for the command to finish.
- For a sequence at or below the barrier, return the existing receipt if available and matching. Reject a mismatched binding. Once the receipt is pruned, return “stale, receipt unavailable” without starting work or asserting any outcome. Reject a gap and request the missing sequence. The Runner need not queue out-of-order commands. A delayed message from a lower epoch is always rejected.
- If dispatch was durably recorded but the daemon withdraws it before confirming acceptance, it can send an authorized retirement for the same binding. For the next sequence, the Runner may record `never_started` and advance its barrier atomically. If already accepted, retirement cannot overwrite that outcome or stop a running command. Use cancellation and reconciliation. A retired sequence cannot be assigned to another operation.
- Only accept new delivery on a live connection that completed reconciliation. After either side restarts, compare authority, barrier and dispatch records, and exchange all unacknowledged receipts. An older daemon cursor never resets the Runner barrier. A barrier proves rejection of stale delivery and closure of the sequence gap. Only an authoritative receipt or independently conclusive evidence settles the operation. Keep each slot bound until the Runner has accepted or retired it. Bound unacknowledged operations by a configured in-flight limit and stop accepting when receipt capacity is exhausted. Prune acknowledged detail after 24 hours without pruning the barrier. If the acknowledgement or bound receipt is missing, retain it or apply backpressure.
- On takeover, the higher epoch fences the old stream under [ADR 0008](0008-another-machine-can-take-over.md). Reconcile old-epoch effects and leases before opening work on affected bindings. Sequence numbers can start afresh for the new epoch, but an old unresolved effect cannot be repackaged as a new operation. Deliberate daemon restore starts with dispatch disabled. Reconcile with the live Runner barriers, retained receipts and Git state before rebuilding the cursor. If a copied database is behind and the affected operations cannot be mapped, quarantine the affected Runner bindings until owner reconciliation. A restored or lost Runner journal is ineligible under its old identity. Fence the old worker, reconcile its workspaces and enroll a new identity before dispatch. If both stores could have rolled back, require explicit owner reconciliation and a fresh fenced execution context. Restarting from intact durable state needs no new pairing.

This keeps replay metadata proportional to enrolled Runners plus bounded outstanding and recently acknowledged receipts. Rate-limit acceptance when the configured receipt capacity would be exceeded within the retention period. An expiring replay cache alone leaves old deliveries executable. Unbounded per-operation tombstones are unnecessary because the durable high-water mark rejects old positions.

### Reconciliation and fresh-Run handoff

- After a crash, takeover, or dropped provider connection (see [issue #9](https://github.com/Pottassiuw/Bluds/issues/9)), the daemon reconciles every `dispatched` operation against the runner journal and read-only git or GitHub state before starting another Run.
- If a dispatched operation lacks conclusive evidence when reconciliation is required, it becomes `unknown`. The Task waits under the [recovery precedence](#recovery-precedence) below. An unknown operation is never automatically retried.
- When every prior operation is confirmed settled (`succeeded`, `failed`, or never started), the daemon may auto-queue a replacement Run, up to 2 recovery Runs per rolling 15-minute window with exponential backoff, before pausing for the owner. This cap is separate from the 3-attempt limit on model logic failures.
- Every recovery Run starts fresh from a daemon-owned Task handoff summary (goal, prior Run outcomes, reconciled operation results, dirty-file summary, and pull request/check state). Bluds never resumes provider-native CLI sessions across crashes or disconnects.

### Approvals on resume

1. The owner decision records an approval bound to the exact tool, normalized arguments and target fingerprint. The Run that requested it has stopped. Once the former lease is settled and the Task is eligible, reserve a new `pending` Run and acquire its exclusive `(run_id, epoch)` worktree lease. That Run owns the approved operation. No provider loop is open.
2. Revalidate the approval, target, current policy, account eligibility and budgets. Atomically consume the approval with operation intent and its audit record. Eligibility failure before consumption leaves the approval unused, subject to expiry or invalidation. A known changed target or newly forbidden operation requires a new approval if policy later allows it.
3. Revalidate again when committing dispatch. If authorization changed first, cancel the unsent intent, record the reason and keep the approval used. A durable dispatch may have reached the Runner. If authorization changes after that boundary, suppress any unsent delivery and retire its position where possible. Otherwise cancel the operation, refuse further work and reconcile. Any late result records what actually happened.
4. Attribute operation budget and elapsed execution to the pending Run. Charge model usage only for actual provider activity. Keep the approval requester Run and owner decision in the audit links, alongside the executing Run ID, operation ID, budget charge and result. A pre-loop operation alone does not count as a failed model-logic attempt.
5. Persist the result, budget and audit before acknowledging the Runner. If the result is settled and current eligibility still holds, launch the provider loop in the **same** Run using the result in its handoff. Keep the lease through that Run and release it only after the Run is terminal and the effects and old writer are settled. A failed but settled operation may enter the handoff when policy allows continued work. If continued work is cancelled or the account becomes unavailable after the result commits, end the pending Run without launching the provider. Release the lease once safe, record the Task outcome or wait reason, and carry the durable result into any subsequent Run. Task-scope approvals remain policy allowances checked per operation.

| Crash boundary | Recovery |
|---|---|
| Before intent | Recover or release the pending reservation after checking the prior lease. The approval is unused. Revalidate before consuming it |
| After intent, before dispatch record | The operation was never sent. Revalidate before continuing the same intent under its pending Run. If invalid or arguments cannot safely be recovered under ADR 0010, cancel it and require a fresh decision as appropriate |
| After dispatch record, before settled result | Reconcile the same identity using the barrier and journal. A valid retirement can prove it never started. If the outcome is unknown, hold the lease and require reconciliation. Never consume the approval again |
| After result commit, before provider start | Reuse the durable result in the pending Run's handoff. Persist the transition to `running` before opening the provider loop. On restart after that transition, treat it as an interrupted Run and use a fresh Run with the already settled result |
| After provider start | End the interrupted Run. Reconcile outstanding effects and the lease before a fresh Run. Never reopen the provider session or replay the approved effect |

### Cancellation

- Cancellation writes a durable `cancel_requested` reason and timestamp on the Run and its non-terminal operations before notifying the runner.
- An online runner stops the transient systemd unit/cgroup (`SIGTERM`, 5 s grace, then `SIGKILL`) and reports `cancelled` (or `succeeded`/`failed` if the command finished before the signal landed).
- If the runner is offline, the Run remains `cancelling`, the Bot's concurrency slot is freed immediately so it can take other Tasks, and the Task's worktree stays locked until the runner confirms stop (or the owner overrides). The runner aborts pending cancelled work on reconnect or lease expiry.
- A policy rule change can cancel a single forbidden `op_id` while keeping the Run alive, returning `cancelled (policy_changed)` as that tool's result.
- Runners record and report `cancelled (lease_expired | superseded_epoch)` on reconnect after losing a lease or seeing a higher `epoch`.

### Worktree ownership

- Each Task's worktree has an exclusive `(run_id, epoch)` lease. A new Run cannot acquire it until the prior Run is terminal and its runner confirms no command is still running (or the owner overrides an offline runner).
- Uncommitted edits left by an interrupted Run stay intact in the worktree for the next Run to inspect, accompanied by a dirty-diff summary.

### Recovery precedence

Runner connectivity and capability are inputs to scheduling. Worktree leases are independent of Task, Run and operation status. Preserve concurrent blockers in their owning records and derive the displayed Task wait reason in this order:

1. **Unknown outcome.** When restart, loss of provider control, reconnect-grace expiry or a cancellation with no conclusive stop triggers reconciliation, unresolved dispatched effects take precedence as `unknown_outcome`. The worktree remains held. A Run with a durable cancellation request stays `cancelling` until stop is established, even if the Task shows `unknown_outcome`. A Run whose provider was lost without a cancellation request is `interrupted`. A terminal Run alone does not release the lease.
2. **Stopping or fenced worktree.** While stop or lease release is pending, do not acquire a new worktree lease or resume. With the Runner offline and no unknown effect, display `offline_runner`. With the Runner online, a Task can remain active while showing the Run cancellation or lease reconciliation as the blocker. If further progress needs an explicit owner disposition and no higher-priority reason applies, wait under `owner_decision`. A cancellation request alone does not mark the Task terminal. The Bot's slot may be freed under the existing cancellation rule without freeing the worktree.
3. **Owner decision.** Denied or expired approvals, exhausted recovery budget and explicit owner holds persist as `owner_decision` after the safety gates clear. Only the applicable owner action clears the hold.
4. **Execution and account availability.** Hold for `offline_runner` when the assigned Runner is unavailable, then `sign_in` when sign-in is required, then `quota` for an exhausted usable account. Maintain each condition independently. Apply wait, wake or fail only after effect safety is known, and never silently move the worktree. Clearing a sign-in hold does not reset quota. An authorized account reassignment follows ADR 0014 and does not clear any operation or lease hold.

A reconnect updates connectivity and supplies evidence. Only daemon reconciliation can settle an operation. Resolve with a matching durable receipt, independently conclusive evidence, or an explicit audited owner disposition. Check the Task's current lease and confirm that no old writer can touch the worktree before handing it off. An owner override records what remains unknown and fences or abandons the old writable workspace before starting conflicting work. Never assume success from a missing receipt or change the ID to replay an unknown effect. Once all relevant blockers clear, revalidate the target and current policy before resuming. Preserve Approval and Phase 3 check/review waits when their own conditions apply.

### Queue fairness

- The runnable queue lives in SQLite, ordered by priority tier (`owner-requested` / `urgent` > `normal` > `background`), round-robin across Bots then repositories within a tier, with aging so low-volume Tasks do not starve.
- Dispatch enforces concurrency limits per Bot, per repository, per runner, and globally.

### Deduplicating external effects

- Before every GitHub write or git push, the daemon records an `intended` operation row with `op_id` and target coordinates.
- On recovery from an `unknown` state: pull request creation looks up an existing PR by `(repo, head_branch)`; comments and reviews embed a hidden `<!-- bluds:op=<op_id> -->` marker and check recent entries before retrying; branch pushes compare the remote branch SHA against the intended commit SHA (with ancestor check) and never force-push.
- Any inconclusive check leaves the operation `unknown` and pauses for the owner.

## Considered Options

- **Keep paused Runs alive across 24-hour approvals or quotas:** rejected, because keeping model loops (especially external CLIs) open across daemon restarts complicates state recovery for no benefit over a Task-level `waiting` state and fresh Run.
- **Resume provider-native CLI sessions on reconnect:** rejected, because disconnected CLIs can replay in-flight commands or carry stale tool state (seen in [issue #9](https://github.com/Pottassiuw/Bluds/issues/9)).
- **SQLite `synchronous = NORMAL`:** rejected for daemon state, because a power cut could drop a committed `approval_used` or `op_intended` row.
- **Avoid markers on GitHub comments:** rejected, because losing the response to a comment write would always force manual owner intervention; the hidden HTML comment marker enables safe automatic deduplication with owner fallback when inconclusive.
