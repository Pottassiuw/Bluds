# Keep a redacted, append-only CLI audit trail

[ADR 0021](0021-conversation-runs-have-no-task.md) extends evidence to Conversation Runs. [ADR 0022](0022-cap-command-output-at-64-kib.md) fixes command output units and scope.

Bluds enforces owner policy on the daemon and executes work across remote runners and unmodified model CLIs. To let the owner trace every action, approval, budget charge, and test verdict across restarts and failovers without bloating SQLite or leaking secrets, the audit trail splits compact metadata from bulk redacted payloads behind a fail-closed redaction gate.

## Decisions

### Storage split and standby copying

- Compact audit records (operations, policy decisions, approvals, budget ledger entries, test/check verdicts, governance events, and short redacted summaries up to 4 KB) live in the daemon's SQLite database (`WAL` + `synchronous = FULL`, indexed by `change_seq`), so Phase 3 copies them encrypted to standbys under [ADR 0008](0008-another-machine-can-take-over.md).
- Bulk payloads (redacted command and test stdout/stderr, diffs, and Run transcripts) live on the daemon's machine as immutable owner-only files (`0600`, directories `0700`), referenced from SQLite by machine, SHA-256 hash, and byte size. The path stays in a database that is not copied ([ADR 0016](0016-daemon-modules-and-stored-data.md)).
- Bulk payload files are not copied to standbys in Phase 3. After a takeover, references to blobs stored on the old server show `blob_unavailable (stored on <machine_id>)` with no automatic cross-machine fetch; short redacted summaries in SQLite keep the timeline legible.

### Tamper resistance and manual scrub

- No Bot tool, runner API, or normal CLI path may alter or delete audit rows. SQLite `BEFORE UPDATE` and `BEFORE DELETE` triggers reject mutation of audit tables.
- Phases 2 and 3 do not add a cryptographic hash chain over audit rows; the owner already controls the machine and database file.
- Because automatic redaction cannot catch every unknown secret, an explicit owner-only local command (`bluds audit scrub`, inaccessible to Bots and runners) may replace a leaked literal inside affected blobs and rows with `[redacted:manual]`. It records an `audit.scrubbed` event without storing the scrubbed value.

### Event coverage

Five categories survive restart:

1. **Operations:** every journaled `op_id` from [ADR 0009](0009-durable-task-and-run-recovery.md) (`epoch`, `task_id`, `run_id`, `task_seq`, optional `subagent_id`, `actor`, tool, target coordinates, `op_fingerprint`, winning policy level from daemon/repo-main/bot/run, decision and reason, state transitions, runner id, exit code, duration, `result_hash`, blob pointer, `cancel_requested` reason, and optional `approval_id` for `task`-scoped allowances). Routine *allowed* read-only operations are skipped to spare Pi 4 SQLite; *denied* read attempts are always recorded.
2. **Budgets:** durable ledger per Run (with optional `subagent_id` rolled into the Run total): Provider Account, provider/model, input/output/reasoning/cached tokens, wall time, attempt counts (the 3-attempt logic limit, the 2-per-15-minute recovery cap, and the Fix Rounds of [ADR 0013](0013-checks-reviews-and-human-merge.md)), USD cost only for API keys (absent for plan sign-ins), and quota/limit pauses.
3. **Approvals:** request id, `op_id`, `op_fingerprint`, redacted action summary, scope (`once` | `task`), triggering rule, expiry (`+24 h`), lifecycle (`requested` -> `approved` | `denied` | `expired` | `revoked` | `used`), decider identity, timestamps, and optional note.
4. **Test and check evidence:** check name/command, runner id, commit SHA (plus dirty-state hash if uncommitted), exit code, verdict, duration, output hash and redacted blob pointer, plus polled snapshots of GitHub Actions workflow runs (name, attempt, conclusion, URL, head SHA, polled time) and commit statuses (context, state, URL, SHA, polled time). Also reviewer Bot reviews and their Findings, with the commit each one covers.
5. **Governance and recovery:** policy/rule changes and revocations (commit SHA or rule digest), machine join/revoke, takeover `epoch` bumps, and owner overrides (clearing `unknown_outcome` or offline runner locks).

For an operation authorized before a provider loop, record the executing pending Run, original requesting Run, owner decision, operation identity, current policy decision and actual execution budget. Record cancellations before send, observed outcomes after send, and why any unresolved work remains blocked. Record the Runner delivery sequence with its epoch as dispatch metadata. [ADR 0009](0009-durable-task-and-run-recovery.md#approvals-on-resume)

Every row carries `actor` (`bot:<id>`, `owner`, `daemon`, `runner:<id>`). GitHub write records also store the returned GitHub object ID alongside the `bluds:op=<op_id>` marker so Bot actions stay distinguishable from manual owner actions on the shared GitHub account.

### Secret redaction before storage

- **Two layers:** runners scrub their own machine key, environment variables matching common secret names (`*_TOKEN`, `*_KEY`, `*_SECRET`, `*_PASSWORD`, `*_CREDENTIAL`, `GITHUB_TOKEN`), and common secret patterns before transmitting output. The daemon runs full redaction again as a fail-closed gate before any write to SQLite, blob files, handoff summaries, or CLI display.
- **Two matchers:** exact match on registered secrets at least 8 bytes long (daemon credentials, GitHub tokens, API keys, machine keys, join codes, and runner environment secrets), plus pattern match for common formats (`Authorization`/Bearer/Basic headers, PEM private keys, `ghp_`/`github_pat_`/`gho_`, `sk-`/`sk-ant-`/`AIza`, URL `user:pass@`, and high-confidence `*_KEY`/`*_TOKEN`/`*_SECRET`/`*_PASSWORD=` assignments).
- **Placeholders and hashes:** replace matches irreversibly with `[redacted]` or `[redacted:<kind>]` without storing the raw value, length, prefix, or suffix. Compute `result_hash` and stored approval summaries from redacted content only.
- **Fingerprints and replay:** compute `op_fingerprint` as `SHA-256(random_salt || canonical_args)` with the salt stored in SQLite so offline guessing is blunted while standbys can still verify it. Never persist raw secret literals in SQLite: if a pending single-use approval's arguments had a secret redacted, refuse automatic post-restart replay and pause the Task to re-ask the owner.
- **Residual risk:** arbitrary unknown secrets in command output cannot be caught perfectly, so all audit files stay `0600` (directories `0700`) and Bluds never posts raw command output to GitHub.

### Caps, retention, and write failures

- Stored command and test/check stdout/stderr uses a uniform **64 KB head/tail** cap (matching [ADR 0009](0009-durable-task-and-run-recovery.md)).
- Run transcripts store **per-turn deltas** only, avoiding duplicated history resends under OpenAI `store: false`.
- Compact audit metadata in SQLite is kept indefinitely and never auto-expired.
- Bulk redacted blobs and Run transcripts for terminal Tasks are retained for **90 days** or up to a configurable cap (default **1 GB on Pi 4**, **10 GB on PC**), pruning oldest terminal Tasks first and writing an `audit.pruned` event (count, bytes freed, cutoff, reason). Blobs for non-terminal Tasks (`queued`, `active`, `waiting`) are never pruned.
- Writes fail closed: never execute an operation if its `intended` or policy audit row fails to commit. If saving a redacted output blob fails, record `blob_write_failed` on the operation. If metadata or blobs hit the configured disk-space floor, pause starting new Runs and alert the owner instead of silently erasing audit metadata.

### Inspecting a Task across Runs

- The CLI provides one chronological Task timeline across all Runs ordered by `(task_seq, timestamp)` in both the interactive `bluds` screen and direct script/SSH commands (with `--json` output).
- It shows Run boundaries and handoff summaries, operations with winning policy level and outcome, approvals, running budget totals, test/check and GitHub Actions verdicts tied to commit SHA, cancellations / `unknown_outcome` flags, and PR links.
- It filters by Run, category (ops, denials, approvals, budget, tests, governance), and `subagent_id`, and drills into redacted payload blobs by `op_id` or `run_id` with truncation, pruning, redaction, and `blob_unavailable` states visibly marked.
- Exact subcommand syntax, TUI layout, and export bundles are deferred to the phase 2 and 3 specs.

## Considered Options

- **Store bulk logs inside SQLite and copy them to standbys:** rejected, because large command outputs and transcripts add SQLite write contention and disk/replication overhead on a Raspberry Pi 4.
- **Add a cryptographic hash chain over audit rows:** rejected for phases 2 and 3, because it complicates failover and manual secret scrubbing while the owner already controls the host database file.
- **Audit routine allowed read-only operations:** rejected, because high-volume reads add unnecessary Pi 4 SQLite writes with little governance value compared to logging denied reads and all mutating or command operations.
- **Persist raw secret arguments for post-restart approval replay:** rejected, because storing plaintext secrets in SQLite conflicts with zero-secret replication and redaction goals; re-asking the owner is safer.
- **Auto-delete oldest audit metadata under disk pressure:** rejected, because silently dropping governance history violates the append-only guarantee; pausing new Runs preserves evidence.
