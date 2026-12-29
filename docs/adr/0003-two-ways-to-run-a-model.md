# Two ways to run a model

With OpenAI, Bluds runs its own agent loop: OpenAI lets open-source, locally hosted apps use a person's ChatGPT plan directly. Anthropic does not let other apps offer Claude.ai login or route requests through its plans, so with a Claude plan Bluds runs the unmodified Claude Code program, which does its own sign-in and its own loop. In both cases the tools come from Bluds, so governance covers every tool call.

## Considered Options

- **Claude through our own loop with plan credentials:** rejected, because Anthropic forbids it. An Anthropic API key can use our loop.
- **Every provider through its official program:** rejected, because the harness is the core of the product.

## Consequences

- The harness needs one interface that fits both a loop we run and a loop we only supply with tools.
- Claude plan limits assume ordinary individual use. Always-on bots may exceed that and put the user's account at risk, so the connection screen must say so.
- Replacing Claude Code's built-in tools with ours is documented but not yet tested.
