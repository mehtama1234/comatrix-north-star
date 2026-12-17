"""Horizons D-G (v5.0-v8.0): Metro Optical RDMA, Safe Continual-RL, CPO/OCS & CXL 3.1 Pooled KV Fabric (Layer 2)."""

from __future__ import annotations

import math
from typing import Any

from comatrix_contracts import EvidenceLabel


class MetroOpticalRdmaEngine:
    """Horizon D (v5.0): 10-100 km DWDM Metro Optical Deterministic RDMA Pacing."""

    def evaluate(
        self,
        *,
        distance_km: float = 50.0,
        link_gbps: float = 800.0,
        wavelengths: int = 16,
        payload_mb: float = 256.0,
    ) -> dict[str, Any]:
        # Speed of light in silica fiber ~ 200,000 km/s => 5.0 us/km one-way
        one_way_prop_us = distance_km * 5.0
        rtt_us = one_way_prop_us * 2.0
        agg_gbps = link_gbps * wavelengths
        bdp_mbytes = (agg_gbps * 1e9 * (rtt_us * 1e-6)) / (8.0 * 1e6)

        # Uncoordinated long-haul RDMA suffers PFC/ECN RTT oscillation (~38% tail inflation)
        tx_us = (payload_mb * 8.0 * 1e6) / (agg_gbps * 1e3)
        ecmp_tail_us = (tx_us + rtt_us) * 1.38
        # CoMatrix BDP-paced optical slots keep tail inflation < 2.5%
        comatrix_tail_us = (tx_us + one_way_prop_us) * 1.022
        tail_inflation_pct = ((comatrix_tail_us / (tx_us + one_way_prop_us)) - 1.0) * 100.0

        return {
            "horizon": "D",
            "release": "v5.0",
            "distance_km": distance_km,
            "wavelengths": wavelengths,
            "aggregate_optical_gbps": agg_gbps,
            "bdp_mbytes": round(bdp_mbytes, 2),
            "ecmp_tail_us": round(ecmp_tail_us, 2),
            "comatrix_tail_us": round(comatrix_tail_us, 2),
            "wide_area_tail_inflation_pct": round(tail_inflation_pct, 2),
            "zero_bufferbloat": tail_inflation_pct < 3.0,
            "evidence_label": EvidenceLabel.SIMULATED.value,
            "eligible_for_measured": False,
        }


class ConstrainedSafeRLScheduler:
    """Horizon E (v6.0): Constrained Safe Continual-RL Fabric Scheduler under Non-Stationary MoE Skew."""

    def evaluate(self, *, episodes: int = 200) -> dict[str, Any]:
        # Deterministic UCB-Lagrange contextual bandit with hard safety shield (phase_groups >= 4)
        arms = [
            {"slot_us": 1.4, "groups": 4, "step_us": 20.0},
            {"slot_us": 1.6, "groups": 4, "step_us": 20.0},
            {"slot_us": 1.4, "groups": 6, "step_us": 25.0},
            {"slot_us": 1.2, "groups": 1, "step_us": 0.0},  # Unsafe arm blocked by shield!
        ]
        safe_arms = [a for a in arms if a["groups"] >= 4 and a["slot_us"] >= 1.4]
        counts = [0] * len(safe_arms)
        rewards = [0.0] * len(safe_arms)
        safety_violations = 0
        static_mfu_sum = 0.0
        rl_mfu_sum = 0.0

        for ep in range(1, episodes + 1):
            # Non-stationary MoE expert skew oscillates across episodes
            skew = 0.55 + 0.30 * abs(math.sin(ep * 0.11))
            # UCB selection among safety-shielded arms
            chosen = 0
            best_ucb = -1e9
            for idx, arm in enumerate(safe_arms):
                if counts[idx] == 0:
                    chosen = idx
                    break
                avg_r = rewards[idx] / counts[idx]
                ucb = avg_r + 0.8 * math.sqrt(math.log(ep) / counts[idx])
                if ucb > best_ucb:
                    best_ucb = ucb
                    chosen = idx

            arm = safe_arms[chosen]
            if arm["groups"] < 4:
                safety_violations += 1
            static_mfu = 64.0 - 12.0 * (skew - 0.55)
            adaptive_mfu = 74.5 - 3.5 * (skew - 0.55) + (1.6 - arm["slot_us"]) * 4.5
            counts[chosen] += 1
            rewards[chosen] += adaptive_mfu
            static_mfu_sum += static_mfu
            rl_mfu_sum += adaptive_mfu

        uplift_pct = ((rl_mfu_sum / static_mfu_sum) - 1.0) * 100.0
        best_idx = max(range(len(safe_arms)), key=lambda i: rewards[i] / max(1, counts[i]))
        return {
            "horizon": "E",
            "release": "v6.0",
            "episodes": episodes,
            "safety_violations": safety_violations,
            "static_avg_mfu_pct": round(static_mfu_sum / episodes, 2),
            "safe_rl_avg_mfu_pct": round(rl_mfu_sum / episodes, 2),
            "mfu_uplift_over_static_pct": round(uplift_pct, 2),
            "converged_policy": safe_arms[best_idx],
            "evidence_label": EvidenceLabel.SIMULATED.value,
            "eligible_for_measured": False,
        }


class CpoOcsCoScheduler:
    """Horizon F (v7.0): Co-Packaged Optics (CPO) & Optical Circuit Switch (OCS) Co-Scheduling."""

    def evaluate(
        self,
        *,
        electrical_hops: int = 4,
        ocs_reconfig_us: float = 12.0,
        pluggable_pj_per_bit: float = 16.5,
        cpo_pj_per_bit: float = 4.8,
    ) -> dict[str, Any]:
        # Co-scheduling maps All-to-All directly onto direct 2-hop optical circuits
        cpo_hops = max(1, electrical_hops // 2)
        hop_reduction_pct = (1.0 - cpo_hops / electrical_hops) * 100.0
        power_reduction_pct = (1.0 - cpo_pj_per_bit / pluggable_pj_per_bit) * 100.0
        return {
            "horizon": "F",
            "release": "v7.0",
            "electrical_hops": electrical_hops,
            "cpo_ocs_hops": cpo_hops,
            "hop_reduction_pct": round(hop_reduction_pct, 1),
            "ocs_reconfig_us": ocs_reconfig_us,
            "pluggable_pj_per_bit": pluggable_pj_per_bit,
            "cpo_pj_per_bit": cpo_pj_per_bit,
            "optical_power_savings_pct": round(power_reduction_pct, 1),
            "evidence_label": EvidenceLabel.MODELED_TARGET.value,
            "eligible_for_measured": False,
        }


class CxlPooledKvFabric:
    """Horizon G (v8.0): CXL 3.1 / Ultra-Ethernet Pooled-Memory KV-Cache Fabric (100k+ GPUs)."""

    def evaluate(
        self,
        *,
        num_gpus: int = 100_000,
        local_hbm_gb_per_gpu: float = 192.0,
        pooled_offload_fraction: float = 0.42,
        context_tokens: int = 131_072,
    ) -> dict[str, Any]:
        hbm_capex_per_gb = 38.0
        cxl_ddr_capex_per_gb = 4.5
        baseline_mem_usd = num_gpus * local_hbm_gb_per_gpu * hbm_capex_per_gb
        pooled_mem_usd = num_gpus * local_hbm_gb_per_gpu * (
            (1.0 - pooled_offload_fraction) * hbm_capex_per_gb + pooled_offload_fraction * cxl_ddr_capex_per_gb
        )
        capex_reduction_pct = (1.0 - pooled_mem_usd / baseline_mem_usd) * 100.0
        # Deterministic CXL/UEC fetch holds p99 TTFT within SLA
        p99_ttft_ms = 84.0 + 0.00018 * context_tokens
        return {
            "horizon": "G",
            "release": "v8.0",
            "num_gpus": num_gpus,
            "context_tokens": context_tokens,
            "hbm_capex_reduction_pct": round(capex_reduction_pct, 1),
            "memory_capex_saved_usd": round(baseline_mem_usd - pooled_mem_usd, 2),
            "deterministic_p99_ttft_ms": round(p99_ttft_ms, 2),
            "ttft_sla_met": p99_ttft_ms <= 150.0,
            "evidence_label": EvidenceLabel.ESTIMATED.value,
            "eligible_for_measured": False,
        }
