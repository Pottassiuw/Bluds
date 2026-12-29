# Can Google sign-in bring Google AI Pro to Bluds?

[Issue 2](https://github.com/Pottassiuw/Bluds/issues/2) · 2026-12-29 · Documentation review only

**Yes, as an official program under ADR 0003.** Have the owner [sign in to Antigravity CLI with a personal Google account](https://antigravity.google/docs/install/). Bluds can delegate a task unattended to the unmodified `agy -p` process. Antigravity owns the agent loop and credentials. [Google explicitly permits headless delegation and supported extensions](https://antigravity.google/docs/faq/) and forbids extracting tokens for third-party use, turning the CLI into an inference proxy, or pooling a personal plan across users.

## What pays for the work?

- **Google AI Pro** includes Antigravity CLI usage. [Paid Pro quota](https://antigravity.google/docs/plans/) refreshes every five hours subject to a weekly cap. Other Antigravity surfaces share capacity. Check `/usage` and keep optional credit overages off unless the owner opts in.
- **Gemini CLI** lost personal Google sign-in access, including Pro, starting June 18, 2026. [Google directs consumers to Antigravity](https://developers.google.com/gemini-code-assist/docs/deprecations/code-assist-individuals).
- **Gemini API** lets Bluds run its own loop with an API key. [Google identifies Ultra for participating third-party apps](https://antigravity.google/docs/faq/). Pro sign-in supplies no equivalent direct entitlement. [API billing](https://ai.google.dev/gemini-api/docs/billing) uses a project's free tier where available or separately enabled paid usage. Never switch billing paths silently.

## Pilot before enabling

Use a trusted [custom agent](https://antigravity.google/docs/subagents/) with `excludeDefaultComponents: true`, an explicit tool list and only Bluds' MCP server. Select it with [headless CLI options](https://antigravity.google/docs/cli/headless/). Keep its configuration outside repository control. The daemon must authorize every operation before runner execution.

Verify the actual tool inventory from the initialization event. Test a permitted call and a denied call, then attempt direct file, shell, network and delegation operations in isolation. Reject unexpected capabilities. [CLI permissions](https://antigravity.google/docs/permissions/) can allow actions without prompting, and [headless denials can still exit successfully](https://antigravity.google/docs/cli/headless/). Check events, stderr and runner results. Pause on auth or quota failure. Exclusive daemon control and unattended reauthentication remain untested.
