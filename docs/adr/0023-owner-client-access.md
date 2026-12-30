# Owner-client access is separate from Runner pairing

Status: accepted for Phase 2. Transport and credential handling require implementation verification before release.

## Context

[ADR 0007](0007-one-daemon-links-the-owners-machines.md) links one owner's machines with revocable keys. [ADR 0015](0015-first-launch-and-bots.md) allows joining from the CLI. A Runner credential authorizes execution traffic. A remote CLI needs its own authority to inspect audit evidence, change policy and decide Approvals.

## Decision

Bootstrap from the configured owner's Linux UID over a local Unix socket whose peer credential the daemon verifies. Run the service under a separate OS identity. The local owner can enable the remote owner API behind the existing Caddy TLS boundary and issue single-use, ten-minute owner-client enrollment codes. Exchange each for a revocable credential scoped to that installation and client. Runner enrollment codes, credentials and routes are separate. Both client types still belong to one installation and one owner.

Carry owner commands over versioned request/response with a durable request receipt and explicit target preconditions. The daemon checks credentials on each request and again in the same write transaction as the mutation, so revocation and competing decisions have a defined order. The first CLI uses bounded snapshot reads. The API can add notifications later without another source of truth.

## Considered options

- Reusing a Runner key would also grant policy and approval access to a hands-on execution machine.
- A shared password or token would prevent revoking just one client and obscure audit attribution.
- A local-only CLI via SSH would cover service recovery but would leave native remote CLI joining and local browser sign-in dependent on SSH setup.
- An identity service or custom certificate provisioning adds infrastructure to a single-owner install.

## Consequences

This extends [ADR 0017](0017-clients-project-daemon-state.md) and preserves the Caddy and curl boundary in [ADR 0002](0002-curl-and-caddy-handle-tls.md). The owner can recover locally if all remote credentials expire or are revoked. Remote owner credentials stay machine-local in Phase 2. Phase 3 takeover requires explicit re-enrollment for remote owner clients until safe cross-machine credential semantics are designed. Runner takeover and revocation still follow [ADR 0008](0008-another-machine-can-take-over.md).

Verify owner UID enforcement and daemon isolation, TLS identity checks, credential separation, replay after response loss, disabled remote access, expiry and revocation before exposing the remote owner API. If a local runtime dependency cannot verify peer identity, keep that binding unavailable until there is a secure implementation. See the [owner client contract](../phase-2.md#owner-client-contract). Linux exposes peer credentials through Unix sockets. [Linux unix(7)](https://man7.org/linux/man-pages/man7/unix.7.html)
