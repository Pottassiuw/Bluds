# Runner assignment and command execution

The per-end command output allowance in this record is superseded by [ADR 0022](0022-cap-command-output-at-64-kib.md).

Each Task owns one worktree, one `bluds/*` branch, and at most one pull request under [ADR 0009](0009-durable-task-and-run-recovery.md). Hands-on work always runs on a Runner under [ADR 0004](0004-hands-on-work-happens-on-runners.md), using Bubblewrap and `systemd-run --user` isolation validated on x86-64 Linux ([issue #7](https://github.com/Pottassiuw/Bluds/issues/7)) and SSE + HTTP POST behind Caddy validated in [issue #8](https://github.com/Pottassiuw/Bluds/issues/8). Owner credentials stay on the daemon ([ADR 0007](0007-one-daemon-links-the-owners-machines.md)).

## Decisions

### Runner reservation, offline policy, and moves

- **Binding:** If a Task pins a Runner, use it. Otherwise, at first dispatch, pick the least-loaded eligible online Runner matching the repository, labels, and capabilities. Bind that `(runner_id, worktree_id)` for all Runs of the Task. A Runner may still refuse dispatch if local state (repo allowlist, disk floor, or sandbox health) changed since its last heartbeat.
- **No silent failover:** A Task never moves to another Runner automatically.
- **Offline policy:** Configured per Runner or Task as `wait` (default: Task waits in `waiting (offline_runner)`), `wake` (runs an owner-configured daemon TOML hook at most once per outage, `5 min` default timeout, then falls back to `wait`; never sourced from repo TOML or Bot input), or `fail`.
- **Reconnect grace:** An SSE EOF stops the Runner from starting new work at once. The daemon allows a `30 s` reconnect grace, then applies [recovery precedence](0009-durable-task-and-run-recovery.md#recovery-precedence). With no unresolved effect or stop request, the Run becomes `interrupted` and the Task waits for its Runner unless policy fails the Task. An unresolved effect takes precedence as `unknown_outcome` and a pending stop preserves `cancelling`. Key revocation ([ADR 0007](0007-one-daemon-links-the-owners-machines.md)) and provider disconnects ([ADR 0003](0003-two-ways-to-run-a-model.md)) still stop or pause immediately with no grace.
- **Owner-initiated move:** If the old Runner is online, push the Task's branch (or export the dirty diff if requested) before releasing. If the old Runner is offline or revoked, warn that uncommitted edits stay trapped there, start the new Runner from the last pushed branch commit (or base commit), and mark the old worktree `stale` for cleanup on reconnect.

### Git checkout and daemon-mediated smart-HTTP relay

- **Workspace layout:** Each Runner keeps one bare mirror per `(runner, repo)` and creates one `git worktree add` per Task on its assigned `bluds/*` branch (`bluds/issue-<number>` for GitHub issue Tasks per [ADR 0011](0011-github-polling-and-task-admission.md), `bluds/<task_id>` otherwise; stable across Runs and reused on resume/move).
- **Zero GitHub credentials on Runners:** Runners hold no GitHub token or SSH key. `git fetch` and `git push` talk to an authenticated daemon relay endpoint using a `0600` temporary credential helper (never in argv, never mounted into the sandbox). The daemon checks `op_id`, repo allowlist, and ref rules, injects the owner's fine-grained PAT ([ADR 0011](0011-github-polling-and-task-admission.md)) over `curl` ([ADR 0002](0002-curl-and-caddy-handle-tls.md)), and streams packs without touching repository files on the daemon.
- **Push enforcement:** On `git-receive-pack`, the daemon allows only a single update to `refs/heads/<task_branch>` (under `bluds/`, never `main`), requires `old-oid == expected_remote_sha` and `new-oid == intended_commit_sha`, rejects ref deletion, and walks commit parents in the streamed pack (capped at 200 new commits; larger pushes pause for owner approval) to prove `old-oid` is an ancestor of `new-oid`. This permits fast-forwards and merges of `main` while rejecting history rewrites and force-pushes without storing a bare repo on the daemon.
- **Submodules and LFS:** Automatic submodule fetch/checkout and LFS smudge (`GIT_LFS_SKIP_SMUDGE=1`) stay disabled by default unless repo rules allow them.
- **Commit staging:** Only the Runner runs `git`, with `core.fsmonitor=false`, `core.hooksPath=/dev/null`, `core.quotePath=false`, and external diff/textconv/filters disabled. `git_commit` uses the owner's configured author identity and refuses to stage `.git`, symlinks escaping the worktree root, or single files over `10 MB` unless explicitly approved.

### Isolation, file tools, and scoped execution

- **Fail closed:** If `bwrap` or `systemd-run --user` is missing or fails its self-check, the Runner marks itself ineligible and never falls back to unsandboxed execution.
- **Uniform co-located Runner:** A Runner on the daemon's own machine uses the same pairing, SSE+POST protocol, and sandbox — no shortcut path.
- **Worktree confinement:** Inside Bubblewrap, the worktree's `.git` is mounted read-only. File read/write/patch tools run on the Runner outside Bubblewrap with confined path resolution (`O_NOFOLLOW` and realpath prefix checks rejecting escaping symlinks, special files, and `.git`).
- **Structured command request:** Commands execute from an authorized structured payload (`op_id`, `epoch`, `argv` or explicit `["/bin/sh", "-c", script]`, relative `cwd`, clean `env` allowlist, limits, `net_allowlist`), hashed into `op_fingerprint`.
- **Clean final check gate:** Iterative checks run in the Task's worktree. Final pre-PR / pre-push checks run in a fresh detached worktree at the exact committed SHA (same sandbox, `.git` read-only, discarded right after) so untracked or gitignored files cannot mask a failure.
- **Resource limits (owner ceiling; repo rules on `main` can only tighten):** Defaults are `wall_timeout = 10 min`, `cpu_quota = 200%`, `memory_max = 4 GB` (`1 GB` on Pi 4-class Runners), `pids_max = 256`, `worktree_disk_max = 5 GB`, and `free_disk_floor = 2 GB`. A periodic watcher kills the systemd unit if worktree disk use exceeds `worktree_disk_max`.
- **Network egress proxy:** Default-deny network. Allowed egress goes through a per-op Unix socket proxy matching exact hostnames by default (wildcards like `*.suffix` only if explicitly configured). The proxy resolves DNS itself, blocks loopback, RFC1918/private, link-local, and cloud-metadata (`169.254.169.254`) IPs against DNS rebinding/SSRF, and logs every allow/deny.

### Transport, results, and cleanup

- **SSE + POST sizing:** SSE (`/v1/runner/events`, behind Caddy `flush_interval -1`, no gzip, `--http2`) carries only small control/dispatch frames (`max_frame_bytes = 64 KB`, `SseConfig.max_queue_bytes = 256 KB`) with an app-level unacked `seq` window of `16` events and `Last-Event-ID` replay. SSE sequencing is for transport only. Use the [durable delivery sequence and barrier](0009-durable-task-and-run-recovery.md#runner-acceptance-barrier) for executable work and retain the barrier when collecting receipts. Large payloads (diffs, patches, files) move over separate HTTP POST/GET calls referenced by `op_id`.
- **Heartbeats and capabilities:** Runners send heartbeats every `10 s` with OS/arch, sandbox self-check status, configured repos/labels, free disk, and active slots.
- **Command results:** Runners scrub their own key, secret env vars, and common secret patterns before transmitting ([ADR 0010](0010-cli-audit-trail.md)). Results return exit code, timing, `result_hash`, and capped stdout/stderr (64 KiB combined under [ADR 0022](0022-cap-command-output-at-64-kib.md)). An optional full log ring stays on the Runner up to `10 MB` per op (oldest dropped on disk pressure).
- **Retention and cleanup:** Keep a Task's worktree and branch across all Runs and `waiting` states (including PR review cycles). After `done`, keep for `24 h`; after `failed`/`cancelled`, keep for `7 days` (both configurable, or deleted earlier by the owner). Retain compact acked receipts for `24 h` (ADR 0009). Delete scratch/sandbox temp dirs after every `op_id`. Sweep orphan worktrees on startup/handshake and flag — never silently delete — unknown worktrees with unpushed commits or unknown `op_id`s. Below `free_disk_floor`, refuse new Tasks while allowing existing Tasks to run checks and cleanup.

## Considered Options

- **Per-Runner GitHub credentials or bundle push with local read token:** rejected, because spreading GitHub tokens across Runners conflicts with [ADR 0007](0007-one-daemon-links-the-owners-machines.md), requires per-repo token management without a GitHub App in phase 3, and pushes branch/force-push enforcement out to the Runner.
- **Daemon-side bare mirrors for ancestry checks:** rejected, because storing full repos on a Pi 4 wastes disk; checking parent links in the streamed `receive-pack` payload keeps the daemon repo-free while blocking non-fast-forward rewrites.
- **Automatic failover to another Runner when offline:** rejected, because uncommitted work lives on the pinned Runner's worktree and silent failover risks duplicated work or lost edits.
- **Running final checks in the Task's dirty worktree:** rejected, because untracked or gitignored artifacts can make broken commits appear green.
