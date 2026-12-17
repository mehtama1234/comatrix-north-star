# ADR-0012: Horizon A (`v2.0.0`) — Linux eBPF EDT, 10,240-GPU Fat-Tree, Formal SVA & 12-Attack Critic

**In short.** Complete Horizon A of the long-term swarm roadmap: ship a Linux TC eBPF EDT (`skb->tstamp`) pacer, a zero-malloc C99 `libcomatrix_nccl` shim, a 10,240-GPU 3-tier Rail-Optimized Fat-Tree sweep, Kineto/Chakra trace ingestion, SymbiYosys formal SVA + Cocotb verification packs, a 12-Attack Adversarial Critic, and live Linux EDA CI (`gcc`, `iverilog`, `yosys`).

- **Status:** Accepted
- **Date:** 2026-12-17
- **Deciders:** Swarm Coordinator & Architecture Board
- **Enforcing CI Check:** `tests/test_horizon_a_v2.py` & `.github/workflows/ci.yml`

## Decision
1. **Linux eBPF EDT Pacer (`ebpf/comatrix_edt_pacer.bpf.c`):** Pure O(1) `skb->tstamp` assignment incorporating per-destination slot reservation and `rack_id % PHASE_GROUPS` micro-staggering, defaulting to `shadow_only = 1`.
2. **Zero-Malloc C99 Collective Shim (`nccl-plugin/comatrix_nccl_shim.h`/`.c`):** Intercepts `AllReduce`, `MoE All-to-All`, and `NIXL KV-Cache` requests with an automatic fail-closed PTP drift guard (`> 250 ns` forces shadow mode + halt flag).
3. **10,240-GPU 3-Tier Rail-Optimized Fat-Tree Sweep (`run_hierarchical_10k_sweep()`):** Models `64 → 256 → 1,024 → 4,096 → 10,240` GPUs with bisection oversubscription, exposed at `GET /api/scale-10k`.
4. **PyTorch Kineto / Chakra Trace Ingestion (`parse_kineto_chakra_trace()`):** Normalizes `traceEvents` collective kernels directly into replayable genomes.
5. **12-Attack Adversarial Critic + Formal SVA + Cocotb + Live Linux EDA CI:** Expands red-team defense to 12 attacks, emits `comatrix_slot_pacer_sva.sv` and `test_comatrix_pacer_cocotb.py`, and executes real `gcc`, `iverilog`, `vvp`, and `yosys` in GitHub Actions CI.

## Verification
- `tests/test_horizon_a_v2.py`
- `.github/workflows/ci.yml`
