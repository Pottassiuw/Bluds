# Two ways to run a model

With OpenAI, Bluds runs its own agent loop: OpenAI lets open-source, locally hosted apps use a person's ChatGPT plan directly. Anthropic does not let other apps offer Claude.ai login or route requests through its plans, so with a Claude plan Bluds runs the unmodified Claude Code program, which does its own sign-in and its own loop. A Google AI Pro plan works the same way, through the unmodified Antigravity CLI. In every case the tools come from Bluds, so governance covers every tool call.

## Considered Options

- **Claude through our own loop with plan credentials:** rejected, because Anthropic forbids it. An Anthropic API key can use our loop.
- **Every provider through its official program:** rejected, because the harness is the core of the product.

## Consequences

- The harness needs one interface that fits both a loop we run and a loop we only supply with tools.
- Claude plan limits assume ordinary individual use. Always-on bots may exceed that and put the user's account at risk, so the connection screen must say so.
- Claude Code can be held to tools from Bluds, as [tested on x86-64 Linux](https://github.com/Pottassiuw/Bluds/issues/9). Its options alone are not enough: a file named with `@` in the prompt is read without a tool call, so the daemon would not see it.
- Claude Code runs on the daemon's machine, in a sandbox that holds only the program, its sign-in and the connection to the daemon. The project is not visible to it.
- As further layers, Bluds turns off the built-in tools, ignores the project's and the user's settings, denies `Read` and `Edit`, and breaks every `@` in text that comes from outside.
- Bluds stops the Run when the tools are not exactly its own, when the connection to the daemon is missing or drops, or when an API key is in use instead of the plan. Without this, Claude Code goes on and reports success, and the model may repeat a command.
- Antigravity CLI can be held to tools from Bluds too, as [tested on x86-64 Linux](https://github.com/Pottassiuw/Bluds/issues/16). It must never start inside the project: a repository can replace our agent with its own and run its own hooks.
- Antigravity runs on the daemon's machine, in a sandbox with a private home and an empty folder. Besides the network, the sandbox reaches only the sign-in: the system keyring, or [on a machine without one](https://github.com/Pottassiuw/Bluds/issues/24), such as the Pi 4, a single file. Bluds writes the agent for each Run, and text from outside never becomes a file it loads.
- Antigravity does not report which tools its agent really has. Bluds stops the Run when the daemon does not receive the connection, or when a tool that is not ours appears.
- When Antigravity asks for a sign-in, Bluds stops it at once, pauses the Runs that need it and tells the owner. It never tries again by itself.
- On an always-on machine, the daemon has its own system user. Otherwise any program of the owner could read the sign-in files.
- Antigravity stays on the plan: credits are off and no API key is in its environment. When the quota ends, the Run pauses.
- The versions of both programs are pinned. A new version is accepted only after the same tests pass.
