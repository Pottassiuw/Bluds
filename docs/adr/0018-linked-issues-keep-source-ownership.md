# Linked Issues keep source ownership

Status: accepted for the initial product.

## Context

The owner needs to triage Issues and see their corresponding work without making a GitHub account a prerequisite for Bluds. Combining Issue metadata and Task state obscures both ownership and recovery.

## Decision

For Phase 3 and the first desktop, GitHub owns GitHub Issue content and lifecycle. Bluds stores source references, Task admission snapshots and its own Task/Run state. Show linked Issues with source and freshness and open writes in GitHub. Start manual work in chat with an optional Issue reference. Automatic admission remains opt-in and follows [ADR 0011](0011-github-polling-and-task-admission.md). Implement this as part of the existing GitHub integration. Keep the Task admission entry source-independent.

## Considered options

- Native Issues would provide offline backlog editing at the cost of a new tracker, with no need for one to prove the first PR path.
- Hybrid synchronization would require field ownership, conflict and deletion rules, duplicate prevention and additional writes. The initial read and link experience needs none of these.
- A pure external link avoids caching but loses Task context when GitHub is unavailable. An admission snapshot preserves the goal and its provenance.

## Consequences and relationships

[ADR 0009](0009-durable-task-and-run-recovery.md), [0011](0011-github-polling-and-task-admission.md), [0013](0013-checks-reviews-and-human-merge.md), [0015](0015-first-launch-and-bots.md) and [0016](0016-daemon-modules-and-stored-data.md) stay in force. Existing branch, PR and deduplication rules are compatible. A future native or another linked Issue source can be added without changing Task identity. Bidirectional sync would need a new decision.

## Validation and open questions

Verify missed polls, stale data when offline, repo rename, relabel and takeovers against ADR 0011. A manual chat request referencing an Issue must surface an existing associated Task. Verify manual linking cannot be mistaken for a new automatic admission. Measure whether cross-repository Issue triage warrants further local caching. See [the product comparison](../product/desktop.md#issue-tracking).
