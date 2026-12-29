# Blood for the core

The daemon, harness and CLI are written in Blood, although it is pre-alpha and breaks compatibility between releases. We accept that risk for native binaries, checked effects that make the harness easy to test, and built-in libraries for terminal, desktop UI, HTTP and SQLite.

## Consequences

- The compiler version is pinned, and each upgrade is its own change.
- Blood takes no outside pull requests, so a compiler bug that blocks us means a workaround or a fork.
- The desktop app is planned in Blood too, but only after a canvas prototype works on Linux. If it fails, only the client changes language.
