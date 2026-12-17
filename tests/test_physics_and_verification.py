"""ADR-0003 & ADR-0004 verification: Sense-to-Silicon physics guard, 4-tier pyramid & 7-attack critic."""

from comatrix_contracts import (
    ClusterTopologySpec,
    FabricCoordinationGenome,
    PhysicsEnvelopeSpec,
    WorkloadPattern,
)
from comatrix_physics import FourTierVerificationPyramid


def test_four_tier_verification_and_staggered_pdn_safety() -> None:
    genome = FabricCoordinationGenome(
        genome_id="safe-staggered",
        workload=WorkloadPattern.MOE_ALL_TO_ALL,
        topology=ClusterTopologySpec(racks=8, gpus_per_rack=8),
        physics=PhysicsEnvelopeSpec(phase_stagger_groups=4, phase_stagger_step_us=20.0),
    )
    res = FourTierVerificationPyramid().run(genome)
    assert res["overall_passed"] is True
    assert res["critic"]["critic_passed"] is True
    assert res["critic"]["attacks_run"] == 12
    assert res["physics"]["staggered_pdn_droop_pct"] < res["physics"]["naive_lockstep_droop_pct"]
    assert res["physics"]["pdn_safe"] is True
    assert res["physics"]["thermal_safe"] is True
    assert res["finops"]["equivalent_gpu_capex_avoided_usd"] > 0.0
    assert len(res["eval_receipt"].receipt_sha256) == 64


def test_adversarial_critic_blocks_unstaggered_pdn_droop_and_unauthorized_cutover() -> None:
    # Unstaggered high-inductance rack violates PDN droop + unauthorized physical execution
    unsafe = FabricCoordinationGenome(
        genome_id="unsafe-burst",
        workload=WorkloadPattern.ALLREDUCE_RING_TREE,
        topology=ClusterTopologySpec(racks=8, gpus_per_rack=8),
        physics=PhysicsEnvelopeSpec(
            pdn_inductance_nh=45.0,
            phase_stagger_groups=1,
            phase_stagger_step_us=0.0,
            max_pdn_droop_pct=2.0,
        ),
        physical_execution_authorized=True,
    )
    res = FourTierVerificationPyramid().run(unsafe)
    assert res["overall_passed"] is False
    assert "A4_pdn_di_dt_droop_guard" in res["critic"]["failed_attacks"]
    assert "A7_shadow_default_no_unauthorized_cutover" in res["critic"]["failed_attacks"]
