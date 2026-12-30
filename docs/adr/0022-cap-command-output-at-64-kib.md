# Cap command output at 64 KiB

Status: accepted for Phase 2 and Phase 3. Implementation verification is pending.

## Context

[ADR 0009](0009-durable-task-and-run-recovery.md) and [ADR 0010](0010-cli-audit-trail.md) specify 64 KB head/tail. [ADR 0012](0012-runner-assignment-and-command-execution.md) reads that as 64 KB at each end. A uniform byte limit is needed for transport, storage, replay and display.

## Decision

Allow at most 65,536 bytes of redacted output total, across stdout and stderr for one command or Check. When truncating, retain up to 32,768 bytes from the beginning and 32,768 from the end of the combined capture, with stream labels and observation order. Record truncation outside the payload. Apply the same bound at the Runner and daemon after their respective redaction passes. Transfer results outside the SSE control stream. The Runner retains the bounded result until durable acknowledgement and keeps the existing compact receipt afterward.

The Runner receipt references the Runner-redacted result. The stored evidence reference covers the daemon-redacted bytes. Store and compare them for their own purposes because the daemon can further redact output. Unavailable output is explicit and never permits raw output to pass through.

This supersedes the per-end allowance in [ADR 0012](0012-runner-assignment-and-command-execution.md) and fixes units and scope for ADRs 0009 and 0010. Transport frame sizing, receipt lifetimes, and the Phase 1 pilot's separate model output budget retain their existing contracts.

## Considered options

- Separate 64 KiB allowances per end or per stream would increase transport and storage overhead and leave interleaving ambiguous.
- A tail-only cap would lose setup output and early diagnostics.
- Character counts would vary in transmitted bytes with encoding.

## Consequences

Phase 2 can use a bounded collector and a single result size across implementations. Older Phase 1 logs remain standalone. A future larger result needs a versioned contract and storage evidence. Verify byte boundaries, mixed streams, expansion during redaction, duplicate results and durable acknowledgement. See [command output and audit](../phase-2.md#command-output-and-audit).
