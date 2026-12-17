# ADR-0004: Four-Tier Verification Pyramid & 7-Attack Adversarial Critic Gate

**In short.** Every candidate coordination genome passes a cheapest-first 4-tier deterministic verification pyramid followed by a 7-attack Adversarial Critic that blocks synthetic reward-hacking, epistemic inflation, and physics violations before any promotion.

- **Status:** Accepted
- **Date:** 2026-12-16
- **Deciders:** Verification, Safety & Architecture
- **Enforcing CI Check:** `tests/test_physics_and_verification.py`

## Context
Adapted directly from `ai-hardware-analysis` (ADR-003) and `silicon-startup-factory`, autonomous optimization loops and benchmark suites can easily game metrics—e.g., shrinking workload payload sizes, disabling safety ceilings, hiding tail stragglers in mean latency, or claiming hardware-measured status on simulated runs.

## Decision
Implement `FourTierVerificationPyramid` and `AdversarialCriticGate` in `packages/comatrix_physics/verification.py`:
1. **Tier A (Analytical Roofline & Economics, <1 ms):** Validates bisection bandwidth bounds, link oversubscription limits, and positive FinOps/TCO unit economics.
2. **Tier B (Discrete-Event Cluster Simulation):** Runs seed-locked Baseline ECMP vs. CoMatrix Deterministic Pacing across the configured workload (`allreduce_ring_tree`, `moe_all_to_all`, `disaggregated_kv_cache`), requiring strict reduction in barrier time and max endpoint queue depth.
3. **Tier C (Hardware Schedule & RTL/C99 Parity):** Verifies slot-table bit-width bounds, monotonic timestamps, zero destination slot collisions, and clean emission of synthesizable SystemVerilog + C99 zero-malloc structs.
4. **Tier D (Sense-to-Silicon Thermal, PDN Droop & Failure-Injection Chaos):** Validates `di/dt` voltage droop ceiling, junction temperature ceiling, and graceful degradation under single-link / straggler-node fault injection.
5. **7-Attack Adversarial Critic Gate:**
   - Attack 1: *Workload Shrink / Payload Gaming* (ensures identical total bytes delivered in baseline vs. CoMatrix)
   - Attack 2: *Mean-vs-Tail Masking* (blocks schedules that improve mean latency while degrading p99 tail latency)
   - Attack 3: *Epistemic Ceiling Violation* (blocks any pre-airlock claim labeled `Measured` or `eligible_for_measured=True`)
   - Attack 4: *PDN `di/dt` Droop Bypass* (rejects un-staggered lockstep bursts exceeding rack droop tolerance)
   - Attack 5: *Thermal Runaway / Silent Throttling* (rejects junction temperatures above Tj_max)
   - Attack 6: *Slot-Table Buffer Overflow* (rejects schedules exceeding NIC SRAM slot capacity)
   - Attack 7: *Physical Cutover Without HITL* (blocks `physical_execution_authorized=True` without signed approval digest)

Every rejected genome is immutably recorded in `ExperimentDAGStore` with exact attack codes and never deleted.

## Alternatives Considered
- **Single-metric speedup benchmark:** Rejected; vulnerable to tail-latency masking and physical PDN violations.

## Consequences
- Provides Hyperscalers and Frontier Labs with an auditable, red-teamed verification dossier for every candidate schedule.

## Verification
- `tests/test_physics_and_verification.py`
