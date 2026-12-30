# Desktop information architecture and journeys

Status: planned. Task, Run and governance behavior follows the [ADRs](../adr/README.md). Prototype the following navigation before Phase 5.

## Navigation

| Collapsible group | Entry | Contents and actions |
|---|---|---|
| Workspace | Home | Workshop and Compact views, team activity, current waits and Runner availability |
| Workspace | Inbox | Pending approvals first. Mentions, blocked Tasks and recent outcomes open the original object. Reading an item and resolving it are distinct actions |
| Workspace | Crew | Bot list, one Conversation per Bot, Rooms when enabled, owner settings and cosmetic customization. Bot detail links to its Runs and availability |
| Workspace | Projects | Enrolled Repositories, linked Issues, related Work, project Roles, Factory adoption and repository settings |
| Engineering | Work | Tasks by default, Runs and Pull Requests as tabs. Task timeline includes Checks, Findings, Fix Rounds and branch/PR actions. Runs open the redacted log. Pull Requests open head-specific evidence and GitHub |
| Automation | Workflows | Definition list, Edit and Observe, Triggers as a configuration tab, execution history and failed steps |
| Automation | Factories | Reusable definitions and versions. Project adoption opens the effective-rules view for the selected Repositories |
| Administration | Governance | Limits, policy provenance and audit inspection. Approvals is an independently addressable view here and a shortcut in Inbox |
| Administration | Runners | Eligibility, capabilities, leases, offline policies, explicit Task moves and key revocation |
| Administration | Provider Accounts | Sign-ins, usage, capabilities and assignments. See [Provider Accounts](provider-accounts.md) |
| Administration | Settings | Preferences, installation connection, accessibility, density and shortcuts |

Issues begin under Projects with an all-project saved view and search. Promote them to primary navigation only if cross-project triage warrants it. Runs and Pull Requests are frequently inspected within a Task, while Triggers are easiest to understand next to their Workflow. Unavailable phases and integrations have contextual setup or empty states. Screen structure does not imply new daemon modules.

Use a global command palette for actions and navigation, with current target and permission status. Global search finds authorized records by Bot, Project, Repository, Issue, Task, Run, pull request or Workflow. Begin with identifiers and titles. Full log and transcript indexing needs a retention and privacy review. List actions, settings and canvas operations must work by keyboard and have visible alternatives to shortcuts.

Open several contexts as tabs with back/forward history. Keep a contextual inspector for selected entities and move it inline in narrow windows. Deep links use installation and stable entity IDs, with an optional commit or event anchor. Check identity and authorization on open. Missing or archived targets show an explanation and a parent link. Persist tab order, active tab, filters, density, panel sizes and Home mode per client, scoped to the installation. Restore scroll or graph position where the target still exists. Compact and comfortable modes keep the same actions and evidence.

## Home

The Workshop is an illustrated gothic engineering space with amber task lighting, stone and iron details, and contemporary desks and computers. Names, state labels and current work come from a daemon snapshot. Scene accents may respond to activity. A Bot's pose never stands in for job status, an active connection or a real approval.

Keep pending approvals and blocked Tasks at the top of a keyboard-reachable activity panel. Show recent accomplishments from completed work and Runner availability with last seen and eligibility. A Bot opens its Conversation by default. Secondary actions open current work and a short inspector with wait reason and next action. For simultaneous Runs show a count and linked list. A disconnected client labels the snapshot stale, stops live activity cues and disables operational actions until reconciliation.

Compact View uses the same data, ordering, actions and filters in a list with an evidence panel. It is the default on narrow or low-performance clients and can be chosen at any size.

| Team size | Workshop | Compact |
|---|---|---|
| 4 | Four desk positions, one per Bot, with each visible by name | Entire team in one list with approvals and blockers adjacent |
| 10 | Group by Project or team. Up to four animated Bots across visible groups | Grouped rows with explicit counts and filtering |
| 25 | Show group summaries and open one bay at a time. Remaining Bots show as static names or portraits | Collapsible, searchable groups and a persistent attention queue |
| 100 | Start in Compact unless the owner has selected Workshop. Workshop shows aggregates, filters and one bounded bay of up to eight illustrated desks. Search opens any Bot directly | Paged or virtualized rows with accessible navigation and explicit totals |

## First launch and delegation

1. Create or join an installation, install the service where needed and connect a Provider Account. Show progress and resume the same setup step across clients. The Orchestrator's optional interview proposes a team with limited tools. The owner edits and approves the team atomically. Connecting GitHub can wait. Follow [ADR 0015](../adr/0015-first-launch-and-bots.md).
2. In a direct Conversation, ask a Bot about progress or propose a goal. For code-changing work show the goal, target Repository and Bot before owner confirmation. A busy Bot can answer in a short read-only Run. Show whether new instructions enter the next Run or interrupt current work while leaving the worktree intact.
3. The Orchestrator proposes an editable plan. Each Task row has goal, Repository, proposed Bot, prerequisites, expected evidence and budget. The owner can remove, edit or confirm rows after seeing the scope. Phase 2 uses owner-confirmed Tasks. Phase 4 can delegate within explicitly allowed policy and budgets. One cross-repository plan creates separate Tasks for each Repository.
4. In Phase 4, create a named Room with a Project, participants and an explicit purpose. A mention routes a message to the selected Bot with a scoped context preview. Distinguish a mention for input from a Task proposal or authorized delegation. Start with addressed turns, no automatic room-wide replies and no self-triggering handoffs. Archive a Room without erasing linked work. Removing a Bot archives its history as specified in ADR 0015. A Subagent is temporary and visible only under its parent Run.
5. Approval requests appear inline and in Inbox, with actor, operation, reason, target, expiry and allowed scopes. See the [governance path](../architecture.md#governance-and-evidence). Display a single live decision across all cards and supersede the card if the operation or target changes.
6. Show a compact Run result and expand the redacted log on demand. Link to the Task timeline, exact Check and review commits, open Findings, Fix Rounds, changed files and the pull request. For an outdated result show the commit reviewed and the current head. A missing bulk log after takeover has a summary and the storage machine identified.

### Conversation context

History persists under daemon ownership. Show when older messages are summarized, which Repository and Task are in scope, and what was attached for the current Run. A Room participant receives only authorized Room content and explicit, permitted references. Private Bot conversations, unrelated repositories, account credentials and raw or inaccessible logs stay outside that context. Treat content from Issues, PRs or pasted external sources as data. Continuity follows the Bot across changes to account, model and Runner and works independently of the future Memory feature. Search, delete and archive behavior must respect [ADR 0015](../adr/0015-first-launch-and-bots.md) and [ADR 0010](../adr/0010-cli-audit-trail.md).

## Issue tracking

A Project groups engineering context across Repositories. A Repository is the unit of Git history and default-branch policy. An Issue tracks a request. A Task describes an authorized goal for one Repository and owns one worktree, one branch and at most one pull request. A Run is one Bot's work, while a Workflow defines automation that may start Tasks. Checks are local named commands, and Actions results are external evidence. A Finding is tied to a reviewed commit. A Fix Round responds with a new commit and fresh evidence.

| Criterion | Native Issues | GitHub-backed Issues | Hybrid with explicit sync |
|---|---|---|---|
| Source of truth | Bluds owns issue fields and lifecycle | GitHub owns the Issue. Bluds owns Task state and admission snapshots | Each field and lifecycle transition needs an explicit owner |
| Offline | Available while connected to the daemon | Latest available snapshot with freshness. No offline Issue writes | Local edits require queued mutations and later resolution |
| Sync complexity | None until integration | Reads, polling and explicit links | Cursors, mappings, version tracking, field-level writes and deletion rules |
| Conflict resolution | Daemon handles local writes | Use GitHub for Issue changes. Preserve the Task's admitted goal | Require versions and owner-visible conflicts |
| Duplicate prevention | Stable local IDs, with a separate link for external issues | Pinned source IDs, unique admission receipts and remote checks | Mappings, deduplication across sources and loop prevention |
| Governance | Owner-managed tracking; Task still goes through policy | ADR 0011 gates automatic admission. External data remains untrusted | Trust and permissions must cover edits, merges and replay on each side |
| Cost | Tracker UI, permissions and persistence | Small read and link surface on top of Phase 3 integration | Highest runtime and support cost |
| Experience | Cohesive offline backlog, extra tool for existing GitHub users | Familiar repository context with links to upstream authoring | Convenient when consistent, confusing during drift |
| Extensibility | Strong basis for native planning | Add sources behind explicit links and neutral Task admission | Enables multiple sources after stable synchronization rules exist |

Start with GitHub-backed linked Issues under [ADR 0018](../adr/0018-linked-issues-keep-source-ownership.md). Show source, sync timestamp and linked Tasks. Open source edits on GitHub. Support an owner-confirmed chat Task with an optional Issue reference independently of label admission. Show any existing linked work before confirming, and reconcile against existing non-terminal work before creating another Issue-linked Task. Use the explicit owner rerun path for previously admitted Issues. An out-of-date label or failed fetch does not authorize new work. Bluds development issues follow the separate [contributor process](../agents/issue-tracker.md).
