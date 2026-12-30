# Bluds

Always-on bots that do software development work under rules their owner controls.

## Language

**Bot**:
A permanent identity with its own name, instructions and permissions. It exists until someone removes it, whether a person or another **Bot** created it.
_Avoid_: Agent, assistant, subagent

**Subagent**:
A temporary helper that a **Bot** starts inside a single **Run**. It has no identity of its own and ends with that **Run**.
_Avoid_: Bot, child bot

**Provider Account**:
The owner's named sign-in to a model provider, assigned to one or more **Bots**.
_Avoid_: Subscription, login, profile

**Task**:
A goal from chat, an issue or a workflow, pursued through one or more **Runs**. Each **Task** has one worktree, one branch and at most one pull request.
_Avoid_: Work item

**Run**:
One piece of work done by one **Bot**, from start to result. A **Task** Run serves a Task. A **Conversation** Run answers a turn without a Task or a worktree.
_Avoid_: Session, job, execution

**Runner**:
A machine that does the hands-on work of a **Run**: files, commands and tests.
_Avoid_: Worker, node, host

**Check**:
A command a project requires to pass before a **Task**'s commit leaves its **Runner**.
_Avoid_: Test, gate, GitHub Actions result

**Finding**:
A problem that a reviewer **Bot** reports about one exact commit. It stays open until the reviewer or the owner closes it.
_Avoid_: Comment, issue

**Fix Round**:
One pass over a **Task**'s open pull request that answers failures, **Findings** or the owner's feedback with a new commit.
_Avoid_: Retry, attempt, iteration

**Factory**:
A versioned package of policy, **Roles**, **Task** templates, checks and workflows that a project adopts.
_Avoid_: Template, preset, pipeline

**Role**:
What a **Bot** is responsible for, and what it may and may not do, as defined by a **Factory**.
_Avoid_: Persona, profile

**Orchestrator**:
A **Bot** whose work is to split a **Task**, delegate it to other **Bots** and create new ones when needed.
_Avoid_: Manager, master

**Owner**:
The person who controls one Bluds installation, its limits and approvals. A provider or GitHub sign-in has its own identity.

**Project**:
An owner-defined engineering context that groups enrolled **Repositories**, Bots and a **Factory** choice. Each code-changing **Task** targets one Repository.

**Repository**:
An enrolled Git repository with its own default branch, Check definitions and restrictions. Several Repositories can participate in one Project.

**Issue**:
A tracked request or problem. A linked GitHub Issue has an external identity and lifecycle and can be a source for a **Task**.

**Pull Request**:
The GitHub proposal to merge a **Task**'s branch. Its current head identifies the commit under review.

**Conversation**:
The daemon-owned history of an owner and a **Bot**, including pointers to work and evidence.

**Room**:
A persistent, scoped conversation with multiple **Bots** and the owner. Bot identities and permissions carry into the Room.

**Provider**:
A service that supplies **Models** through a supported integration.

**Model**:
A provider-specific model identifier available to a **Provider Account**. A **Run** records the model it actually used.

**Approval**:
An owner's decision on an exact governed operation or a permitted Task-scoped allowance, recorded by the daemon.

**Workflow**:
A versioned definition of triggers, conditions and engineering actions.

**Workflow Execution**:
One occurrence of a **Workflow** at a pinned revision. It can start **Tasks** and refer to their **Runs**.
