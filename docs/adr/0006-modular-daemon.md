# Start with a modular daemon and distributed runners

Phases 2 and 3 serve one owner per installation. Thousands of independent installations spread the load across their own machines. Many active bots on one installation put pressure on a single daemon.

Deploy the Blood daemon as one process with SQLite, subject to the phase 1 pilot. Keep scheduling, policy, provider integration and persistence behind internal interfaces. The owner sets policy and the daemon authorizes each operation. Runners enforce those limits and perform workspace operations as described in [ADR 0004](0004-hands-on-work-happens-on-runners.md).

## Considered options

- Separate services from day one would require coordinating approvals and recovery across processes on a Pi 4 before we know where contention occurs.
- Running builds inside the daemon would tie its responsiveness to project workloads and conflict with ADR 0004.

## Consequences

- Add runner capacity when eligible work waits for execution slots. More runners cannot resolve provider quotas or database contention.
- Measure queue delay, daemon response time and storage contention separately. Use the [capacity decision](https://github.com/Pottassiuw/Bluds/issues/3) to guide changes to deployment or storage.
- Keep ownership checks in the policy module. Shared company installations and hosted SaaS will need separate decisions on identity, isolation and quotas before multiple owners can share infrastructure.
