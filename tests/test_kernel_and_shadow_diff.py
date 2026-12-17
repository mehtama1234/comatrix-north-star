"""ADR-0007 verification: AuditLedger hash chain, HitlQueue 409 guards, ShadowDiff & ReleaseEvalGate."""

import pytest

from comatrix_contracts import (
    ClusterTopologySpec,
    FabricCoordinationGenome,
    PhysicsEnvelopeSpec,
    WorkloadPattern,
)
from comatrix_kernel import (
    AuditLedger,
    ExperimentDAGStore,
    HaltConflictError,
    HitlQueue,
    ReleaseEvalGate,
    ShadowDiffEngine,
)
from comatrix_physics import FourTierVerificationPyramid


def test_audit_ledger_hitl_409_and_release_gate() -> None:
    ledger = AuditLedger()
    hitl = HitlQueue(ledger)

    # Trigger halt -> cutover must fail closed with 409
    hitl.trigger_halt("sre-bot", "rack_pdn_telemetry_anomaly")
    with pytest.raises(HaltConflictError):
        hitl.submit_cutover("req-1", "a" * 64, "pod-01")

    # Unauthorized role cannot clear halt
    with pytest.raises(PermissionError):
        hitl.clear_halt("intern", "viewer", "trying")

    # Authorized role clears halt and approves cutover
    hitl.clear_halt("lead-sre", "infra_admin", "pdn_verified_nominal")
    item = hitl.submit_cutover("req-1", "a" * 64, "pod-01")
    assert item["status"] == "pending"
    approved = hitl.approve_cutover("req-1", "vp-infra", "fabric_approver")
    assert approved["status"] == "approved"
    assert ledger.verify_chain() is True

    # Shadow diff + ReleaseEvalGate + ExperimentDAGStore
    genome = FabricCoordinationGenome(
        genome_id="kernel-e2e",
        workload=WorkloadPattern.ALLREDUCE_RING_TREE,
        topology=ClusterTopologySpec(),
        physics=PhysicsEnvelopeSpec(),
    )
    ver = FourTierVerificationPyramid().run(genome)
    shadow = ShadowDiffEngine().evaluate(ver["outcome"])
    assert shadow["parity_passed"] is True

    gate = ReleaseEvalGate()
    hold_verdict = gate.certify(
        genome_sha256=genome.genome_sha256(),
        shadow_report=shadow,
        critic_passed=True,
        physics_passed=True,
        hitl_approved=False,
    )
    assert hold_verdict.verdict == "hold"
    assert hold_verdict.physical_execution_authorized is False

    promote_verdict = gate.certify(
        genome_sha256=genome.genome_sha256(),
        shadow_report=shadow,
        critic_passed=True,
        physics_passed=True,
        hitl_approved=True,
    )
    assert promote_verdict.verdict == "promote"
    assert promote_verdict.physical_execution_authorized is True

    dag = ExperimentDAGStore(":memory:")
    dag.record(
        genome_sha256=genome.genome_sha256(),
        genome_id=genome.genome_id,
        workload=genome.workload.value,
        status=promote_verdict.verdict,
        evidence_label="Simulated",
        receipt=ver["eval_receipt"].to_dict(),
    )
    assert len(dag.list_nodes()) == 1
    dag.close()
