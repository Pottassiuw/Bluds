# Conversation Runs have no Task

Status: accepted for Phase 2. Implementation verification is pending.

## Context

[ADR 0015](0015-first-launch-and-bots.md) gives each Bot one continuous Conversation and each answer its own Run. [ADR 0009](0009-durable-task-and-run-recovery.md) places worktree ownership, waiting and automatic recovery on a Task. A question, interview or plan needs a durable Run record without creating repository work.

## Decision

Use the same Run lifecycle and provider interface for both scopes. A Task Run belongs to one Task. A Conversation Run belongs to one owner turn and has no Task, branch, worktree lease or Task queue position. The `work` module owns Run state and budgets. The `bots` module owns the turn-to-Run association, author, Bot and visible messages. It may link to a Task as context. Approving a proposal creates work through the existing Task entry.

A Conversation Run can answer, propose and read through the approved context. Repository reads use the Runner's read-only interface at a pinned revision. A busy Bot reads the active Task's redacted progress. Both kinds of read remain subject to current policy. Conversation Runs cannot execute commands, mutate project files or request an operation approval. The setup interview can only propose a team.

Record terminal outcome and usage for both scopes. On a restart, interrupt an in-flight Conversation Run and let the owner explicitly retry the turn. The automatic recovery budget, wait reasons and approval replay for Task Runs apply only to Tasks. Conversation history and optional bulk Run logs have separate retention.

## Considered options

- A Task for every answer would create a worktree and confuse planning with authorization.
- A message-only answer would bypass common budgets, interruption handling and provider controls.
- Provider-native chat sessions would make history and recovery depend on a provider.

## Consequences

This extends [ADR 0009](0009-durable-task-and-run-recovery.md), [ADR 0010](0010-cli-audit-trail.md), [ADR 0015](0015-first-launch-and-bots.md) and [ADR 0016](0016-daemon-modules-and-stored-data.md). Task Run semantics are preserved. The new relation can be introduced before any daemon schema ships. Later additions to planning tools require explicit authorization without granting a worktree lease to a Conversation Run.

Verify that restart preserves completed messages exactly once, interrupted turns are visible, conversation log pruning preserves messages, and a busy Bot can answer when provider capacity permits without adding a second writer. See the [Phase 2 contract](../phase-2.md#conversation-and-task-runs).
