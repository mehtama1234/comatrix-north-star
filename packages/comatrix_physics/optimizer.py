"""Autonomous MAP-Elites / Pareto Co-Optimizer for Throughput x di/dt Droop x Energy (Layer 3)."""

from __future__ import annotations

from typing import Any

from comatrix_contracts import (
    ClusterTopologySpec,
    FabricCoordinationGenome,
    PhysicsEnvelopeSpec,
    WorkloadPattern,
)
from comatrix_kernel import ExperimentDAGStore

from .verification import FourTierVerificationPyramid


class ParetoCoOptimizer:
    """Searches (slot_duration_us, phase_stagger_groups, phase_stagger_step_us) for Pareto-optimal genomes."""

    def __init__(self, dag_store: ExperimentDAGStore | None = None) -> None:
        self._pyramid = FourTierVerificationPyramid()
        self._dag = dag_store

    def optimize(
        self,
        *,
        workload: WorkloadPattern = WorkloadPattern.ALLREDUCE_RING_TREE,
        racks: int = 8,
        gpus_per_rack: int = 8,
    ) -> dict[str, Any]:
        candidates: list[dict[str, Any]] = []
        parent_sha: str | None = None

        grid = [
            (1.4, 1, 0.0),   # Naive unstaggered lockstep (expected PDN critic rejection!)
            (1.6, 2, 10.0),
            (1.6, 4, 20.0),
            (1.6, 6, 25.0),
            (2.0, 4, 20.0),
            (1.4, 4, 20.0),
            (1.4, 8, 30.0),
        ]

        for idx, (slot_us, groups, step_us) in enumerate(grid, start=1):
            genome = FabricCoordinationGenome(
                genome_id=f"pareto-{workload.value}-c{idx}",
                workload=workload,
                topology=ClusterTopologySpec(racks=racks, gpus_per_rack=gpus_per_rack),
                physics=PhysicsEnvelopeSpec(
                    phase_stagger_groups=groups,
                    phase_stagger_step_us=step_us,
                ),
                slot_duration_us=slot_us,
            )
            res = self._pyramid.run(genome)
            status = "accepted" if res["overall_passed"] else "critic_rejected"
            if self._dag is not None:
                self._dag.record(
                    genome_sha256=genome.genome_sha256(),
                    parent_sha256=parent_sha,
                    genome_id=genome.genome_id,
                    workload=workload.value,
                    status=status,
                    evidence_label=res["outcome"].evidence_label,
                    receipt=res["eval_receipt"].to_dict(),
                )
            if res["overall_passed"]:
                parent_sha = genome.genome_sha256()

            candidates.append(
                {
                    "genome_id": genome.genome_id,
                    "genome_sha256": genome.genome_sha256(),
                    "slot_duration_us": slot_us,
                    "phase_stagger_groups": groups,
                    "phase_stagger_step_us": step_us,
                    "throughput_gain_pct": res["outcome"].inference_tokens_per_sec_gain_pct,
                    "training_reduction_pct": res["outcome"].training_time_reduction_pct,
                    "pdn_droop_pct": res["physics"]["staggered_pdn_droop_pct"],
                    "energy_saved_pct": res["physics"]["energy_per_token_saved_pct"],
                    "capex_avoided_usd": res["finops"]["equivalent_gpu_capex_avoided_usd"],
                    "overall_passed": res["overall_passed"],
                    "failed_attacks": res["critic"]["failed_attacks"],
                }
            )

        # Compute non-dominated Pareto frontier among passed candidates
        # Objectives: maximize throughput_gain_pct, minimize pdn_droop_pct
        passed = [c for c in candidates if c["overall_passed"]]
        frontier: list[dict[str, Any]] = []
        for c in passed:
            dominated = any(
                (other["throughput_gain_pct"] >= c["throughput_gain_pct"] and other["pdn_droop_pct"] <= c["pdn_droop_pct"])
                and (other["throughput_gain_pct"] > c["throughput_gain_pct"] or other["pdn_droop_pct"] < c["pdn_droop_pct"])
                for other in passed
            )
            if not dominated:
                frontier.append(c)

        frontier.sort(key=lambda x: x["pdn_droop_pct"])
        best = max(frontier, key=lambda x: x["throughput_gain_pct"]) if frontier else None
        return {
            "workload": workload.value,
            "evaluated_count": len(candidates),
            "passed_count": len(passed),
            "rejected_count": len(candidates) - len(passed),
            "frontier_count": len(frontier),
            "recommended": best,
            "pareto_frontier": frontier,
            "all_candidates": candidates,
        }
