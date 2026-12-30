# Another machine can take over as the server

If the server fails, another of the owner's machines becomes the server. The owner marks which machines are standbys and in what order. The daemon keeps an encrypted copy of its database on them, updated continuously. The database never holds provider credentials, so the copy has none.

Two machines cannot tell a dead server from a broken connection, and two active daemons could duplicate commands and pull requests. So the takeover is automatic only when a majority of voting machines agrees, which needs at least three. Only machines that are always on may vote: with a PC that is often off as the third voter, restarting one of the other two would stop the server. With fewer than three voters, Bluds alerts the owner, who confirms the takeover with one command.

## Considered options

- **Automatic takeover with two machines:** rejected, because a network failure would leave two active daemons.
- **Copying provider credentials to standbys:** rejected, because it would spread them across machines. The owner signs in once on each standby.

## Consequences

- A failure can lose the last few seconds of state. The new server checks GitHub and the runners before repeating any operation, and asks the owner when it cannot tell whether one finished.
- An approval is recorded as used before its operation starts. An approval missing from the copy is asked for again, and is never assumed.
- The CLI sends a revocation to the server and to every standby it can reach. It is shown as pending until a majority of the voting machines has saved it, or every standby when there are too few voters. Only then does the CLI say the machine is revoked. A server that cannot reach a majority also loses its lease. If a takeover happens while a revocation is pending, the CLI sends it to the new server before anything else. Until that arrives, the new server could accept the revoked key.
- A standby can miss a revocation without knowing it. In an automatic takeover, a majority must hold each revocation and only a standby with the newest state can win. After a manual takeover, the new server shows how old its copy is and accepts no other machine until the owner confirms the list of linked machines.
- A provider without a sign-in on the new server stays paused.
- On takeover, reconcile the previous epoch using the [Runner acceptance barrier](0009-durable-task-and-run-recovery.md#runner-acceptance-barrier). A higher epoch fences delivery and never proves what an earlier command did. If missing history cannot be mapped to individual operations, hold the affected worktree bindings for owner reconciliation.
- After a takeover, runners refuse orders from the old server, which returns as a standby and resumes nothing by itself. Each takeover has a higher number than the last. Every order carries it, and runners stop work ordered under an older one.
- An automatic takeover is an election. A voting machine gives one vote per number, and saves it before answering, so two standbys cannot win the same number. It votes only for a standby whose state is at least as new as its own. We follow Raft's election rules instead of inventing our own.
- With automatic takeover, the server holds a short lease that the majority renews. When it cannot renew, it starts nothing new and cancels what is running before the lease ends. Runners follow the same lease and stop their own commands when it runs out, even if they cannot reach any server. The new server waits for the lease to end before it acts.
- A manual takeover cannot stop an old server that is cut off but still running. Runners refuse it, but it could still post comments or open pull requests on GitHub until it learns it was replaced. The command asks the owner to confirm that the old server is off, or to revoke its GitHub access first.
- Each runner and CLI keeps the addresses and keys of the server and its standbys, which the server updates. When the server does not answer, they try the standbys and accept only one with a known key and a number at least as high as the last they saw. They never accept two servers with the same number, which could happen if the owner started two manual takeovers. Going back to the old server is another takeover.
- Phase 2 prepares the stored data for copying. Phase 3 adds the copy and the manual takeover, and the automatic one follows it.
