# Durable Task and Run recovery

Bluds runs as a single Blood daemon backed by SQLite, with runners on separate machines and model loops that may be run by unmodified CLIs such as Claude Code and Antigravity. When a daemon crashes, loses a connection, or fails over under [ADR 0008](0008-another-machine-can-take-over.md), resuming safely matters more than resuming fast: a dropped command must never run twice without knowing whether the first attempt finished.

## Decisions

### Three durable state machines

- **Task** (owns one worktree, branch, and at most one pull request): `queued` -> `active` <-> `waiting` (`approval`, `quota`, `sign_in`, `offline_runner`, `unknown_outcome`, `owner_decision`, `checks`, `owner_review`) -> `done` | `failed` | `cancelled`.
- **Run** (one Bot attempt): `pending` -> `running` -> `cancelling` -> `succeeded` | `failed` | `interrupted` | `cancelled`. Waiting lives only on Task: every pause ends the current Run, and a fresh Run resumes when unblocked. [ADR 0013](0013-checks-reviews-and-human-merge.md) defines `checks` and `owner_review`, and [ADR 0014](0014-provider-interface-and-accounts.md) defines `sign_in`.
- **Operation** (every `run_command` and every mutating file, git, or GitHub call): `intended` (with approval marked used if required) -> `dispatched` -> `succeeded` | `failed` | `cancelled` | `unknown`. Pure read-only operations skip the journal.
- **Subagents** share their parent Run's lifecycle and cancellation token and get no separate recovery state (only an optional `subagent_id` tag on operations for tracing).

### Operation IDs, fencing, and durability

- Each journaled operation gets a globally unique `op_id` (UUIDv7), the daemon's takeover `epoch` from [ADR 0008](0008-another-machine-can-take-over.md), and a monotonic per-Task sequence number (`task_seq`).
- The daemon's SQLite database runs in `WAL` mode with `synchronous = FULL` so a power cut cannot drop committed `approval_used` or `op_intended` rows, and maintains a monotonic `change_seq` for Phase 3 standby copying.
- Each runner keeps a local durable journal keyed by `op_id` (`epoch`, `task_id`, `state`, `exit_code`, `result_hash`). It `fsync`s an `accepted` entry before spawning a command and never runs the same `op_id` twice. It keeps capped stdout/stderr (64 KB head/tail) until the daemon sends `ack`, and retains compact receipts for 24 hours after `ack`.
- On handshake, a runner reports every unacked operation in its journal, even if the server has never seen that `op_id` (closing the standby replication lag gap in [ADR 0008](0008-another-machine-can-take-over.md)). Unknown-to-server operations block new work on the affected Task and worktree until reconciled or cleared by the owner.

### Reconciliation and fresh-Run handoff

- After a crash, takeover, or dropped provider connection (see [issue #9](https://github.com/Pottassiuw/Bluds/issues/9)), the daemon reconciles every `dispatched` operation against the runner journal and read-only git or GitHub state before starting another Run.
- If the runner is unreachable, has no receipt, or the outcome is ambiguous, the operation becomes `unknown`, the Task moves to `waiting` (`unknown_outcome`), and the daemon asks the owner. It never auto-retries an `unknown` operation.
- When every prior operation is confirmed settled (`succeeded`, `failed`, or never started), the daemon may auto-queue a replacement Run, up to 2 recovery Runs per rolling 15-minute window with exponential backoff, before pausing for the owner. This cap is separate from the 3-attempt limit on model logic failures.
- Every recovery Run starts fresh from a daemon-owned Task handoff summary (goal, prior Run outcomes, reconciled operation results, dirty-file summary, and pull request/check state). Bluds never resumes provider-native CLI sessions across crashes or disconnects.

### Approvals on resume

- Single-use approvals bind to an `op_fingerprint` (hash of tool, normalized arguments, and target repo/branch/commit/worktree state). On resume, the daemon marks `approval_used` durably, executes the exact approved operation once before launching the next Run, and includes the result in the handoff.
- Approvals extended to the Task become Task-scoped policy allowances evaluated on subsequent operations.

### Cancellation

- Cancellation writes a durable `cancel_requested` reason and timestamp on the Run and its non-terminal operations before notifying the runner.
- An online runner stops the transient systemd unit/cgroup (`SIGTERM`, 5 s grace, then `SIGKILL`) and reports `cancelled` (or `succeeded`/`failed` if the command finished before the signal landed).
- If the runner is offline, the Run remains `cancelling`, the Bot's concurrency slot is freed immediately so it can take other Tasks, and the Task's worktree stays locked until the runner confirms stop (or the owner overrides). The runner aborts pending cancelled work on reconnect or lease expiry.
- A policy rule change can cancel a single forbidden `op_id` while keeping the Run alive, returning `cancelled (policy_changed)` as that tool's result.
- Runners record and report `cancelled (lease_expired | superseded_epoch)` on reconnect after losing a lease or seeing a higher `epoch`.

### Worktree ownership

- Each Task's worktree has an exclusive `(run_id, epoch)` lease. A new Run cannot acquire it until the prior Run is terminal and its runner confirms no command is still running (or the owner overrides an offline runner).
- Uncommitted edits left by an interrupted Run stay intact in the worktree for the next Run to inspect, accompanied by a dirty-diff summary.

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
