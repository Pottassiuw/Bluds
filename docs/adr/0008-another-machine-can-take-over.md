# Another machine can take over as the server

If the server fails, another of the owner's machines becomes the server. The owner marks which machines are standbys and in what order. The daemon keeps an encrypted copy of its database on them, updated continuously.

Two machines cannot tell a dead server from a broken connection, and two active daemons could duplicate commands and pull requests. So the takeover is automatic only when a majority of voting machines agrees, which needs at least three. Only machines that are always on may vote: with a PC that is often off as the third voter, restarting one of the other two would stop the server. With fewer than three voters, Bluds alerts the owner, who confirms the takeover with one command.

## Considered options

- **Automatic takeover with two machines:** rejected, because a network failure would leave two active daemons.
- **Copying provider credentials to standbys:** rejected, because it would spread them across machines. The owner signs in once on each standby.

## Consequences

- A failure can lose the last few seconds of state. The new server checks GitHub and the runners before repeating any operation.
- A revocation is reported as complete only once the standbys have it. If one is offline, the owner is told.
- A provider without a sign-in on the new server stays paused.
- After a takeover, runners refuse orders from the old server, which returns as a standby and resumes nothing by itself. With automatic takeover, a server that loses the majority stops starting operations.
- After a manual takeover, an old server that is still running but cut off could keep calling GitHub until it learns it was replaced. The command must warn the owner to check that the old server is down.
- Phase 2 prepares the stored data for copying. Phase 3 adds the copy and the manual takeover, and the automatic one follows it.
