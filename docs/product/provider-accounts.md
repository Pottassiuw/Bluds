# Provider Accounts

Status: planned behavior within [ADR 0014](../adr/0014-provider-interface-and-accounts.md). The current pilot has one local ChatGPT sign-in. Validate isolation and concurrency before enabling multiple plan accounts in production.

## Identity and ownership

| Identity | Purpose |
|---|---|
| Owner | Authorizes changes and approvals in one self-hosted installation |
| Bot | Permanent daemon-owned identity with versioned instructions, permissions, account and model assignment |
| Provider | Supplies models through a supported sign-in and runtime integration |
| Provider Account | Named owner sign-in, scoped to a local credential directory or provider-managed storage. Several accounts can use one provider, and several Bots can share one account |
| Model | Provider-specific choice from the selected account's available capabilities |
| GitHub identity | Pinned owner identity for repository operations, separate from model billing and access |
| Runner identity | Revocable machine key for execution and transport. It holds no provider sign-in |

## Owner journey

- Add a named account, pick a provider and follow its supported sign-in flow. Show which machine stores the sign-in. Use the authenticated owner connection for OpenAI handoff and hand a single-use code to the official Claude Code or Antigravity program where supported. Present plan-use requirements and account-specific capabilities, including model availability, quota reporting and tested concurrency. ADRs [0003](../adr/0003-two-ways-to-run-a-model.md) and [0014](../adr/0014-provider-interface-and-accounts.md) govern supported methods.
- Assign an account and compatible model per Bot or use the owner default. Show resolved account and model before saving and record what each Run used. Preview affected Bots and Tasks before reassignment. Apply the owner-approved change to subsequent Runs. Offer explicit cancellation if an active Run must stop now. When approving a new Bot, choose its account or apply the owner-configured creator-account default.
- Show signed-in, missing sign-in, expiring, quota-wait, provider-unavailable and blocked-by-control-check states with a reason and action. Warn before Claude expiration at the ADR's seven-day point. Show reported usage with freshness, plus per-Run token counts and time. Use an explicit “unavailable” value for missing plan quota data. Reserve money estimates for supported metered accounts in a later phase.
- Show active Runs, eligible capacity and which Tasks are waiting by account. Shared quota is account-level. Limits and concurrency come from tested provider capabilities and daemon policy. Until integration-specific evidence is available, serialize provider sessions and credential changes per account. Use the [account concurrency gate](../adr/0014-provider-interface-and-accounts.md#account-concurrency-gate). [Issue #31](https://github.com/Pottassiuw/Bluds/issues/31)
- When quota is reached or sign-in is lost, the Task waits and its current Run ends. Show separate states for quota, unavailable provider and control failure. Offer eligible owner actions, including reauthenticate or explicitly reassign. Usage estimates and restart times must come from observed data or the ADR's policy, with the source visible.
- Keep the optional fallback list empty by default. The owner explicitly configures order and cross-provider data exposure. Display a switch between Runs before subsequent work and in the audit history. Apply provider restrictions and model capabilities before a fallback. Account rotation to circumvent quotas and automatic plan-to-paid switches are prohibited.
- On revocation or removal, show affected Bots, Runs and standbys. Stop affected access through the daemon and direct the owner to the provider for upstream revocation, including if the daemon machine is lost. After takeover show missing local sign-ins, with Tasks waiting for the owner. Credentials remain on the machine where the provider or daemon stores them. The CLI and desktop share the same account authority.

Acceptance covers two accounts from one provider, two providers, concurrent Runs on a shared account, expiry during work, exhausted quota, missing standby sign-in, rejected reassignment and revocation. An unrelated account continues to work throughout. A credential never appears in audit output, a Runner or another account's sandbox.
