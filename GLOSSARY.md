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
One piece of work done by one **Bot**, from start to result.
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
