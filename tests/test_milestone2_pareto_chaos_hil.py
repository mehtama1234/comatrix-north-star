"""ADR-0009 verification: Bit-exact C99/SV parity, trace ingest, Pareto optimizer, Tier-D chaos & HIL airlock."""

import json
from pathlib import Path

from comatrix_contracts import (
    ClusterTopologySpec,
    FabricCoordinationGenome,
    PhysicsEnvelopeSpec,
    WorkloadPattern,
    sha256_canonical,
)
from comatrix_contracts.airlock import sign_airlock_receipt
from comatrix_engine import DeterministicCoordinator, load_collective_trace
from comatrix_kernel import ExperimentDAGStore
from comatrix_physics import ParetoCoOptimizer, TierDChaosSuite
from comatrix_portal import TwoRoomPortalApp
from comatrix_silicon import ingest_hil_capture, verify_hardware_bit_exact_parity

REPO_ROOT = Path(__file__).resolve().parent.parent


def test_bit_exact_python_c99_sv_parity() -> None:
    genome = FabricCoordinationGenome(
        genome_id="parity-check",
        workload=WorkloadPattern.ALLREDUCE_RING_TREE,
        topology=ClusterTopologySpec(racks=4, gpus_per_rack=8),
        physics=PhysicsEnvelopeSpec(),
    )
    schedule = DeterministicCoordinator().compile_schedule(genome)
    parity = verify_hardware_bit_exact_parity(genome, schedule)
    assert parity["bit_exact_parity"] is True
    assert parity["max_drift_ns"] == 0
    assert parity["slots_checked"] == len(schedule)
    assert parity["eligible_for_measured"] is False


def test_collective_trace_ingestion_heterogeneous_nixl() -> None:
    sample = REPO_ROOT / "examples" / "sample_nccl_nixl_trace.json"
    res = load_collective_trace(sample)
    assert len(res["trace_sha256"]) == 64
    assert res["effective_bottleneck_gbps"] == 400.0
    assert res["outcome"].inference_tokens_per_sec_gain_pct > 25.0


def test_autonomous_pareto_co_optimizer_and_dag_persistence() -> None:
    dag = ExperimentDAGStore(":memory:")
    report = ParetoCoOptimizer(dag).optimize(workload=WorkloadPattern.ALLREDUCE_RING_TREE)
    assert report["evaluated_count"] == 7
    assert report["rejected_count"] >= 1  # Unstaggered naive burst auto-rejected by critic
    assert report["frontier_count"] >= 1
    assert report["recommended"] is not None
    assert report["recommended"]["pdn_droop_pct"] <= 5.0
    assert len(dag.list_nodes()) == 7
    dag.close()


def test_tier_d_chaos_suite_and_ptp_409_halt() -> None:
    report = TierDChaosSuite().run_all()
    assert report["scenarios_run"] == 4
    assert report["all_resilient"] is True
    assert report["hitl_halt_verified"] is True
    assert report["ledger_valid"] is True


def test_hil_capture_airlock_pass_and_fail_closed() -> None:
    secret = "hil-rack-secret"
    counters = {"pfc_pause_frames": 0, "ecn_marked_packets": 12, "cnp_frames": 0}
    sw_sha = sha256_canonical(counters)
    wl_sha = "d" * 64
    g_sha = "e" * 64

    sig = sign_airlock_receipt(
        cluster_id="b200-nvl72-lab-01",
        nic_serials=("BF3-101", "BF3-102"),
        switch_telemetry_sha256=sw_sha,
        ptp_sync_offset_ns=38.0,
        workload_trace_sha256=wl_sha,
        operator_id="hil-lead",
        genome_sha256=g_sha,
        hmac_secret=secret,
    )
    good = ingest_hil_capture(
        {
            "cluster_id": "b200-nvl72-lab-01",
            "nic_serials": ["BF3-101", "BF3-102"],
            "switch_counters": counters,
            "ptp_sync_offset_ns": 38.0,
            "workload_trace_sha256": wl_sha,
            "operator_id": "hil-lead",
            "operator_signature_hmac": sig,
            "genome_sha256": g_sha,
        },
        hmac_secret=secret,
    )
    assert good["airlock_passed"] is True
    assert good["promotion"]["evidence_label"] == "Measured"
    assert good["rdma_health"]["zero_pfc_storm"] is True

    # Drift > 250ns must fail closed
    bad = ingest_hil_capture(
        {
            "cluster_id": "b200-nvl72-lab-01",
            "nic_serials": ["BF3-101"],
            "switch_counters": counters,
            "ptp_sync_offset_ns": 480.0,
            "workload_trace_sha256": wl_sha,
            "operator_id": "hil-lead",
            "operator_signature_hmac": sig,
            "genome_sha256": g_sha,
        },
        hmac_secret=secret,
    )
    assert bad["airlock_passed"] is False
    assert bad["eligible_for_measured"] is False
    assert len(bad["rejection_reasons"]) >= 1


def test_portal_milestone2_endpoints() -> None:
    app = TwoRoomPortalApp(nda_token="m2-secret")

    st, _, body = app.handle_request("GET", "/api/pareto")
    assert st == 200
    assert json.loads(body)["frontier_count"] >= 1

    st, _, body = app.handle_request("GET", "/api/chaos")
    assert st == 200
    assert json.loads(body)["all_resilient"] is True

    st, _, body = app.handle_request("GET", "/api/scale-sweep")
    assert st == 200
    scale = json.loads(body)
    assert len(scale["points"]) == 5
    assert scale["points"][-1]["num_gpus"] == 1024
    assert scale["points"][-1]["comatrix_barrier_us"] < scale["points"][-1]["baseline_barrier_us"]
    assert scale["eligible_for_measured"] is False

    # Deployment kit & OpenAPI 3.1.0 contract presence (ADR-0010)
    assert (REPO_ROOT / "Dockerfile").exists()
    assert (REPO_ROOT / "render.yaml").exists()
    openapi = json.loads((REPO_ROOT / "docs" / "openapi.json").read_text(encoding="utf-8"))
    assert openapi["openapi"] == "3.1.0"
    assert "/api/scale-sweep" in openapi["paths"]

    st, hdrs, body = app.handle_request(
        "POST",
        "/api/nda/trace-replay",
        headers={"Authorization": "Bearer m2-secret"},
        body=json.dumps(
            {
                "trace_id": "nda-test",
                "collective_op": "nixl_disaggregated_kv_cache",
                "racks": 4,
                "gpus_per_rack": 8,
                "link_bandwidths_gbps": [400, 800],
            }
        ).encode("utf-8"),
    )
    assert st == 200
    assert hdrs["X-Robots-Tag"] == "noindex, nofollow"
    assert json.loads(body)["effective_bottleneck_gbps"] == 400.0


def test_prometheus_metrics_and_workloads_matrix() -> None:
    app = TwoRoomPortalApp()

    st, hdrs, metrics_body = app.handle_request("GET", "/metrics")
    assert st == 200
    assert "text/plain" in hdrs["Content-Type"]
    text = metrics_body.decode("utf-8")
    assert "comatrix_barrier_us" in text
    assert "comatrix_pdn_droop_pct" in text
    assert "comatrix_audit_ledger_valid 1" in text
    assert "comatrix_physical_execution_authorized 0" in text

    st, _, wl_body = app.handle_request("GET", "/api/workloads")
    assert st == 200
    data = json.loads(wl_body)
    assert len(data["workloads"]) == 3
    assert all(w["critic_passed"] is True for w in data["workloads"])
    assert data["eligible_for_measured"] is False
