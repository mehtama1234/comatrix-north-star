"""ADR-0026 verification: Horizons N -> Z (v15.0 -> v27.0) full 26-horizon A->Z Planetary Compute OS."""

import json
from pathlib import Path
import sys

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "cli"))

from comatrix_cli import cmd_horizons_n_to_z  # noqa: E402
from comatrix_contracts import (  # noqa: E402
    ClusterTopologySpec,
    FabricCoordinationGenome,
    PhysicsEnvelopeSpec,
    WorkloadPattern,
)
from comatrix_engine import (  # noqa: E402
    MultiModalEmbodiedEdgeFabric,
    PhotonicWaveguideNoC,
    SubseaOrbitalLaserMesh,
    ZeroCopyStorageMemoryFabric,
)
from comatrix_physics import (  # noqa: E402
    AnalogCimHybridCoPacer,
    CryoCmosInterconnectGuard,
    FormalVerificationProofFabric,
    QuantumClassicalQecFabric,
    SmrFusionBaseloadCoPlanner,
)
from comatrix_portal import TwoRoomPortalApp  # noqa: E402
from comatrix_silicon import (  # noqa: E402
    AutonomousComputeClearinghouse,
    CircularSiliconCarbonLedger,
    PlanetaryDeterministicComputeOS,
    SelfHealingSiliconFleet,
)


def _genome() -> FabricCoordinationGenome:
    return FabricCoordinationGenome(
        genome_id="planetary-az-v27",
        workload=WorkloadPattern.ALLREDUCE_RING_TREE,
        topology=ClusterTopologySpec(racks=8, gpus_per_rack=8),
        physics=PhysicsEnvelopeSpec(),
    )


def test_horizon_n_photonic_noc() -> None:
    r = PhotonicWaveguideNoC().evaluate()
    assert r["horizon"] == "N" and r["sub_10ns_target_met"] is True


def test_horizon_o_zero_copy_storage() -> None:
    r = ZeroCopyStorageMemoryFabric().evaluate()
    assert r["horizon"] == "O" and r["cpu_bounce_copies"] == 0 and r["zero_stall_checkpoint"] is True


def test_horizon_p_embodied_edge() -> None:
    r = MultiModalEmbodiedEdgeFabric().evaluate()
    assert r["horizon"] == "P" and r["hard_realtime_1ms_met"] is True


def test_horizon_q_orbital_laser_mesh() -> None:
    r = SubseaOrbitalLaserMesh().evaluate(distance_km=6000.0)
    assert r["horizon"] == "Q" and r["oisl_faster_than_subsea"] is True


def test_horizon_r_cryo_cmos() -> None:
    r = CryoCmosInterconnectGuard().evaluate()
    assert r["horizon"] == "R" and r["cryo_advantage_verified"] is True


def test_horizon_s_quantum_qec_fabric() -> None:
    r = QuantumClassicalQecFabric().evaluate()
    assert r["horizon"] == "S" and r["below_decoherence_threshold"] is True


def test_horizon_t_analog_cim_hybrid() -> None:
    r = AnalogCimHybridCoPacer().evaluate()
    assert r["horizon"] == "T" and r["sense_to_silicon_parity"] is True


def test_horizon_u_smr_baseload() -> None:
    r = SmrFusionBaseloadCoPlanner().evaluate()
    assert r["horizon"] == "U" and r["four_nines_firm_clean_met"] is True


def test_horizon_v_formal_proof_fabric() -> None:
    r = FormalVerificationProofFabric().evaluate()
    assert r["horizon"] == "V" and r["all_invariants_proved"] is True and r["theorems_proved"] == 5


def test_horizon_w_self_healing_silicon() -> None:
    r = SelfHealingSiliconFleet().evaluate()
    assert r["horizon"] == "W" and r["remapped_without_job_abort"] is True


def test_horizon_x_circular_carbon_ledger() -> None:
    r = CircularSiliconCarbonLedger().evaluate()
    assert r["horizon"] == "X" and r["circular_target_met"] is True


def test_horizon_y_compute_clearinghouse() -> None:
    r = AutonomousComputeClearinghouse().evaluate()
    assert r["horizon"] == "Y" and r["sla_settlement_automated"] is True


def test_horizon_z_planetary_az_meta_suite_and_epistemic_lock() -> None:
    rep = PlanetaryDeterministicComputeOS().run_n_to_z(_genome())
    assert rep["all_horizons_passed"] is True
    assert rep["horizons"]["Z"]["horizons_a_to_z_count"] == 26
    assert rep["horizons"]["Z"]["n_to_y_passed"] == 12
    for key, payload in rep["horizons"].items():
        assert payload["eligible_for_measured"] is False, f"Horizon {key} violated epistemic lock"
        assert payload["evidence_label"] != "Measured", f"Horizon {key} forged Measured label"


def test_portal_horizons_n_to_z_endpoint() -> None:
    app = TwoRoomPortalApp()
    st, _, body = app.handle_request("GET", "/api/horizons-n-to-z")
    assert st == 200
    assert json.loads(body)["all_horizons_passed"] is True


def test_cli_horizons_n_to_z_e2e() -> None:
    assert cmd_horizons_n_to_z() == 0
