# First launch, Bot identity and how work starts

[ADR 0021](0021-conversation-runs-have-no-task.md) defines Conversation Run ownership and recovery. [ADR 0023](0023-owner-client-access.md) defines owner-client joining.

A **Bot** outlives its Runs, its model and the machine it started on, so its identity, permissions and chat belong to the daemon and not to a provider. Chat is the main way to give it work. A labelled GitHub issue is one optional entry, not the center of the product.

## Decisions

### First launch

- `bluds` asks whether to create a server on this machine or join an existing one with a single-use code. Creating one takes five steps:
  1. Install the daemon as a service, showing every command that needs `sudo` before it runs.
  2. Connect a **Provider Account** ([ADR 0014](0014-provider-interface-and-accounts.md)).
  3. Do the interview or skip it.
  4. Approve the team.
  5. Connect GitHub and choose repositories. This can wait.
- If the owner stops midway, the next `bluds` continues from the same step.
- The interview is a chat with the orchestrator, of at most five questions: projects, what to delegate, how much autonomy, which machines and which account. In it, the orchestrator's only tool is proposing a team. It reads no code and runs nothing.
- Skipping it offers a default team of one implementer and one reviewer. Refusing that leaves only the orchestrator. The interview can be done later.

### Approving a team

- One screen lists each Bot's name, **Role**, instructions, permissions, repositories, account, model and budget. The owner can edit or remove any of them. Approval creates all of them or none.
- With more than one account, the proposal puts the implementer and the reviewer on different providers, so one is less likely to repeat the other's mistakes.
- An approved team counts as created by the owner.

### Identity

- A Bot's internal ID never changes. Its name, instructions, permissions, account and model can change, but only the owner changes them. A Bot can suggest changes, including to itself.
- Every change makes a new version, and each Run records the version it used.
- Removing a Bot ends its Runs and archives its chat and history. Nothing is erased.

### What a Bot may do, and what it may grant

| Role | May | May not |
|---|---|---|
| Orchestrator | Read, chat, plan, propose Bots and Tasks | Edit, run commands, push |
| Implementer | Read, edit, run commands, push to its Task's branch, open the pull request | Review its own work |
| Reviewer | Read, run **Checks**, record **Findings** | Edit, push |
| Investigator | Read, run commands in a disposable worktree, report | Push, open a pull request |

- Each Bot has two lists set by the owner: what it may do, and what it may grant to Bots it creates. A new Bot never gets more than its creator may grant.
- The orchestrator may grant the initial Roles without holding their permissions, and cannot grant them to itself. Other Roles grant only what they may do.
- The limit follows the creator. When the owner reduces what a creator may grant, its Bots shrink with it at the next operation. If the creator is removed, its Bots keep its last limits until the owner changes them.

### How work starts

- Chat, a labelled issue and, in phase 4, custom workflows all create the same **Task** through one entry in the daemon. A new trigger does not change what happens after it.
- **Chat with a Bot:** the Bot states the goal and the repository, and the Task starts when the owner confirms.
- **Chat with the orchestrator:** it reads the code, plans the feature with the owner and proposes a list of Tasks. Each approved one goes to the repository's implementer. Delegating and following up without that approval comes in phase 4.
- **Labelled issue:** off by default, and turned on per repository ([ADR 0011](0011-github-polling-and-task-admission.md)).
- Each repository has an implementer and a reviewer, which must be different Bots. The approved team fills them in. If one is missing, the Task waits for the owner.
- A Bot works on one Task at a time by default, and the owner can raise that. A waiting Task does not hold the place.

### Chat

- Each Bot has one continuous chat, which belongs to the daemon and survives restarts and changes of provider. Every answer is a new Run that receives the instructions, a summary of the older conversation and the recent messages.
- The full history is redacted, kept until the owner deletes it, and copied to standbys. Each Run appears in the chat as a card with its state and result, and opens its log. Logs follow the retention in [ADR 0010](0010-cli-audit-trail.md).
- A busy Bot still answers, in a short read-only Run that knows the Task's progress and does not take the Task's place. If a message changes the work, the owner chooses to apply it in the next Run or to interrupt and apply it now. The worktree is kept.
- Messages are stored with their author, so that rooms with several Bots can come later without a new format.

## Considered Options

- **Make the GitHub issue the main entry:** rejected, because Bots must also help with everyday questions and one-off features.
- **Give the orchestrator every permission it grants:** rejected, because planning does not need editing or commands, and one compromised Bot would then hold everything.
- **Fix a new Bot's limits when it is created:** rejected, because reducing the creator later would leave its Bots with more than it may grant.
- **Keep the chat in the provider's session:** rejected, because it would be lost on a change of account and could not move to a standby.
