# Another machine can take over as the server

If the server fails, another of the owner's machines becomes the server. The owner marks which machines are standbys and in what order. The daemon keeps an encrypted copy of its database on them, updated continuously. The database never holds provider credentials, so the copy has none.

Two machines cannot tell a dead server from a broken connection, and two active daemons could duplicate commands and pull requests. So the takeover is automatic only when a majority of voting machines agrees, which needs at least three. Only machines that are always on may vote: with a PC that is often off as the third voter, restarting one of the other two would stop the server. With fewer than three voters, Bluds alerts the owner, who confirms the takeover with one command.

## Considered options

- **Automatic takeover with two machines:** rejected, because a network failure would leave two active daemons.
- **Copying provider credentials to standbys:** rejected, because it would spread them across machines. The owner signs in once on each standby.

## Consequences

- A failure can lose the last few seconds of state. The new server checks GitHub and the runners before repeating any operation, and asks the owner when it cannot tell whether one finished.
- An approval is recorded as used before its operation starts. An approval missing from the copy is asked for again, and is never assumed.
- A revocation is reported as complete only once the standbys have it. If one is offline, the owner is told.
- A standby can miss a revocation without knowing it. In an automatic takeover, a majority must hold each revocation and only a standby with the newest state can win. After a manual takeover, the new server shows how old its copy is and accepts no other machine until the owner confirms the list of linked machines.
- A provider without a sign-in on the new server stays paused.
- After a takeover, runners refuse orders from the old server, which returns as a standby and resumes nothing by itself. Each takeover raises a number that every order carries, and runners stop work ordered under an older one.
- With automatic takeover, the server holds a short lease that the majority renews. When it cannot renew, it starts nothing new and cancels what is running before the lease ends. The new server waits for that lease to end before it acts.
- After a manual takeover, an old server that is still running but cut off could keep calling GitHub until it learns it was replaced. The command must warn the owner to check that the old server is down.
- Phase 2 prepares the stored data for copying. Phase 3 adds the copy and the manual takeover, and the automatic one follows it.
