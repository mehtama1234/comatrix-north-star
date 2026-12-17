"""Horizon B (v3.0.0): Executable ngspice 48V/800V PDN Netlist & RLC Transient Waveform Solver (Layer 3)."""

from __future__ import annotations

from typing import Any

from comatrix_contracts import EvidenceLabel, FabricCoordinationGenome


def emit_ngspice_pdn_netlist(genome: FabricCoordinationGenome) -> str:
    """Emit executable ngspice batch netlist comparing Naive Lockstep vs Staggered 48V/800V PDN transient."""
    phys = genome.physics
    v_nom = phys.nominal_bus_voltage_v
    delta_i = (phys.rack_tdp_kw * 1000.0 * 0.70) / v_nom
    l_nh = phys.pdn_inductance_nh
    r_mohm = phys.pdn_resistance_mohm
    stagger_total_us = 15.0 + max(0, phys.phase_stagger_groups - 1) * phys.phase_stagger_step_us

    return f"""* CoMatrix North Star — Coupled 48V/800V Rack PDN Transient Netlist (ngspice)
* Genome SHA-256: {genome.genome_sha256()}
* Evidence Label: Simulated (eligible_for_measured = false)

* Circuit 1: Naive Lockstep (15 us simultaneous GEMM current ramp)
Vbus_n vsrc_n 0 DC {v_nom:.3f}
Lpdn_n vsrc_n vmid_n {l_nh:.3f}n
Rpdn_n vmid_n vload_n {r_mohm:.4f}m
Cdec_n vload_n 0 4700u IC={v_nom:.3f}
Iload_n vload_n 0 PWL(0u 0 10u 0 25u {delta_i:.2f} 120u {delta_i:.2f} 135u 0)

* Circuit 2: CoMatrix Phase-Staggered ({phys.phase_stagger_groups} groups x {phys.phase_stagger_step_us:.1f} us)
Vbus_s vsrc_s 0 DC {v_nom:.3f}
Lpdn_s vsrc_s vmid_s {l_nh:.3f}n
Rpdn_s vmid_s vload_s {r_mohm:.4f}m
Cdec_s vload_s 0 4700u IC={v_nom:.3f}
Iload_s vload_s 0 PWL(0u 0 10u 0 {10.0 + stagger_total_us:.1f}u {delta_i:.2f} 145u {delta_i:.2f} 160u 0)

.tran 0.5u 160u uic
.control
run
meas tran vmin_naive MIN v(vload_n)
meas tran vmin_stagger MIN v(vload_s)
echo "COMATRIX_SPICE_COMPLETE"
quit
.endc
.end
"""


def simulate_pdn_transient_waveform(genome: FabricCoordinationGenome) -> dict[str, Any]:
    """Deterministic microsecond RLC PDN transient solver (0..160 us) for Naive vs Staggered rack surges."""
    phys = genome.physics
    v_nom = phys.nominal_bus_voltage_v
    delta_i = (phys.rack_tdp_kw * 1000.0 * 0.70) / v_nom
    l_h = phys.pdn_inductance_nh * 1e-9
    r_ohm = phys.pdn_resistance_mohm * 1e-3
    # Rack busbar decoupling capacitance (scaled for 48V vs 800V DC)
    c_f = 4.7e-3 if v_nom <= 100.0 else 0.8e-3

    def _run_rlc(ramp_us: float, effective_step_scale: float) -> tuple[list[float], float]:
        dt = 0.5e-6  # 0.5 us step
        steps = 320  # 160 us total
        v_c = v_nom
        i_l = 0.0
        samples: list[float] = []
        v_min = v_nom

        for k in range(steps + 1):
            t_us = k * 0.5
            if t_us < 10.0:
                i_load = 0.0
            elif t_us < 10.0 + ramp_us:
                i_load = delta_i * effective_step_scale * ((t_us - 10.0) / max(ramp_us, 1.0))
            elif t_us < 130.0:
                i_load = delta_i * effective_step_scale
            elif t_us < 145.0:
                i_load = delta_i * effective_step_scale * (1.0 - (t_us - 130.0) / 15.0)
            else:
                i_load = 0.0

            # Semi-implicit Euler RLC integration
            di_dt = (v_nom - v_c - r_ohm * i_l) / max(l_h, 1e-12)
            i_l += di_dt * dt
            dv_dt = (i_l - i_load) / c_f
            v_c += dv_dt * dt

            # Add immediate inductive di/dt transient voltage dip during active ramp
            if 10.0 <= t_us <= 10.0 + ramp_us:
                ramp_rate_a_s = (delta_i * effective_step_scale) / max(ramp_us * 1e-6, 1e-9)
                v_inst = v_c - l_h * ramp_rate_a_s - r_ohm * i_load
            else:
                v_inst = v_c

            if v_inst < v_min:
                v_min = v_inst
            if k % 4 == 0:  # Every 2 us (81 clean points for UI chart)
                samples.append(round(v_inst, 4))
        return samples, v_min

    stagger_ramp_us = 15.0 + max(0, phys.phase_stagger_groups - 1) * phys.phase_stagger_step_us
    naive_v, naive_min = _run_rlc(15.0, 1.0)
    stag_v, stag_min = _run_rlc(stagger_ramp_us, 1.0 / max(1, phys.phase_stagger_groups))

    time_us = [round(i * 2.0, 1) for i in range(len(naive_v))]
    naive_droop_pct = ((v_nom - naive_min) / v_nom) * 100.0
    stag_droop_pct = ((v_nom - stag_min) / v_nom) * 100.0
    safe_floor_v = round(v_nom * (1.0 - phys.max_pdn_droop_pct / 100.0), 3)

    return {
        "nominal_bus_voltage_v": v_nom,
        "safe_floor_v": safe_floor_v,
        "max_pdn_droop_pct": phys.max_pdn_droop_pct,
        "time_us": time_us,
        "naive_voltage_v": naive_v,
        "staggered_voltage_v": stag_v,
        "naive_min_v": round(naive_min, 3),
        "staggered_min_v": round(stag_min, 3),
        "naive_droop_pct": round(naive_droop_pct, 3),
        "staggered_droop_pct": round(stag_droop_pct, 3),
        "staggered_safe": stag_droop_pct <= phys.max_pdn_droop_pct,
        "evidence_label": EvidenceLabel.SIMULATED.value,
        "eligible_for_measured": False,
    }
