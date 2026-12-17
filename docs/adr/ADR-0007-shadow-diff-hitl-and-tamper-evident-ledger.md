# ADR-0007: Shadow-Diff Parity, HITL 409 Halt Guards & Hash-Chained Audit Ledger

**In short.** Inherit `startup-factory`'s Layer-1 enterprise governance kernel: every candidate coordination schedule runs in shadow-diff parity against baseline ECMP, physical cutovers require RBAC-authorized HITL sign-off (with 409 halt guards), and every event is sealed into a SHA-256 hash-chained `AuditLedger`.

- **Status:** Accepted
- **Date:** 2026-12-16
- **Deciders:** Enterprise Governance & Site Reliability
- **Enforcing CI Check:** `tests/test_kernel_and_shadow_diff.py`

## Context
Deploying a fabric coordination engine onto a \$100M+ AI training cluster is a high-blast-radius operational change. Enterprises require tamper-evident auditability, fail-closed shadow verification, and explicit human authorization before switching from shadow advisory to active pacing.

## Decision
Implement `packages/comatrix_kernel/` using proven `startup-factory` primitives:
1. **`AuditLedger`:** Append-only SHA-256 hash chain (`prev_hash` → `entry_hash`) with HMAC-SHA256 export and `verify_chain()` tamper detection.
2. **`ShadowDiffEngine`:** Executes baseline (ECMP/RoCEv2) and candidate (CoMatrix) policies in parallel, tracking barrier speedup, tail-latency delta, and `safety_regression_count` (hard-blocking any regression).
3. **`HitlQueue`:** Routes active cluster cutovers and halt conditions to human operators with RBAC role checks (`infra_admin`, `fabric_approver`) and `409 Conflict` fail-closed halt guards when a safety halt is active.
4. **`ReleaseEvalGate`:** Emits a SHA-256 digested, HMAC-signed `CertificationVerdict` (`promote`, `hold`, or `block`) before any production rollout.
5. **`ExperimentDAGStore`:** Immutable SQLite WAL store tracking parent→child genome lineage and every accepted or critic-rejected trial.

## Alternatives Considered
- **Stateless logging without hash chaining or HITL guards:** Rejected; fails enterprise SOC2/ISO-27001 and hyperscaler change-management requirements.

## Consequences
- Every deployment decision is cryptographically replayable and tamper-evident.

## Verification
- `tests/test_kernel_and_shadow_diff.py`
