"""ADR-0016 to ADR-0025 verification: Horizons D -> M (v5.0 -> v14.0) full planetary conformance suite."""

import json
from pathlib import Path
import sys

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "cli"))

from comatrix_cli import cmd_horizons_d_to_m  # noqa: E402
from comatrix_contracts import (  # noqa: E402
    ClusterTopologySpec,
    FabricCoordinationGenome,
    PhysicsEnvelopeSpec,
    WorkloadPattern,
)
from comatrix_engine import (  # noqa: E402
    ConstrainedSafeRLScheduler,
    CpoOcsCoScheduler,
    CxlPooledKvFabric,
    MetroOpticalRdmaEngine,
)
from comatrix_physics import (  # noqa: E402
    GpuSpvFinancializationEngine,
    GwUtilityCoDispatcher,
    SovereignIsolationGuard,
    ThermalReliabilityShaper,
)
from comatrix_portal import TwoRoomPortalApp  # noqa: E402
from comatrix_silicon import ComatrixBenchConformanceSuite, RecursiveSiliconEvolver  # noqa: E402


def _genome() -> FabricCoordinationGenome:
    return FabricCoordinationGenome(
        genome_id="planetary-v14",
        workload=WorkloadPattern.ALLREDUCE_RING_TREE,
        topology=ClusterTopologySpec(racks=8, gpus_per_rack=8),
        physics=PhysicsEnvelopeSpec(),
    )


def test_horizon_d_metro_optical_rdma() -> None:
    r = MetroOpticalRdmaEngine().evaluate(distance_km=50.0)
    assert r["horizon"] == "D"
    assert r["zero_bufferbloat"] is True
    assert r["comatrix_tail_us"] < r["ecmp_tail_us"]
    assert r["eligible_for_measured"] is False


def test_horizon_e_constrained_safe_rl() -> None:
    r = ConstrainedSafeRLScheduler().evaluate(episodes=200)
    assert r["horizon"] == "E"
    assert r["safety_violations"] == 0
    assert r["mfu_uplift_over_static_pct"] > 10.0


def test_horizon_f_cpo_ocs_coscheduler() -> None:
    r = CpoOcsCoScheduler().evaluate()
    assert r["horizon"] == "F"
    assert r["hop_reduction_pct"] >= 50.0
    assert r["optical_power_savings_pct"] >= 35.0


def test_horizon_g_cxl_pooled_kv_fabric() -> None:
    r = CxlPooledKvFabric().evaluate()
    assert r["horizon"] == "G"
    assert r["hbm_capex_reduction_pct"] >= 35.0
    assert r["ttft_sla_met"] is True


def test_horizon_h_thermal_reliability_shaper() -> None:
    r = ThermalReliabilityShaper().evaluate()
    assert r["horizon"] == "H"
    assert r["thermal_throttling_eliminated"] is True
    assert r["fleet_mtbf_gain_pct"] >= 25.0


def test_horizon_i_sovereign_isolation_guard() -> None:
    r = SovereignIsolationGuard().evaluate()
    assert r["horizon"] == "I"
    assert r["disjoint_slot_non_interference"] is True
    assert r["cross_tenant_timing_leakage_ns"] == 0.0
    assert len(r["pqc_control_envelope_sha3_512"]) == 128


def test_horizon_j_gw_utility_codispatcher() -> None:
    r = GwUtilityCoDispatcher().evaluate()
    assert r["horizon"] == "J"
    assert r["sub_500ms_iso_sla_met"] is True
    assert r["training_checkpoint_loss"] == 0


def test_horizon_k_recursive_silicon_evolver() -> None:
    r = RecursiveSiliconEvolver().evolve_next_gen(_genome())
    assert r["horizon"] == "K"
    assert r["recalibration_within_2pct"] is True
    assert r["gen2_venture_slug"] == "comatrix-coord-nic-gen2"
    assert r["gen2_spec"]["silicon"]["sram_mb"] == 32.0


def test_horizon_l_gpu_spv_financialization() -> None:
    r = GpuSpvFinancializationEngine().evaluate()
    assert r["horizon"] == "L"
    assert r["comatrix_dscr"] > r["baseline_dscr"]
    assert r["covenant_grade_uplift"] is True
    assert r["annual_interest_saved_usd"] > 0.0


def test_horizon_m_comatrixbench_conformance_suite() -> None:
    rep = ComatrixBenchConformanceSuite().run_all_horizons(_genome())
    assert rep["all_horizons_passed"] is True
    assert set(rep["horizons"].keys()) == {"D", "E", "F", "G", "H", "I", "J", "K", "L", "M"}
    assert rep["horizons"]["M"]["checks_passed"] == 9
    assert rep["eligible_for_measured"] is False


def test_portal_horizons_d_to_m_endpoint() -> None:
    app = TwoRoomPortalApp()
    st, _, body = app.handle_request("GET", "/api/horizons-d-to-m")
    assert st == 200
    data = json.loads(body)
    assert data["all_horizons_passed"] is True
    assert data["eligible_for_measured"] is False


def test_cli_horizons_d_to_m_e2e() -> None:
    assert cmd_horizons_d_to_m() == 0


def test_all_horizons_strict_epistemic_lock() -> None:
    rep = ComatrixBenchConformanceSuite().run_all_horizons(_genome())
    for key, payload in rep["horizons"].items():
        assert payload["eligible_for_measured"] is False, f"Horizon {key} violated epistemic lock"
        assert payload["evidence_label"] != "Measured", f"Horizon {key} forged Measured label"


def test_25_canonical_adrs_exist() -> None:
    adr_dir = REPO_ROOT / "docs" / "adr"
    adrs = sorted(adr_dir.glob("ADR-*.md"))
    assert len(adrs) == 25
