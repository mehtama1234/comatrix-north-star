# ADR-0002: Deterministic Lockstep GPU Fabric Coordination Engine

**In short.** Replace uncoordinated, bursty GPU collective releases with a time-slotted, destination-conflict-free deterministic schedule so packets arrive in step, eliminating switch incast queues and barrier stragglers without modifying GPU application code.

- **Status:** Accepted
- **Date:** 2026-12-16
- **Deciders:** Fabric Systems & Distributed AI Architecture
- **Enforcing CI Check:** `tests/test_coordination_engine.py`

## Context
At scale (64 to 100,000+ GPUs), distributed AI training (AllReduce, Pipeline/Tensor Parallelism) and frontier inference (MoE All-to-All, Disaggregated Prefill→Decode KV-Cache transfers) suffer from severe tail-latency amplification:
- GPUs release collective packets simultaneously onto shared ToR/Spine switches.
- Hotspot endpoints experience N-to-1 incast, building deep switch queues and triggering PFC pauses or ECN/DCQCN oscillation.
- Because collective barriers wait for the single slowest straggler, one congested endpoint stalls all GPUs in the job, depressing MFU and tokens/sec.

CoMatrix.io demonstrates that coordinating packet release times across the fabric so transfers arrive in lockstep eliminates queue buildup and stragglers across diverse GPU and switch architectures with zero application changes.

## Decision
1. Implement `DeterministicCoordinator` in `packages/comatrix_engine/coordinator.py` supporting three first-class AI traffic matrices:
   - `allreduce_ring_tree` (frontier pre-training / post-training gradient synchronization)
   - `moe_all_to_all` (sparse Mixture-of-Experts skewed hot-expert dispatch)
   - `disaggregated_kv_cache` (Prefill-to-Decode KV-Cache burst transfer with TTFT/ITL awareness)
2. Compute conflict-free, destination-paced release slots (`release_us = arrival_slot_us - flight_time_us`) using deterministic bipartite/per-destination slot reservation (`slot_duration_us`) so endpoint queue depth stays bounded (`<= 1` packet in service, zero incast collapse).
3. Pair the coordinator with a deterministic, seed-reproducible discrete-event cluster simulator (`ClusterFabricSimulator`) that executes identical traffic matrices under both **Baseline (Uncoordinated ECMP/RoCEv2)** and **CoMatrix (Deterministic Lockstep)** modes, reporting exact MFU uplift, barrier reduction, p99 tail latency, max queue depth, and inference tokens/sec gain.

## Alternatives Considered
- **Reactive congestion control only (DCQCN / ECN / PFC):** Rejected as primary mechanism because reactive loops act *after* queues form (RTT-delayed) and suffer from PFC head-of-line blocking / deadlocks.
- **Proprietary switch hardware forklift:** Rejected for Phase 1; violates CoMatrix's core value proposition ("fits the infrastructure you have, no forklift upgrades").

## Consequences
- Reproducible, auditable before/after speedup benchmarks across 64–1024+ GPU topologies.
- Exposes the exact per-node release schedule table needed by both software eBPF/NCCL shims (Phase 1) and hardware SmartNIC/ASIC pacers (Phases 2–3).

## Verification
- `tests/test_coordination_engine.py`
