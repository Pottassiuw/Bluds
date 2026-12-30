# Phase 1: harness pilot and Blood on the Pi 4

Status: approved pilot. Both tracks have recorded passing evidence. The pilot remains a standalone CLI. See the [roadmap](roadmap.md) for later phases and the [glossary](../GLOSSARY.md) for terms.

Phase 1 answers two questions before we build the daemon:

- **Track A:** can our own harness, written in Blood, fix a broken test by itself?
- **Track B:** does a Blood program with HTTP and SQLite run on a Raspberry Pi 4?

The tracks are independent and can run in parallel.

## Done when

| Track | Result |
|---|---|
| A | `bluds fix` repairs the example project in 3 out of 3 runs, without changing its tests |
| A | With a test that cannot pass, `bluds fix` stops at its limit and reports failure |
| B | The binary, built on a PC, answers HTTP on the Pi 4 and keeps its data after a restart |

## Not in this phase

Daemon, permanent bots, governance modes, approvals, Claude, API keys, triggers, runners, containers, CI, factory, desktop, canvas and memory.

## Track A: the harness

### Commands

```sh
bluds login
bluds fix ./examples/broken-test --test "python3 -m unittest" --protect tests
```

- `login` connects a ChatGPT plan.
- `fix` starts one run. `--test` is the command that decides success. `--protect` names a path the run must not change, and can be repeated.
- `fix` exits with `0` when the test passes, `1` when the run stops without a fix, and `2` for a usage or setup error.

### The loop

1. Check that the project is in a Git repository with no uncommitted changes. Create a worktree on a new branch, `bluds/<run-id>`.
2. Run the test. If it already passes, stop: there is nothing to fix.
3. Send the model the task, the test output and the tool definitions.
4. Run each tool the model calls and send back the result. Repeat until the model stops calling tools.
5. Bluds runs the test itself. The model saying "fixed" does not count.
6. If the test passes and the protected paths are unchanged, report success. Otherwise, send back the reason and return to step 4. That was one attempt.

The run keeps the worktree and prints its path and diff. It does not commit, push or merge.

### Limits

A run stops at the first limit it reaches. These defaults are starting values, to adjust after real runs.

| Limit | Default |
|---|---|
| Failed attempts | 3 |
| Total time | 15 minutes |
| Tokens, input plus output | 300,000 |
| One command | 2 minutes, then its whole process group is killed |
| Output sent to the model per tool call | 32 KB, with a note when text was cut |

### Tools

| Tool | Does | Refuses |
|---|---|---|
| `read_file` | Returns a text file, or a range of its lines | Paths outside the worktree, including through symlinks |
| `edit_file` | Replaces one exact piece of text, or creates a file | The same, protected paths, and text that is missing or appears more than once |
| `run_command` | Runs a shell command in the worktree and returns output and exit code | Nothing |

`run_command` can also change protected files, so step 6 compares their contents with the starting commit, using a private Git index. New files that `.gitignore` hides are not reported, because test runs leave caches there.

### OpenAI sign-in

We use OpenAI's preview flow for [open-source and locally hosted apps](https://developers.openai.com/siwc/token-sharing-open-source).

- `login` opens the system browser and receives the answer on `127.0.0.1`. It uses PKCE, `state` and `nonce`, and validates the ID token.
- OpenAI signs ID tokens with RS256, which Blood's `jwt` package does not support. The `openssl` command checks the signature.
- First sign-in registers the app. Later sign-ins reuse the issued client ID and this machine's host ID.
- If the user did not allow plan usage, `login` says so and stops.
- Credentials go to `~/.config/bluds/`, readable only by the owner and written atomically.
- Access tokens last one hour. Refresh replaces both tokens, so only one process may refresh at a time.

### Model requests

- `POST https://api.openai.com/v1/responses` with `store: false` and `stream: true`.
- OpenAI keeps no history, so each request sends every previous item, including encrypted reasoning items.
- The three tools go inside one namespace, because this route does not accept loose functions.
- The model comes from the account's own model list. `--model` overrides the default.
- Requests go through `curl`, because Blood's TLS is unaudited. Tokens never appear in command arguments, where other users of the machine could read them.

| Response | Action |
|---|---|
| Expired token | Refresh once and retry. If that fails, ask for `bluds login` |
| Plan usage limit, which can also arrive inside a stream that started with status 200 | Stop and link to the ChatGPT usage page |
| Temporary failure (`503`, network) | Retry up to 3 times with growing delays |
| Anything else | Stop and show the status, error code and request ID |

### Run log

Each run writes one JSON Lines file to `~/.local/state/bluds/runs/`: requests, tool calls, results, token counts and the reason it stopped. It never contains credentials. The file is readable only by the owner, because command output can hold private data.

### Safety

`run_command` has the same access as the user who starts Bluds. A worktree separates files, but it does not protect the computer. Commands do not receive Bluds credentials through the environment, but they could still read them from disk.

In this phase, use `bluds fix` only on the example project. Isolation is required before other people's issues can start a run.

## Track B: Blood on the Pi 4

A small program with one endpoint: `GET /visits` adds a row to a SQLite file and returns the total.

1. On the PC, build for `aarch64-unknown-linux-gnu` with `BLOOD_CPU=generic`. The Pi 4 does not support the newer ARM instructions Blood uses by default.
2. Copy the binary to the Pi over SSH and start it.
3. Call the endpoint from the PC 1,000 times. Restart the program and check that the total is still correct.
4. Record memory use and binary size.

If the glibc build does not work, try `aarch64-unknown-linux-musl`. If both fail, the Pi 4 is not a supported target, and we decide what replaces it before phase 2.

Requirements: a 64-bit system on the Pi (`uname -m` prints `aarch64`), SSH access, and an ARM sysroot on the PC.

## Code layout

Only what this phase needs:

```text
cli/                    commands and output
harness/                loop, tools, OpenAI provider
spikes/pi/              track B, deleted when the phase ends
examples/broken-test/   Python project with one real bug, standard library only
docs/
```

Blood is pinned to `0.0.26`. Upgrades are separate changes.

## Tests

The provider is replaceable, so automated tests use scripted model answers and no network:

- Fixes on the first attempt, and after a failed attempt.
- Stops at each limit.
- Rejects a fix that changes a protected file, through `edit_file` or `run_command`.
- Rejects paths outside the worktree, including symlinks.
- Kills a command that runs too long, with the processes it started.
- Handles an expired token, a usage limit and a stream that ends early.
- Leaves no credentials in the run log.

The 3 real runs in "Done when" use a real account and are started by hand.

## Order of work

1. Install Blood, pin the version and run a test on the PC.
2. Prove the riskiest part first: sign in and stream one answer through `curl`.
3. Tools, then the loop, tested with scripted answers.
4. `bluds fix` with the real model on the example project.

Track B can start after step 1.

## Recorded evidence

- Track A completed three of three live repairs without changing tests. The impossible-test case stopped after three attempts and exited with code 1. [Pilot results](https://github.com/Pottassiuw/Bluds/issues/4#issuecomment-8204167299)
- Track B passed on a Raspberry Pi 4 (8 GB, Debian 13) with a generic CPU build. The single-client HTTP/SQLite program handled 1,000 requests and preserved the count across restarts. Its reported peak memory was 6.5 MB and binary size 5.1 MB. A restart delay of at least 100 ms avoided the port reuse failures observed in this test. [Pi 4 pilot](https://github.com/Pottassiuw/Bluds/issues/4#issuecomment-8199585572)

## Still unverified

The Pi test covers one table and one client. Daemon capacity, durable operation recovery across power loss and Runner isolation have separate gates. The OpenAI sign-in flow remains subject to provider changes.
