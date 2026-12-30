# Product vision

Bluds gives developers a persistent software engineering team on infrastructure they control. The owner delegates work, coordinates Bots and defines the rules they can act under. Bots keep working when the CLI and desktop close. The daemon makes permission checks, records decisions and pauses work when it needs the owner.

Start with a developer who works across several repositories and machines. Give them a reliable path from a chat request to a tested pull request. Grow from individual Bots to shared planning, reusable Factories and event-driven workflows. The infinite canvas helps owners compose and observe workflows. Most delegation still begins in chat.

## Product principles

- **One operational system.** CLI, desktop and future clients show the same Bots and work. A Linux server can run headless. The installation has one owner and requires no hosted Bluds account.
- **Durable identities and visible work.** A Bot retains its name and conversation across Runs, Runner moves and account changes. Show the current operation, wait reason and available next action.
- **Governance before autonomy.** Decisions and evidence carry enough context to verify the actor, policy, exact scope and commit. Approvals work across surfaces and never bypass the daemon.
- **Useful without GitHub intake.** Chat and planned workflows share one Task entry with optional issue admission. GitHub owns its Issues and pull requests. See [ADR 0018](../adr/0018-linked-issues-keep-source-ownership.md).
- **Design for long sessions.** Use expressive characters and atmosphere where they help with orientation and trust. Give evidence, code and logs familiar controls, legible type and compact layouts.
- **Stage by evidence.** Stabilize the CLI and own-repository PR path before production graphics, workflow composition or memory. See the [roadmap](../roadmap.md).

## Interaction research

| Reference | Apply in Bluds | Boundary |
|---|---|---|
| Discord | Persistent names and avatars, presence with a reason, topical rooms and scoped mentions | Operational presence comes from the daemon. A room has a project and a purpose. [Threads](https://support.discord.com/hc/en-us/articles/4403205878423-Threads-FAQ), [Status](https://support.discord.com/hc/en-us/articles/227779547-Changing-Online-Status) |
| Linear | Dense lists with grouping and saved views, keyboard triage, inbox that opens the affected object | Projects start with a small set of engineering views. [Inbox](https://linear.app/docs/inbox), [Display options](https://linear.app/docs/display-options) |
| GitHub | Diff-first evidence, comments attached to findings or a commit, clear merge handoff | Use Bluds audit identities and readiness rules with GitHub as remote source. [Pull request reviews](https://docs.github.com/en/pull-requests/reference/pull-request-reviews) |
| n8n | Inspect individual execution steps, their outputs and failure paths alongside the graph | Constrain blocks to software development and daemon-authorized effects. [Executions](https://docs.n8n.io/build/understand-workflows/understand-executions.md) |
| Zed | Fast navigation between contexts and precise keyboard actions | Profile common work surfaces on ordinary Linux hardware. [Command palette](https://zed.dev/docs/command-palette) |
| Raycast | Searchable commands that make the current action and target clear | Confirmation and policy rules still apply when invoked from the palette. [Quickstart](https://manual.raycast.com/quickstart) |
| Orca and OpenBot | Visible ownership, handoffs and workspaces across a team | Use permanent daemon-owned Bots with scoped privileges. Reference code and design assets stay with their original projects. [Orca orchestration](https://orca.dev/docs/cli/orchestration), [OpenBot](https://github.com/made-to-fit-ai/OpenBot), [ADR 0005](../adr/0005-study-reference-projects-without-copying.md) |
| Software Factory practice | Encode engineering expectations in reusable definitions and assess changes against evidence | Keep independent review and owner merge. [StrongDM Software Factory](https://factory.strongdm.ai/) |
| Management and simulation games | Let owners read everyday activity and interruptions at a glance, then inspect one teammate | Display actual work. Avoid game mechanics, simulated activity and decorative counters. [RimWorld](https://rimworldgame.com/) |

See the [desktop journeys](desktop.md) for interaction behavior and the [design brief](../design-brief.md) for the visual direction.
