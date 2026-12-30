# Bluds

> Bots that work while you sleep.<br>
> Rules they can't break.

Bluds is an open-source, self-hosted project for running a persistent team of software development Bots under rules you control. The planned experience starts in chat. Delegate work, inspect the evidence and decide what gets merged. A daemon on your infrastructure keeps working after you close its clients.

**Early development.** The Blood CLI can sign in with a ChatGPT plan and repair a failing test in a local Git worktree. The standalone pilot has no production isolation. Use it only with the bundled example. The Phase 2 daemon can persist an Orchestrator Conversation using a scripted provider on Linux. See [local daemon verification](docs/phase-2.md#verify-the-local-conversation). Distributed Runners, desktop, Factory and visual workflows are planned. See the [pilot scope and evidence](docs/phase-1.md).

The first engineering milestone is a correct pull request opened by Bluds in this repository, with passing local Checks and an owner-controlled merge.

[Documentation](docs/README.md) · [Roadmap](docs/roadmap.md) · [Glossary](GLOSSARY.md) · [MIT license](LICENSE)
