"""ADR-0001 & ADR-0005 verification: contracts, genome hashing & fail-closed Measured Airlock."""

import pytest

from comatrix_contracts import (
    AirlockRejectionError,
    ClusterTopologySpec,
    EvidenceLabel,
    FabricCoordinationGenome,
    MeasuredAirlockReceipt,
    PhysicsEnvelopeSpec,
    WorkloadPattern,
    promote_measured,
)
from comatrix_contracts.airlock import sign_airlock_receipt


def test_genome_deterministic_hash_and_epistemic_lock() -> None:
    g1 = FabricCoordinationGenome(
        genome_id="g1",
        workload=WorkloadPattern.ALLREDUCE_RING_TREE,
        topology=ClusterTopologySpec(),
        physics=PhysicsEnvelopeSpec(),
    )
    g2 = FabricCoordinationGenome(
        genome_id="g1",
        workload=WorkloadPattern.ALLREDUCE_RING_TREE,
        topology=ClusterTopologySpec(),
        physics=PhysicsEnvelopeSpec(),
    )
    assert g1.genome_sha256() == g2.genome_sha256()
    assert not g1.eligible_for_measured
    assert not g1.physical_execution_authorized

    with pytest.raises(ValueError, match="epistemic"):
        FabricCoordinationGenome(
            genome_id="bad",
            workload=WorkloadPattern.ALLREDUCE_RING_TREE,
            topology=ClusterTopologySpec(),
            physics=PhysicsEnvelopeSpec(),
            evidence_label=EvidenceLabel.MEASURED,
            eligible_for_measured=False,
        )


def test_six_mark_measured_airlock_fail_closed_and_pass() -> None:
    secret = "test-cluster-hmac-secret"
    g_hash = "a" * 64
    sw_hash = "b" * 64
    wl_hash = "c" * 64

    sig = sign_airlock_receipt(
        cluster_id="h100-pod-west-01",
        nic_serials=("CX7-001", "CX7-002"),
        switch_telemetry_sha256=sw_hash,
        ptp_sync_offset_ns=42.5,
        workload_trace_sha256=wl_hash,
        operator_id="eng-lead-1",
        genome_sha256=g_hash,
        hmac_secret=secret,
    )
    good = MeasuredAirlockReceipt(
        cluster_id="h100-pod-west-01",
        nic_serials=("CX7-001", "CX7-002"),
        switch_telemetry_sha256=sw_hash,
        ptp_sync_offset_ns=42.5,
        workload_trace_sha256=wl_hash,
        operator_id="eng-lead-1",
        operator_signature_hmac=sig,
        genome_sha256=g_hash,
    )
    promoted = promote_measured(good, hmac_secret=secret)
    assert promoted["promoted"] is True
    assert promoted["evidence_label"] == "Measured"
    assert promoted["eligible_for_measured"] is True

    # Bad PTP offset (>250ns) must fail closed
    bad_ptp = MeasuredAirlockReceipt(
        cluster_id="h100-pod-west-01",
        nic_serials=("CX7-001",),
        switch_telemetry_sha256=sw_hash,
        ptp_sync_offset_ns=999.0,
        workload_trace_sha256=wl_hash,
        operator_id="eng-lead-1",
        operator_signature_hmac=sig,
        genome_sha256=g_hash,
    )
    with pytest.raises(AirlockRejectionError):
        promote_measured(bad_ptp, hmac_secret=secret)
