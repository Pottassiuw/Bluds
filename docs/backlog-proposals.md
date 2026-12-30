# Backlog proposals

Drafts for owner review. This file proposes GitHub Issue changes. The existing [issue tracker conventions](agents/issue-tracker.md) apply when publishing is authorized.

## Update existing Issues

| Issue | Placement and proposed update | Acceptance criteria |
|---|---|---|
| [#1 Architecture map](https://github.com/Pottassiuw/Bluds/issues/1) | Phase 2–3 parent. Link the [walkthrough](architecture.md) and ADR 0016. Keep #30 as the executable specification review. Refresh the stale “nothing left” and Antigravity keyring notes with #24, #28 and #31 | Map separates accepted decisions and unresolved validation. Links the own-repo PR proof and dependencies. Keeps Phase 4–6 work out of the first PR milestone |
| [#30 Walk one request](https://github.com/Pottassiuw/Bluds/issues/30) | The repository now has a [walkthrough](architecture.md) and [Phase 2 daemon specification](phase-2.md). ADRs 0021–0023 record the decisions on Conversation Runs, command output and owner-client access | The [eight scenarios](issue-30-scenarios.md) and [Phase 2 recovery cases](phase-2.md#recovery) complete the documentation acceptance criteria for owner review. Keep runtime and executable Git relay validation with the phase work |
| [#28 Pi 4 Runner connection and isolation](https://github.com/Pottassiuw/Bluds/issues/28) | Phase 2–3 validation. Retain the successful transport results. Require an effective memory-limit self-test for Pi Runner eligibility and decide whether to authorize host configuration changes | Test with nobody logged in, reconnect after a silent drop and durable reconciliation after restart. Record configuration and measured Caddy and daemon costs. If memory enforcement is absent, show ineligible Runner status and preserve headless daemon eligibility |
| [#31 Provider Accounts and simultaneous Runs](https://github.com/Pottassiuw/Bluds/issues/31) | Phase 2 provider validation, retaining account separation and refresh cases. Add explicit account capability and failure states | Validate two accounts per supported provider, same-account concurrency, default and explicit reassignment, expiry, revocation and standby sign-in. Record a supported concurrency policy and fail closed if boundaries fail |
| [#34 Early Memory](https://github.com/Pottassiuw/Bluds/issues/34) | Keep as research after the first PR. Distinguish durable chat from cross-context memory. Prefer Phase 6 unless a measured need supports an earlier scoped notes feature | Show evidence of repeated owner friction and define source, approval, scope, budget, edit/delete and untrusted-text rules before advancing. Approved notes cannot broaden policy |
| [#35 Skill review](https://github.com/Pottassiuw/Bluds/issues/35) | Keep separate from Factory adoption. Resolve before any Bot can install a skill, independent of phase | Test quarantine, exact-version owner consent, revocation and daemon enforcement. Evaluate scanner footprint and limitations before a dependency choice |

### Closed decision history

Keep [#3](https://github.com/Pottassiuw/Bluds/issues/3) and [#4](https://github.com/Pottassiuw/Bluds/issues/4) as target and pilot evidence, [#5](https://github.com/Pottassiuw/Bluds/issues/5) and [#6](https://github.com/Pottassiuw/Bluds/issues/6) as policy and recovery decisions, and [#17](https://github.com/Pottassiuw/Bluds/issues/17) and [#18](https://github.com/Pottassiuw/Bluds/issues/18) as topology and takeover history. The GitHub, Runner, review and audit specifications extend the record from [#12](https://github.com/Pottassiuw/Bluds/issues/12), [#13](https://github.com/Pottassiuw/Bluds/issues/13), [#14](https://github.com/Pottassiuw/Bluds/issues/14) and [#15](https://github.com/Pottassiuw/Bluds/issues/15). Account, first launch and daemon modules retain decisions from [#10](https://github.com/Pottassiuw/Bluds/issues/10), [#11](https://github.com/Pottassiuw/Bluds/issues/11) and [#29](https://github.com/Pottassiuw/Bluds/issues/29). Record implementation or evidence gaps in open work tied to these decisions.

## New Issue drafts

### Prove Bluds can open a correct pull request in its own repository

Phase 3. Child of #1. Depends on the #30 contract, isolated Runner and provider baseline, and the first Phase 2 CLI slice. Follow the [architecture walkthrough](architecture.md).

- Take one owner-confirmed chat request and an eligible owner-labelled Issue through fixtures for the shared admission entry. Demonstrate an actual correct PR from one path on the owner's eligible PC Runner.
- Retain exact-commit local Check evidence, Actions status, independent review and a Fix Round example. Use human merge and show the handoff in the CLI.
- Restart at a durable boundary and verify no duplicate Task, branch, push or PR. Demonstrate provider quota and Runner-offline waiting with redacted evidence and a safe continuation.

### Define and test versioned Workflows and Factories in one Repository

Phase 4. Depends on Phase 3 Task lifecycle and decisions on ADRs [0019](adr/0019-versioned-repository-workflows.md) and [0020](adr/0020-project-pinned-factories.md). Define the CLI fixture in the [automation model](automation.md).

- Validate an owner-triggered Workflow with a Task, named Check, approval gate and failure branch. Reject cycles and replay a trigger safely.
- Adopt a Factory, show its effective policy and upgrade diff, and pin historical evidence to its original revision. An upgraded definition cannot widen permissions or rewrite in-flight behavior.
- Close the CLI during execution and reconnect after restart. Demonstrate one uncertain external outcome waiting for the owner.

### Specify addressed turns and Task delegation in multi-Bot Rooms

Phase 4. Depends on #30 and durable Phase 2 chat. Use the [collaboration journey](product/desktop.md#first-launch-and-delegation).

- Show one persistent Room with named participants, a scoped mention and an editable proposal that creates work through the Task entry.
- Test duplicate delivery, archived participants, cross-project attachments and a creator whose grant ceiling was tightened. A Subagent stays scoped to its parent Run.
- Record design decisions only where the existing author and Bot identity model needs an extension.

### Validate the Linux desktop interaction and canvas stack

Design exploration from Phase 2. Phase 5 production depends on a passed feasibility gate and a stable daemon client contract.

- Prototype Workshop and Compact with 4, 10, 25 and 100 Bots, plus the canvas fixture with Edit, Observe and accessible outline.
- Test the Blood canvas first under ADR 0001. Compare a native/web alternative only if needed. Record support for keyboard, Orca screen reader, high-DPI, software rendering, packaging and the proposed memory and frame budgets.
- Test disconnect and client closure against a headless daemon before selecting a production stack. Produce a measured decision record if the stack choice is durable.

### Explore Gothic Engineering and the landing signature motion

Independent design exploration from Phase 2. Scope includes brand, Vesper and Hood concepts, theme validation, TUI and desktop sketches, and 1440/390 landing prototypes. See the [brief](design-brief.md) and [landing spec](design/landing-page.md).

- Distinguish the four Roles in 16×16 grayscale. Test state clarity, Portuguese glyphs, both themes and reduced motion.
- Use early-development labels and keyboard-operable demonstration fixtures. Compare the proposed HTML, CSS and lightweight art baseline with any optional effect using the same performance and fallback tests.
- Deliver choices and versioned design exports for owner review. Production landing or asset work follows separate authorization.
