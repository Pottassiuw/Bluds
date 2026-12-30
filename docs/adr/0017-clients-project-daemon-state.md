# Clients present daemon-owned state

[ADR 0023](0023-owner-client-access.md) resolves the Phase 2 owner-client access contract.

Status: accepted. The daemon client contract is planned.

## Context

The CLI, desktop and future clients need to see the same approvals, conversations and work while attached to the owner's daemon. A graphical client must be optional on a headless Pi 4.

## Decision

Clients request authorized snapshots, submit owner commands and refresh from committed daemon state. Persistent domain data, policy checks, execution, audit and recovery live in the daemon. Clients own rendering and local workspace preferences. A graphical client can connect and close without creating or stopping execution. An owner decision acknowledged by a client must come from the daemon. A disconnected client can show labelled stale data and local drafts. It cannot accept an approval or silently replay a domain mutation.

## Considered options

- Shared client-side policy or execution code would create another enforcement path and complicate upgrades.
- Peer-to-peer client sync or an independent event store would add authorities and recovery needs.
- Snapshot-only polling is viable for the CLI and small views. A bounded change feed may improve active desktop views if measurements justify it.

## Consequences and relationships

This extends [ADR 0006](0006-modular-daemon.md), [0007](0007-one-daemon-links-the-owners-machines.md), [0008](0008-another-machine-can-take-over.md) and [0016](0016-daemon-modules-and-stored-data.md). [ADR 0010](0010-cli-audit-trail.md) governs evidence. [ADR 0001](0001-blood-for-the-core.md) still gates the choice of desktop stack. The Phase 1 standalone CLI remains a pilot. Any client API can be added without changing existing Task, Run or Runner semantics. Daemon-only decisions are durable. Snapshot and subscription mechanics can change behind the API.

## Validation and open questions

Prove closed-client operation, clean headless installation, equivalent CLI/desktop approval races and reconnect across missed updates and takeover. Check stale approval targets and ambiguous acknowledgements. The owner-client authentication and revocation design, transport, wire versioning and optional change notification scheme belong to the Phase 2 contract. Runner credentials confer no owner authority. See the [architecture](../architecture.md#client-contract).
