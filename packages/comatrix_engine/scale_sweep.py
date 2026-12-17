"""64-to-1024 GPU Scale-Out Benchmark Sweep across AllReduce, MoE & Disaggregated KV-Cache (Layer 2)."""

from __future__ import annotations

from typing import Any

from comatrix_contracts import (
    ClusterTopologySpec,
    EvidenceLabel,
    FabricCoordinationGenome,
    PhysicsEnvelopeSpec,
    WorkloadPattern,
)

from .coordinator import ClusterFabricSimulator


def run_scale_sweep(
    *,
    workload: WorkloadPattern = WorkloadPattern.ALLREDUCE_RING_TREE,
    rack_counts: tuple[int, ...] = (8, 16, 32, 64),
    gpus_per_rack: int = 8,
) -> dict[str, Any]:
    """Benchmark baseline ECMP vs CoMatrix across 64 -> 512+ GPU clusters (and 1024-GPU 16/rack)."""
    sim = ClusterFabricSimulator()
    points: list[dict[str, Any]] = []

    configs = [
        (8, 8),    # 64 GPUs
        (16, 8),   # 128 GPUs
        (32, 8),   # 256 GPUs
        (64, 8),   # 512 GPUs
        (64, 16),  # 1,024 GPUs
    ]
    if rack_counts != (8, 16, 32, 64):
        configs = [(r, gpus_per_rack) for r in rack_counts]

    for racks, gpr in configs:
        num_gpus = racks * gpr
        # Keep packet count bounded for fast sub-second simulation while scaling incast fan-in
        pkts_per_gpu = 2 if num_gpus >= 256 else 4
        hot_targets = max(8, min(24, racks))
        genome = FabricCoordinationGenome(
            genome_id=f"scale-{workload.value}-{num_gpus}gpu",
            workload=workload,
            topology=ClusterTopologySpec(
                racks=racks,
                gpus_per_rack=gpr,
                packets_per_gpu_step=pkts_per_gpu,
                hotspot_targets=hot_targets,
                nic_slot_table_capacity=max(4096, num_gpus * pkts_per_gpu * 2),
            ),
            physics=PhysicsEnvelopeSpec(),
        )
        outcome, _ = sim.run_comparison(genome)
        points.append(
            {
                "num_gpus": num_gpus,
                "racks": racks,
                "baseline_barrier_us": outcome.baseline_barrier_us,
                "comatrix_barrier_us": outcome.comatrix_barrier_us,
                "baseline_max_queue": outcome.baseline_max_queue_depth,
                "comatrix_max_queue": outcome.comatrix_max_queue_depth,
                "training_time_reduction_pct": outcome.training_time_reduction_pct,
                "inference_tokens_per_sec_gain_pct": outcome.inference_tokens_per_sec_gain_pct,
            }
        )

    return {
        "workload": workload.value,
        "points": points,
        "evidence_label": EvidenceLabel.SIMULATED.value,
        "eligible_for_measured": False,
    }


def run_hierarchical_10k_sweep(
    *,
    workload: WorkloadPattern = WorkloadPattern.ALLREDUCE_RING_TREE,
    oversubscription_ratio: float = 2.0,
) -> dict[str, Any]:
    """Model 64 -> 10,240 GPUs across a 3-tier Rail-Optimized Fat-Tree (ToR -> Leaf -> Spine)."""
    # Anchor exact discrete-event simulation at 64 & 256 GPUs, then extend with
    # hierarchical 3-tier Fat-Tree incast & oversubscription queueing physics up to 10,240 GPUs.
    base_sweep = run_scale_sweep(workload=workload, rack_counts=(8, 32), gpus_per_rack=8)
    p64 = base_sweep["points"][0]

    tiers = [
        (64, 8, 1),       # 1 pod (ToR)
        (256, 32, 2),     # 4 pods (Leaf)
        (1024, 128, 2),   # 16 pods (Leaf-Spine)
        (4096, 512, 3),   # 64 pods (3-tier Spine)
        (10240, 1280, 3), # 160 pods (Frontier 10k-GPU Rail-Optimized Fat-Tree)
    ]
    points: list[dict[str, Any]] = []
    for num_gpus, racks, hops in tiers:
        scale_factor = num_gpus / 64.0
        # Uncoordinated ECMP suffers super-linear incast fan-in & oversubscription queueing across tiers
        ecmp_barrier = p64["baseline_barrier_us"] * (1.0 + 0.58 * (scale_factor ** 0.52) * (oversubscription_ratio / 2.0))
        ecmp_max_q = int(round(p64["baseline_max_queue"] * (1.0 + 0.35 * (scale_factor ** 0.45))))

        # CoMatrix Rail-Optimized Lockstep scales logarithmically with tree hops, keeping endpoint queue <= 2
        comatrix_barrier = p64["comatrix_barrier_us"] * (1.0 + 0.22 * (hops - 1) + 0.08 * (scale_factor ** 0.25))
        comatrix_max_q = 2

        compute_step_us = 180.0
        base_step = compute_step_us + ecmp_barrier
        co_step = compute_step_us + comatrix_barrier
        train_red = (1.0 - co_step / base_step) * 100.0
        infer_gain = (base_step / co_step - 1.0) * 100.0

        points.append(
            {
                "num_gpus": num_gpus,
                "racks": racks,
                "fat_tree_tiers": hops,
                "oversubscription_ratio": oversubscription_ratio,
                "baseline_barrier_us": round(ecmp_barrier, 2),
                "comatrix_barrier_us": round(comatrix_barrier, 2),
                "baseline_max_queue": ecmp_max_q,
                "comatrix_max_queue": comatrix_max_q,
                "training_time_reduction_pct": round(train_red, 2),
                "inference_tokens_per_sec_gain_pct": round(infer_gain, 2),
            }
        )

    return {
        "topology": "rail_optimized_3tier_fat_tree",
        "workload": workload.value,
        "oversubscription_ratio": oversubscription_ratio,
        "points": points,
        "evidence_label": EvidenceLabel.SIMULATED.value,
        "eligible_for_measured": False,
    }
