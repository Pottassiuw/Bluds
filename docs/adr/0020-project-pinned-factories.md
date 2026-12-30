# Project-pinned Factories

Status: proposed for Phase 4.

## Context

A Factory bundles repeatable engineering policy and practice. An upstream update must not silently change repository behavior or permit work that the owner would deny.

## Decision

Resolve a Factory to immutable, inspectable content. Start with TOML and definitions in the project repository. Adoption and upgrade take effect through reviewed default-branch changes in each enrolled repository. Record the exact resolved revision used for new work and evidence. Retain it for existing work while applying current policy ceilings and revocations. Defer external distribution and automatic upgrade.

## Considered options

- A mutable daemon preset makes adoption quick but obscures repository review and provenance across Runners and standbys.
- A centrally hosted registry or remote package resolution adds trust, availability, and update complexity.
- Versioned vendored definitions permit offline inspection and simple validation while leaving duplication visible.

## Consequences and relationships

Build on [ADR 0013](0013-checks-reviews-and-human-merge.md), [0015](0015-first-launch-and-bots.md), [0016](0016-daemon-modules-and-stored-data.md) and proposed [0019](0019-versioned-repository-workflows.md). The daemon's policy module remains the sole authority. Repositories without a Factory continue to use the existing Check and review path. A repository can revert adoption for future work with a reviewed commit. Historical evidence keeps its original reference. A reusable cross-repository distribution mechanism can be added later, with a separate trust decision.

## Validation and open questions

Test effective-rule diffs, current policy revocation on pinned work, missing Roles and incompatible schema rejection. Settle precedence among proposed package defaults, repository restrictions and Phase 3 evidence requirements. Prove rollback without modifying historical Task evidence. Package format, compatibility declaration and any future export/import design are open. See the [Factory lifecycle](../automation.md#factory-lifecycle).
