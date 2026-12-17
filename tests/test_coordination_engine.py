"""ADR-0002 verification: Deterministic Lockstep Coordination Engine across 3 AI workloads."""

import pytest

from comatrix_contracts import (
    ClusterTopologySpec,
    FabricCoordinationGenome,
    PhysicsEnvelopeSpec,
    WorkloadPattern,
)
from comatrix_engine import ClusterFabricSimulator


@pytest.mark.parametrize(
    "workload",
    [
        WorkloadPattern.ALLREDUCE_RING_TREE,
        WorkloadPattern.MOE_ALL_TO_ALL,
        WorkloadPattern.DISAGGREGATED_KV_CACHE,
    ],
)
def test_deterministic_coordination_beats_uncoordinated_ecmp(workload: WorkloadPattern) -> None:
    genome = FabricCoordinationGenome(
        genome_id=f"test-{workload.value}",
        workload=workload,
        topology=ClusterTopologySpec(racks=8, gpus_per_rack=8),
        physics=PhysicsEnvelopeSpec(),
    )
    outcome, schedule = ClusterFabricSimulator().run_comparison(genome)

    assert len(schedule) == 64 * 4
    assert outcome.comatrix_bytes_delivered == outcome.baseline_bytes_delivered
    assert outcome.comatrix_barrier_us < outcome.baseline_barrier_us
    assert outcome.comatrix_p99_latency_us < outcome.baseline_p99_latency_us
    assert outcome.comatrix_max_queue_depth <= outcome.baseline_max_queue_depth
    assert outcome.training_time_reduction_pct > 0.0
    assert outcome.inference_tokens_per_sec_gain_pct > 0.0
    assert outcome.evidence_label == "Simulated"
    assert outcome.eligible_for_measured is False
