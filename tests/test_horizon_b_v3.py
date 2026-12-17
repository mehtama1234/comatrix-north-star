"""ADR-0013 & ADR-0014 verification: Horizon B v3.0.0 (SuperNIC Top, OpenLane 2, SPICE PDN & Linux HIL Collector)."""

import json
from pathlib import Path
import sys

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "scripts"))
sys.path.insert(0, str(REPO_ROOT / "cli"))

from comatrix_cli import cmd_tapeout_pack  # noqa: E402
from comatrix_contracts import (  # noqa: E402
    ClusterTopologySpec,
    FabricCoordinationGenome,
    PhysicsEnvelopeSpec,
    WorkloadPattern,
)
from comatrix_physics import emit_ngspice_pdn_netlist, simulate_pdn_transient_waveform  # noqa: E402
from comatrix_portal import TwoRoomPortalApp  # noqa: E402
from comatrix_silicon import emit_supernic_tapeout_pack, ingest_hil_capture  # noqa: E402
from hil_collect_linux import collect_hil_capture  # noqa: E402


def _default_genome() -> FabricCoordinationGenome:
    return FabricCoordinationGenome(
        genome_id="horizon-b-test",
        workload=WorkloadPattern.ALLREDUCE_RING_TREE,
        topology=ClusterTopologySpec(racks=8, gpus_per_rack=8),
        physics=PhysicsEnvelopeSpec(),
    )


def test_supernic_tapeout_pack_rtl_csr_openlane_sby(tmp_path: Path) -> None:
    genome = _default_genome()
    files = emit_supernic_tapeout_pack(genome, tmp_path)
    expected = {
        "comatrix_supernic_top.sv",
        "comatrix_supernic_top_tb.sv",
        "csr_map.json",
        "floorplan.json",
        "openlane/config.json",
        "openlane/comatrix_supernic_top.sdc",
        "formal/comatrix_slot_pacer.sby",
    }
    assert expected.issubset(set(files.keys()))

    sv = Path(files["comatrix_supernic_top.sv"]).read_text(encoding="utf-8")
    assert "reg_shadow_only      <= 1'b1" in sv
    assert "ptp_halt_latched <= 1'b1" in sv

    ol = json.loads(Path(files["openlane/config.json"]).read_text(encoding="utf-8"))
    assert ol["PDK"] == "ihp-sg13g2"
    assert ol["CLOCK_PERIOD"] == 1.333
    assert ol["META_ELIGIBLE_FOR_MEASURED"] is False


def test_ngspice_pdn_netlist_and_rlc_transient_waveform() -> None:
    genome = _default_genome()
    netlist = emit_ngspice_pdn_netlist(genome)
    assert "Vbus_n" in netlist and "Vbus_s" in netlist
    assert ".tran 0.5u 160u uic" in netlist

    wf = simulate_pdn_transient_waveform(genome)
    assert len(wf["time_us"]) == len(wf["naive_voltage_v"]) == len(wf["staggered_voltage_v"])
    assert wf["staggered_droop_pct"] < wf["naive_droop_pct"]
    assert wf["staggered_safe"] is True
    assert wf["eligible_for_measured"] is False


def test_rlc_800v_dc_600kw_transient_safety() -> None:
    g800 = FabricCoordinationGenome(
        genome_id="vr-800v",
        workload=WorkloadPattern.DISAGGREGATED_KV_CACHE,
        topology=ClusterTopologySpec(racks=8, gpus_per_rack=8, link_bandwidth_gbps=800.0),
        physics=PhysicsEnvelopeSpec(
            rack_tdp_kw=600.0,
            nominal_bus_voltage_v=800.0,
            pdn_inductance_nh=28.0,
            pdn_resistance_mohm=1.2,
            phase_stagger_groups=8,
            phase_stagger_step_us=25.0,
        ),
    )
    wf = simulate_pdn_transient_waveform(g800)
    assert wf["nominal_bus_voltage_v"] == 800.0
    assert wf["staggered_safe"] is True
    assert wf["staggered_droop_pct"] < 1.0


def test_linux_hil_collector_emulated_dry_run_fail_closed() -> None:
    cap = collect_hil_capture(
        cluster_id="lab-pod-01",
        iface="eth0",
        nic_serials=["BF3-001"],
        workload_trace_sha256="a" * 64,
        genome_sha256="b" * 64,
        operator_id="hil-op",
        hmac_secret="test-secret",
        dry_run_emulated=True,
    )
    assert cap["capture_mode"] == "Emulated"
    assert cap["eligible_for_measured"] is False
    # Emulated capture has no operator signature -> airlock MUST reject fail-closed
    res = ingest_hil_capture(cap, hmac_secret="test-secret")
    assert res["airlock_passed"] is False


def test_portal_v3_floorplan_and_spice_endpoints() -> None:
    app = TwoRoomPortalApp()

    st, _, body = app.handle_request("GET", "/api/silicon-floorplan")
    assert st == 200
    fp = json.loads(body)
    assert len(fp["macros"]) == 5
    assert len(fp["csr_map"]["registers"]) == 6
    assert fp["eligible_for_measured"] is False

    st, _, body = app.handle_request("GET", "/api/spice-waveform")
    assert st == 200
    wf = json.loads(body)
    assert wf["staggered_safe"] is True
    assert wf["staggered_min_v"] > wf["naive_min_v"]


def test_cli_tapeout_pack_e2e(tmp_path: Path) -> None:
    rc = cmd_tapeout_pack(str(tmp_path))
    assert rc == 0
    assert (tmp_path / "comatrix_supernic_top.sv").exists()
    assert (tmp_path / "spice" / "comatrix_pdn_transient.sp").exists()
    assert (tmp_path / "openlane" / "config.json").exists()


def test_ci_workflow_runs_real_eda_and_ngspice() -> None:
    ci = (REPO_ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    for tool in ("gcc", "iverilog", "yosys", "ngspice"):
        assert tool in ci
