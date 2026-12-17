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
