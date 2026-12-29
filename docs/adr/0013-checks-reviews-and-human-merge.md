# Checks, reviews and human merge

A Task ends in a pull request that the owner merges. Bots share the owner's GitHub account in phase 3, so GitHub cannot say who reviewed what, and the owner cannot approve or request changes on a pull request opened from their own account. The daemon therefore decides readiness itself, and ties every check result and review to one exact commit so that a green result never vouches for code it did not cover.

## Decisions

### Local checks gate every push

- The repository's TOML on the default branch lists the named **Check** commands. All must pass. Edits to that list on a Task's branch apply only after merge.
- With no list, the Task moves to `waiting` (`owner_decision`) instead of opening an unchecked pull request.
- The pull request opens only after every Check passes in the clean detached worktree at the exact commit being pushed ([ADR 0012](0012-runner-assignment-and-command-execution.md)). The same gate applies to every later push.
- After three failed attempts, the Task waits for the owner with its branch kept on the Runner and no pull request. If a Check already fails on the base commit, Bluds reports it and waits rather than fixing unrelated code.
- Bluds never relies on draft pull requests, which private repositories on free plans lack.

### GitHub Actions results attach to the head commit

- Only results for the pull request's current head commit count. Older ones stay in the audit trail and decide nothing.
- The latest attempt of every workflow run and every commit status must pass, including optional ones.

| Result | Effect |
|---|---|
| `success`, `neutral`, `skipped` | Passes |
| `failure`, `timed_out`, `startup_failure`, or a failed commit status | Starts a **Fix Round** |
| `cancelled`, `action_required`, or unfinished after 60 minutes | Waits for the owner |
| Nothing within 5 minutes of the push | Treated as a commit without Actions, and shown as such in the CLI |

- Check for a merge conflict before applying the 5-minute rule, because GitHub does not start `pull_request` workflows on a conflicting pull request.
- Bluds cannot rerun Actions (`Actions: Read-only`, [ADR 0011](0011-github-polling-and-task-admission.md)). When the owner reruns them, the new attempt is picked up and the Task continues.

### The reviewer Bot

- Phase 3 has one reviewer Bot, separate from the implementer and unable to edit files. It starts once Actions pass on the current commit.
- Its review is recorded in Bluds and posted as pull request comments. It covers only the commit it read, so every new commit needs local Checks, Actions and review again, in that order.
- On a later review, it receives the full pull request diff, the changes since its last review, and the earlier **Findings**.
- The implementer fixes a Finding or disputes it with a reason, but never closes it. The reviewer confirms the fix or accepts the dispute. If it keeps a disputed Finding, the owner decides.

### Whose comments cause work

- Only the owner's comments and the reviewer Bot's Findings can start a fix. The owner is matched by numeric account ID, and a comment edited by anyone else does not count.
- A Bot comment is one whose hidden `bluds:op` marker ([ADR 0009](0009-durable-task-and-run-recovery.md)) and GitHub comment ID both match a recorded operation. The marker alone is not enough, because anyone can copy it.
- Other people's comments appear in the CLI, and the owner can forward one to the Task.
- Comment text is always data. It can describe a fix but never change policy.
- Bluds waits until the owner has posted nothing new for 5 minutes, then handles all submitted reviews, inline comments and general comments in one Run. A CLI command starts it at once. Comments posted during a fix wait for the next round.
- Bluds replies to an owner's request with the fixing commit, but only the owner resolves it.

### Limits

- A pull request gets three automatic Fix Rounds. Actions failures, reviewer Findings and conflicts with the default branch share that count. Feedback from the owner resets it.
- The three local attempts inside each round are counted separately, as are the recovery Runs of ADR 0009.
- If a Bot concludes that its change did not cause the failure, or ends without a new commit, the Task waits for the owner at once.

### When the branch or its base changes

- New commits on the default branch do not make results stale. Bluds merges the default branch into the Task's branch only when GitHub reports a conflict or the owner asks. It never rebases, and the merge commit goes through everything again.
- If the owner pushes to the branch, Bluds cancels the active Run, brings the commits into the worktree, and repeats Checks, Actions and review. It waits for the owner when local edits conflict, when history was rewritten, or when it cannot confirm who pushed. It never overwrites the owner's work.
- Bluds does not send changes to `.github/workflows` in phase 3. The token has no `Workflows` permission, so GitHub would refuse the push even after an approval. Bluds blocks the change before the commit, shows the proposed diff in the CLI, and waits for the owner to apply it.

### Handoff and merge

- Task gains two `waiting` reasons beyond those in ADR 0009: `checks` while Actions run, and `owner_review` when it is the owner's turn. Neither holds a Bot's concurrency slot.
- A Task reaches `owner_review` only when, on the same commit, local Checks and Actions pass, the review has no open Finding, and there is no conflict. This wait never expires.
- Bluds alerts the owner in the CLI and keeps one summary comment on the pull request, with the commit, the results and the rounds used.
- Only the owner merges, on GitHub.

| Event | Task |
|---|---|
| Merged, even before everything passed | `done`. Bluds cancels any active Run and records the commit and what was missing |
| Closed without merging | `cancelled` |
| Reopened later | Nothing restarts by itself. The owner resumes it from the CLI |

- An issue closed by its own pull request's merge counts as `done`, not as the external closure described in ADR 0011. Bluds checks the pull request before it reacts to a closed issue.
- Bluds does not delete the remote branch.

## Considered Options

- **Open the pull request early to show partial work:** rejected, because a pull request would no longer mean that local Checks passed, and drafts are not available everywhere.
- **Read readiness from GitHub's review state:** rejected, because GitHub does not let an author approve or request changes on their own pull request.
- **Review before Actions finish:** rejected, because it spends plan quota on commits that may already be broken.
- **Carry a review over to later commits:** rejected, because a fix can introduce a problem the review never saw.
- **Require only the checks GitHub marks as required:** rejected, because many repositories mark none, and a failing optional workflow would go unnoticed.
- **Retest whenever the default branch moves:** rejected, because busy repositories would keep pull requests in a permanent loop of checks.
