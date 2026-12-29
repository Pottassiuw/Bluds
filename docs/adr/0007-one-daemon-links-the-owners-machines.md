# One daemon links the owner's machines

An owner may use a PC, a VPS and a Raspberry Pi together. One daemon at a time is the center: the other machines join it as runners, and the CLI connects to it from anywhere. Any of the owner's machines can run the daemon, and another one must be able to take over when the server fails. The daemon holds the owner's identity, so phases 2 and 3 need no Bluds account and no server run by us.

To add a machine, the daemon issues a single-use code that expires after 10 minutes. The machine exchanges the code for its own key, which the owner can revoke from the CLI. Revoking a key closes the connection at once and pauses that machine's Runs until the owner decides what to do with them. It also holds after a takeover once it is [confirmed](0008-another-machine-can-take-over.md).

## Considered options

- **A hosted Bluds account:** rejected for now, because every self-hosted installation would depend on a service we run. An optional account may come with the hosted SaaS.
- **Several daemons active at once:** postponed, because they would have to agree on policy, budgets and who owns each Task.

## Consequences

- No new work starts between a server failure and the takeover. [ADR 0008](0008-another-machine-can-take-over.md) covers how a machine takes over.
- Machines outside the daemon's network need a way to reach it. Caddy handles TLS there, as described in [ADR 0002](0002-curl-and-caddy-handle-tls.md).
- Revoking a key does not erase files already on the lost machine.
- There are two kinds of provider access. Credentials that Bluds manages, such as API keys and the ChatGPT sign-in, stay on the daemon's machine. Claude Code and Antigravity manage their own sign-in, and Bluds never reads it. For Claude Code, that is also [on the daemon's machine](0003-two-ways-to-run-a-model.md). [The provider decision](https://github.com/Pottassiuw/Bluds/issues/10) must settle it for Antigravity.
- Neither kind moves in a takeover. The new server uses only providers signed in on the machine that needs them, and the others stay paused.
