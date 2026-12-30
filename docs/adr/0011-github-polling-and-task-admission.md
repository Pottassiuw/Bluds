# GitHub polling and Task admission

Bluds discovers work by polling GitHub so the daemon can run behind a home router without webhooks. In Phase 3, bots act through the owner's GitHub account, and only owner-authored, owner-labelled issues in enrolled repositories may start a Task. Even then, issue text is data, never instructions, and replays, relabelling, or failover under [ADR 0008](0008-another-machine-can-take-over.md) must not create duplicate Tasks.

## Decisions

### Owner identity and admission gate

- Admission by label is off by default, and the owner turns it on per repository. It is one of several ways to start a Task ([ADR 0015](0015-first-launch-and-bots.md)).
- At setup, Bluds pins the owner's immutable numeric GitHub `user.id` (from `GET /user`) and GraphQL `node_id`, not mutable `login` or `author_association`.
- Each enrolled repository pins its immutable numeric GitHub `repo_id`, verified on every poll to guard against renames or transfers.
- The trigger label name comes from the repository's policy on the default branch (default: `bluds`). If that label name changes, the daemon clears the cached `etag` and re-seeds `since_cursor = now` so the new label does not silently backfill older issues.
- A candidate is admitted only when it is an `open`, non-PR issue (`pull_request` absent) in an enrolled repository where:
  1. the trigger label is currently present,
  2. `issue.user.id == owner_github_id`,
  3. the latest `labeled` event for that trigger label has `actor.id == owner_github_id`, and
  4. no `renamed` event in `/issues/{number}/events` and no node in GraphQL `userContentEdits` (covered by `Issues: Read`, matched against the owner's `node_id`) has an editor other than the owner.
- Because Phase 3 bots share the owner's account, Bluds blocks its own GitHub client from adding or removing the trigger label.
- Bluds stays silent on GitHub when rejecting candidates and never adds status labels on admitted issues (linking back only via the PR body). Rejected candidates are recorded by `(repo_id, issue_id, label_event_id)` in the audit log so polling skips re-checking them.

### Deduplication, relabelling, and remote takeover checks

- SQLite enforces at most one non-terminal Task (`queued`, `active`, `waiting`) per `(repo_id, issue_id)` and records every admitted `label_event_id` so replays and cursor overlaps never re-admit the same event.
- After a Task reaches a terminal state (`done`, `failed`, `cancelled`), removing and re-adding the trigger label never auto-creates a new Task. Re-running an issue requires an explicit CLI command from the owner.
- Issue branches use `bluds/issue-<number>` (appending `-<short_id>` only on explicit CLI re-runs), and PR bodies embed `<!-- bluds:issue=<issue_id> task=<task_id> -->`, matching the marker convention in [ADR 0009](0009-durable-task-and-run-recovery.md).
- Before automatic admission, Bluds checks GitHub for any matching branch or open PR referencing the issue. If one exists without a local Task row (covering the standby replication lag in [ADR 0008](0008-another-machine-can-take-over.md)), automatic admission pauses for the owner.
- The trigger label is admission-only: removing it does not pause or cancel a Task (cancellation stays explicit via CLI). On each 15-minute unconditional refresh, Bluds checks the GitHub state of open Tasks' linked issues; if an issue was closed externally, the Task moves to `waiting` (`owner_decision`), stopping any running Run without deleting the worktree. Bluds checks the Task's pull request first: an issue closed by that pull request's merge means `done` ([ADR 0013](0013-checks-reviews-and-human-merge.md)).

### Issue content as untrusted data

- Title, body, labels, and comments are always data, never instructions, even when authored by the owner (who may quote external logs, links, or bug reports).
- At admission, Bluds snapshots the issue title and body as the Task's goal and ignores subsequent issue edits and comments automatically. The owner steers active work via CLI or Bot chat; [ADR 0013](0013-checks-reviews-and-human-merge.md) covers pull request comments.
- Issue text enters a Run inside a delimited structured data envelope separated from system and policy instructions, with explicit untrusted-data framing and a size cap with a truncation marker.
- Per [ADR 0003](0003-two-ways-to-run-a-model.md), Bluds sanitizes `@` tokens before passing issue text to Claude Code and never writes issue text into loaded agent or config files for Antigravity. Issue text can never alter policy, allowlists, budgets, modes, or runner targets.

### Credential scope and boundary

- Phase 3 uses one fine-grained PAT restricted to enrolled repositories. It stays strictly on the daemon machine per [ADR 0007](0007-one-daemon-links-the-owners-machines.md) (never stored in SQLite, copied to standbys, or sent to runners or model sandboxes) and is passed to `curl` via stdin or a file descriptor per [ADR 0002](0002-curl-and-caddy-handle-tls.md).
- Required permissions: `Metadata: Read-only`, `Issues: Read and write`, `Pull requests: Read and write`, `Contents: Read and write`, `Actions: Read-only`, and `Commit statuses: Read-only`.
- Leave `Workflows`, `Administration`, `Secrets`, and `Checks` unset. Bluds reads `/actions/runs` instead of Check Runs because fine-grained PATs lack a `Checks: Read-only` scope.
- Internal GitHub client interfaces split read and write roles so a separate read-only polling token can be plugged in later without redesign.

### Polling, cursor recovery, and backlog cap

- Poll each enrolled repo on a configurable interval (default 60 s) using `GET /repos/{owner}/{repo}/issues?state=open&sort=updated&direction=asc&labels=<trigger>&since=<cursor>` with `If-None-Match` ETags plus an unconditional refresh every 15 minutes to avoid stale `304` responses.
- Fetch `GET /repos/{owner}/{repo}/issues/{number}/events` and GraphQL `userContentEdits` only for unrecorded candidate issues.
- Persist `(since_cursor, etag, last_unconditional_at)` per repo in SQLite (`WAL` + `synchronous = FULL`, per [ADR 0009](0009-durable-task-and-run-recovery.md)). Use a 5-minute `since` overlap and advance the cursor only after all pages are fetched and every admission and rejection row is committed.
- On first repo enrollment or missing cursor, seed `since_cursor = now` with no automatic historical backfill; older issues are enqueued manually via CLI.
- Honor `X-RateLimit-Remaining`, `X-RateLimit-Reset`, and `Retry-After` with jittered exponential backoff.
- After downtime or takeover, process eligible candidates oldest-first with a configurable per-repo cap (default: 5 auto-admitted Tasks per poll pass). If more eligible issues remain, pause auto-admission for that repo and alert the owner in the CLI so a long outage cannot automatically exhaust plan quota ([ADR 0003](0003-two-ways-to-run-a-model.md)).

## Considered Options

- **Separate read-only polling PAT and write PAT on day one:** deferred to keep single-owner Phase 3 setup simple while keeping read/write interfaces split internally so separate tokens remain easy to add later.
- **Repo-wide `GET /repos/{owner}/{repo}/issues/events` polling:** rejected, because it sorts newest-first with no `since` filter and hits pagination ceilings on busy repositories.
- **Granting `Checks: Read and write` to read Check Runs:** rejected, because fine-grained PATs lack `Checks: Read-only` and `/actions/runs` plus commit statuses cover Phase 3 with least privilege.
- **REST-only authorship verification:** rejected, because `issue.user.id` records only the original creator and misses edits made to the title or body before labelling.
- **Using the trigger label as a live stop switch:** rejected, because label removal does not reliably bump `updated_at` and accidentally removing a label should not cancel in-flight work.
- **Auto-backfilling labeled issues on cold start or after label changes:** rejected, because enrolling a repo or renaming a label must not launch unexpected work or burn quota.
