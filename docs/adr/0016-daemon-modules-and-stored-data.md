# Daemon modules and stored data

The daemon is one process with SQLite ([ADR 0006](0006-modular-daemon.md)). Without clear owners for its data, GitHub or the chat would slowly become the center of the design, and replacing SQLite or splitting out a service would touch everything. So each module owns its tables, and work starts through one entry.

## Decisions

### Modules

| Module | Responsible for |
|---|---|
| `work` | Tasks, Runs, operations, the queue and recovery |
| `policy` | The owner's limits, permissions and approvals |
| `bots` | Identity, versions, teams and chats |
| `providers` | Provider Accounts, model loops, quota and errors |
| `runners` | Machines, keys, connections, reservations and the git relay |
| `github` | Polling, pull requests, Actions and comments |
| `audit` | The permanent record, redaction and logs |
| `store` | SQLite, transactions, migrations and the copy to standbys |
| `api` | The connection with the CLI and the desktop app |

- `work` is the center and knows nothing about GitHub, chat or workflows. They ask it for a Task through one entry ([ADR 0015](0015-first-launch-and-bots.md)), and it announces what changes. The workflows of phase 4 become one more module.
- Every table has one owner module, and only that module reads or writes it. The others call its functions.
- Every identity check goes through `policy`. Tables get no owner column until there is more than one user.

### What is written together

- Every state change is written in the same transaction as its audit record.
- These are also written all or none, even when they belong to different modules:
  - an approval marked as used, with the operation it allows;
  - a new Task, with the event that started it and the polling position;
  - an approved team, with all its Bots;
  - usage, with the Run's budget.
- Commands, pushes and calls to GitHub happen only after the write. [ADR 0009](0009-durable-task-and-run-recovery.md) covers a crash between the two.
- One connection does all the writing, in order. Reads use other connections.
- Notices between modules live in memory and go out only after the write. After a restart, each module reads the database again to find what is left to do.

### Where settings live

| Place | Holds |
|---|---|
| Database, changed through the CLI | The owner's limits, Bots, permissions, accounts, each repository's implementer and reviewer, and whether its label is on |
| Daemon TOML | Only what belongs to that machine: address, folders, disk limits and the command that wakes a Runner |
| Repository TOML, on the default branch | Checks, the label's name, allowed sites and stricter limits |

The owner's limits are in the database so that they follow a takeover. The daemon TOML is not copied, so each standby needs its own.

### What a standby copies

- `state.db` is copied whole and encrypted ([ADR 0008](0008-another-machine-can-take-over.md)). `local.db` stays on its machine, with caches, the state of each sign-in and the paths of log files.
- For each log, `state.db` keeps the hash, the size and which machine has it, so a new server can say where a missing log is ([ADR 0010](0010-cli-audit-trail.md)).
- Nothing that must be written together may be split between the two files, because SQLite does not make a transaction across files atomic in `WAL` mode.
- Credentials never enter either file.

### Changing version

- The daemon backs up the database, migrates it and only then starts work. If the migration fails, it restores the backup and tells the owner.
- An older version refuses a newer database.
- An outdated standby keeps receiving the copy but cannot take over until it is updated.

## Considered Options

- **Let modules read each other's tables:** rejected, because any change of schema or database would then reach every module.
- **Store notices in a durable queue:** rejected, because the database already records what is left to do, and a second record could disagree with it.
- **Keep the owner's limits in a file:** rejected, because a standby would take over with different rules.
- **Add an owner column to every table now:** rejected, because no planned phase has more than one user.
