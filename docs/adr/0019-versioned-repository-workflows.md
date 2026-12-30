# Versioned repository Workflows

Status: proposed for Phase 4 runtime and Phase 5 editing.

## Context

Owners need to inspect and edit an executable graph while the daemon continues to run it without a client. Repository TOML already defines engineering rules from the default branch.

## Decision

Take executable definitions from repository TOML on the default branch. Validate and activate a complete revision before accepting triggers for it. Pin each Workflow Execution to the activated semantic revision and journal its progress in the daemon's workflows module. Store shared layout separately in an optional repository sidecar keyed by stable block IDs. Keep private viewport preferences on clients. Layout does not participate in validation of executable behavior or revision identity.

## Considered options

- A daemon-owned mutable graph would make editing easier and remove Git review of the definition.
- Embedding positions in executable TOML would make a cosmetic change look like a runtime change.
- An external workflow engine would duplicate recovery and governance and add a headless dependency.

## Consequences and relationships

Extends the Phase 4 module planned in [ADR 0016](0016-daemon-modules-and-stored-data.md). Uses Task admission under [0015](0015-first-launch-and-bots.md), effect reconciliation under [0009](0009-durable-task-and-run-recovery.md), and client boundaries under [0017](0017-clients-project-daemon-state.md). Existing repositories can omit all Workflow configuration. Older deployments must not claim to activate schemas they do not support. Layout can be replaced or ignored without affecting executions. A semantic format change requires migration and compatibility checks for active and historical executions.

## Validation and open questions

Prove deterministic validation, edit/activation conflict detection, deduplication on restart and takeover, and safe pause when a new policy forbids a pending effect. Validate that a missing sidecar is harmless. Resolve schema, retention of executable revisions and receipts, activation behavior for invalid updates, and supported first trigger types before acceptance. The [Workflow model](../automation.md#workflow-model) describes proposed behavior.
