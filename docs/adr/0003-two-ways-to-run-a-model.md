# Two ways to run a model

With OpenAI, Bluds runs its own agent loop: OpenAI lets open-source, locally hosted apps use a person's ChatGPT plan directly. Anthropic does not let other apps offer Claude.ai login or route requests through its plans, so with a Claude plan Bluds runs the unmodified Claude Code program, which does its own sign-in and its own loop. In both cases the tools come from Bluds, so governance covers every tool call.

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
- The Claude Code version is pinned. A new version is accepted only after the same tests pass.
