"""ADR-0015 verification: Horizon C v4.0.0 (4-Specialist Canary Cutover, 800V Grid/BESS & Executive Data Room)."""

import json
from pathlib import Path
import sys
import zipfile

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "cli"))

from comatrix_cli import cmd_data_room  # noqa: E402
from comatrix_contracts import (  # noqa: E402
    ClusterTopologySpec,
    FabricCoordinationGenome,
    PhysicsEnvelopeSpec,
    WorkloadPattern,
)
from comatrix_kernel import (  # noqa: E402
    AuditLedger,
    HitlQueue,
    ProductionCutoverOrchestrator,
    REQUIRED_SPECIALISTS,
)
from comatrix_physics import GridBessCoOrchestrator  # noqa: E402
from comatrix_portal import TwoRoomPortalApp  # noqa: E402
from comatrix_silicon import export_executive_data_room  # noqa: E402


def _genome() -> FabricCoordinationGenome:
    return FabricCoordinationGenome(
        genome_id="horizon-c-v4",
        workload=WorkloadPattern.ALLREDUCE_RING_TREE,
        topology=ClusterTopologySpec(racks=8, gpus_per_rack=8),
        physics=PhysicsEnvelopeSpec(phase_stagger_groups=4, phase_stagger_step_us=20.0),
    )


def test_grid_bess_800v_600kw_supercap_capex_avoided() -> None:
    report = GridBessCoOrchestrator().evaluate(_genome(), num_racks=160, rack_kw=600.0)
    assert report["total_pod_mw"] == 96.0
    assert report["supercap_capex_avoided_usd"] > 5_000_000.0
    assert report["ferc_2222_vpp_annual_revenue_usd"] > 0.0
    assert report["sub_minute_curtailment_sla_met"] is True
    assert report["eligible_for_measured"] is False


def test_production_cutover_4_specialist_quorum_and_canary_progression() -> None:
    ledger = AuditLedger()
    hitl = HitlQueue(ledger)
    orch = ProductionCutoverOrchestrator(ledger, hitl)

    orch.register_pod("pod-01", _genome().genome_sha256())
    # Must fail closed before 4 specialists stamp
    with pytest.raises(PermissionError):
        orch.advance_stage("pod-01", shadow_parity_passed=True, critic_passed=True)

    for disc in sorted(REQUIRED_SPECIALISTS):
        orch.record_specialist_stamp("pod-01", disc, f"lead-{disc}")

    s1 = orch.advance_stage("pod-01", shadow_parity_passed=True, critic_passed=True)
    assert s1["stage"] == "CANARY_10PCT"
    assert s1["physical_execution_authorized"] is True
    s2 = orch.advance_stage("pod-01", shadow_parity_passed=True, critic_passed=True)
    assert s2["stage"] == "CANARY_50PCT"
    s3 = orch.advance_stage("pod-01", shadow_parity_passed=True, critic_passed=True)
    assert s3["stage"] == "ACTIVE_PACED"
    assert ledger.verify_chain() is True


def test_production_cutover_auto_rollback_on_ptp_drift() -> None:
    ledger = AuditLedger()
    hitl = HitlQueue(ledger)
    orch = ProductionCutoverOrchestrator(ledger, hitl)
    orch.register_pod("pod-02", _genome().genome_sha256())
    for disc in sorted(REQUIRED_SPECIALISTS):
        orch.record_specialist_stamp("pod-02", disc, "signer")
    orch.advance_stage("pod-02", shadow_parity_passed=True, critic_passed=True)

    # Inject PTP drift > 250ns -> automatic rollback to SHADOW_ONLY + HITL 409 halt
    rolled = orch.advance_stage("pod-02", shadow_parity_passed=True, critic_passed=True, ptp_offset_ns=380.0)
    assert rolled["stage"] == "SHADOW_ONLY"
    assert rolled["physical_execution_authorized"] is False
    assert hitl.is_halted is True


def test_executive_foundry_data_room_hmac_zip(tmp_path: Path) -> None:
    zpath = tmp_path / "comatrix_v4_data_room.zip"
    summary = export_executive_data_room(_genome(), zpath)
    assert zpath.exists()
    assert summary["file_count"] >= 16
    assert len(summary["manifest_hmac_sha256"]) == 64
    assert summary["eligible_for_measured"] is False

    with zipfile.ZipFile(zpath, "r") as zf:
        names = set(zf.namelist())
        assert "MANIFEST.json" in names
        assert "executive/grid_bess_800v_finops.json" in names
        assert "silicon/comatrix_supernic_top.sv" in names
        assert "foundry/openlane/config.json" in names
        assert "spice/comatrix_pdn_transient.sp" in names


def test_portal_v4_grid_bess_and_cutover_quorum_endpoints() -> None:
    app = TwoRoomPortalApp(nda_token="v4-nda")

    st, _, body = app.handle_request("GET", "/api/grid-bess")
    assert st == 200
    assert json.loads(body)["total_pod_mw"] == 96.0

    # Incomplete quorum must return 409 Conflict
    st, _, _ = app.handle_request(
        "POST",
        "/api/nda/cutover-quorum",
        headers={"Authorization": "Bearer v4-nda"},
        body=json.dumps({"pod_id": "pod-nda", "stamps": {"cluster_ops_lead": "alice"}, "advance": True}).encode("utf-8"),
    )
    assert st == 409

    # Complete 4-specialist quorum advances to CANARY_10PCT
    full_stamps = {disc: f"lead-{disc}" for disc in REQUIRED_SPECIALISTS}
    st, hdrs, body = app.handle_request(
        "POST",
        "/api/nda/cutover-quorum",
        headers={"Authorization": "Bearer v4-nda"},
        body=json.dumps({"pod_id": "pod-nda", "stamps": full_stamps, "advance": True}).encode("utf-8"),
    )
    assert st == 200
    assert hdrs["X-Robots-Tag"] == "noindex, nofollow"
    assert json.loads(body)["stage"] == "CANARY_10PCT"


def test_cli_data_room_e2e(tmp_path: Path) -> None:
    out_zip = tmp_path / "cli_room.zip"
    assert cmd_data_room(str(out_zip)) == 0
    assert out_zip.exists()
