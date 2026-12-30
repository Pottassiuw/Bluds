# Provider interface and accounts

[ADR 0003](0003-two-ways-to-run-a-model.md) gives Bluds two kinds of model loop: its own for OpenAI, and the official programs for Claude and Google. The daemon needs one way to start, measure, stop and trust both, without ever holding credentials that a provider does not let other apps hold.

## Decisions

### One interface, at the level of a Run

- The daemon gives a provider the goal, the tools and the limits of a **Run**, and receives events and one final result. There are two implementations: the Bluds loop (OpenAI), and an official program (Claude Code, Antigravity).
- In both, every tool call goes through the same authorization in the daemon.
- Phases 2 and 3 support plans only: ChatGPT, Claude and Google AI Pro. API keys come later behind the same interface. Bluds never moves from a plan to pay-per-use billing.

### Accounts belong to the owner and are assigned to Bots

- The owner registers any number of named **Provider Accounts**. Each **Bot** uses the one the owner chose, or the default. So one Bot can run on Claude, another on OpenAI and another on Antigravity, and several Bots can share an account.
- Each account has its own directory on the daemon's machine. A Run's sandbox sees only the account of that Run.
- No Bot can add, change or remove an account.
- When a Bot creates another Bot, the owner picks the new Bot's account in the approval. The new Bot does not run before that. The owner can instead set new Bots to take their creator's account.

### Sign-in

- **OpenAI:** the CLI opens the browser on the owner's computer and sends the credentials to the daemon over the authenticated connection. Only the daemon stores and renews them.
- **Claude Code and Antigravity:** the owner installs the program on the daemon's machine. `bluds login` shows the provider's link, and the owner pastes back the single-use code. The daemon hands that code to `claude auth login` or `agy login --no-browser` and does not keep it. The program stores its own sign-in, which Bluds never reads, copies or stores.
- Bluds warns the owner 7 days before a Claude sign-in ends, because using it does not extend it.

### Usage and quota

- Bots may use 100% of a plan by default. The owner can set a lower limit for accounts whose provider reports usage. OpenAI does not, so only token budgets apply there.
- Bluds checks a Run's budget at every step the provider reports, and before every tool call.
- When an account's quota ends, only the Tasks on that account wait. If the provider gives no reset time, one Task tries again after an hour.
- A Bot can have an ordered list of fallback accounts, empty by default, which may include accounts of the same provider. Bluds switches only between Runs, never inside one, and shows the switch in the CLI and the audit trail. The setup screen warns that rotating accounts to avoid limits may break a provider's terms.

### Account concurrency gate

Until [issue #31](https://github.com/Pottassiuw/Bluds/issues/31) records passing evidence for the specific integration and supported version, allow one active provider session or credential-changing action per Provider Account. Acquire the account slot before opening a Task or Conversation provider loop or starting standalone renewal or sign-in. Renewal inside that session uses its slot. Release it only after the session and any credential writer have stopped. Busy-Bot replies, retries and fallback attempts respect the same account slots. A queued Run holds no provider session and waits for capacity. An account requires verified storage isolation before enabling simultaneous use with a second account of that integration. If safe serial sign-in or renewal itself cannot be validated, keep that integration or account unavailable. An owner-entered concurrency limit can tighten the validated maximum.

### Errors

| Error | Effect |
|---|---|
| Sign-in missing, expired or refused | The Task moves to `waiting` (`sign_in`) and Bluds tells the owner. It never retries by itself |
| Quota reached | The Task moves to `waiting` (`quota`) |
| Provider unavailable | The Bluds loop retries 3 times. Official programs retry by themselves. After that, the recovery Runs of [ADR 0009](0009-durable-task-and-run-recovery.md) apply |
| Request refused | The Task moves to `waiting` (`owner_decision`) |
| No event for 10 minutes with no tool running | Bluds ends the Run and checks the quota before another one |

The last rule exists because Antigravity, with credits off, waits for its quota in silence instead of failing.

### Cancellation

1. The daemon refuses new tool calls and cancels the running command on the Runner.
2. It stops the model. For OpenAI, it closes the request. For a program, it sends `SIGINT`, then `SIGTERM` after 5 seconds, then `SIGKILL` after 5 more.
3. Anything the model says after step 1 is ignored.

### When the rules cannot be guaranteed

- Bluds never runs with partial control, in any mode, including full access.
- Before each Run, it checks the program's version, the sandbox and the kind of sign-in. If a check fails, or control is lost during a Run, it ends the Run and blocks that provider until the owner resolves it. Other providers continue.
- Each Bluds release lists the program versions it was tested with. To accept a newer one, the owner runs a command that repeats the control tests, which uses a little of the plan.

### Losing or replacing the server

- Runners never hold a provider sign-in, so revoking one affects none.
- If the server is lost, Bluds lists the access the owner must revoke on each provider's site.
- Sign-ins are not copied to standbys ([ADR 0007](0007-one-daemon-links-the-owners-machines.md)). Each standby needs its own, made in advance, and the CLI shows which accounts are missing on each.

## Considered Options

- **Paste a long-lived access token** (`claude setup-token`): rejected, because Bluds would have to store it. Anthropic does not let developers collect or store Claude.ai credentials, and Google does not allow Antigravity tokens outside its official program. The single-use code is as easy for the owner.
- **One interface at the level of a model request:** rejected, because official programs run their own loop and do not expose single requests.
- **One account per provider:** rejected, because the owner wants to give Bots separate subscriptions.
- **Reserve part of every plan for the owner by default:** rejected by the owner. It remains a setting.
- **Switch provider automatically when quota ends:** rejected as a default, because it sends the project to another company without the owner choosing it.
