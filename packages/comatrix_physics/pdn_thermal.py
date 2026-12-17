"""Sense-to-Silicon di/dt PDN Droop, Rack Thermal Co-Pacing & GPU-SPV FinOps (Layer 3)."""

from __future__ import annotations

from typing import Any

from comatrix_contracts import CoordinationOutcome, EvidenceLabel, FabricCoordinationGenome


class SenseToSiliconPhysicsGuard:
    """Models rack-level di/dt voltage droop, thermal rise, and energy efficiency (ADR-0003)."""

    def evaluate(
        self, genome: FabricCoordinationGenome, outcome: CoordinationOutcome
    ) -> dict[str, Any]:
        phys = genome.physics
        # Idle-to-peak power swing per rack (70% dynamic step when GEMM resumes after barrier)
        delta_power_w = phys.rack_tdp_kw * 1000.0 * 0.70
        delta_i_a = delta_power_w / phys.nominal_bus_voltage_v

        # Naive lockstep ramp: all GPUs ramp in ~15 us simultaneously
        # Phase-staggered lockstep: divides simultaneous di/dt across phase_stagger_groups
        naive_ramp_us = 15.0
        staggered_ramp_us = naive_ramp_us + max(0, phys.phase_stagger_groups - 1) * phys.phase_stagger_step_us

        naive_di_dt_a_per_us = delta_i_a / naive_ramp_us
        staggered_di_dt_a_per_us = delta_i_a / staggered_ramp_us

        # ΔV = L * (dI/dt) + R * ΔI
        # L in nH * (A/us) = nH * 1e-9 * A * 1e6 / s = mV * 1e-3 V => L_nh * di_dt_a_per_us * 1e-3 V
        def _droop_pct(di_dt_a_us: float, effective_step_i: float) -> float:
            v_inductive = phys.pdn_inductance_nh * di_dt_a_us * 1e-3
            v_resistive = (phys.pdn_resistance_mohm * 1e-3) * effective_step_i
            return ((v_inductive + v_resistive) / phys.nominal_bus_voltage_v) * 100.0

        naive_droop_pct = _droop_pct(naive_di_dt_a_per_us, delta_i_a)
        effective_step_i = delta_i_a / max(1, phys.phase_stagger_groups)
        staggered_droop_pct = _droop_pct(staggered_di_dt_a_per_us, effective_step_i)

        # Thermal model: Tj = T_coolant + R_th * P_rack_active
        # Higher MFU slightly raises average power, but eliminates idle burn per completed step
        avg_rack_kw = phys.rack_tdp_kw * (0.45 + 0.55 * (outcome.comatrix_mfu_pct / 100.0))
        junction_temp_c = phys.ambient_coolant_c + phys.thermal_resistance_c_per_kw * avg_rack_kw

        # Energy per unit useful compute: idle GPUs still burn ~40% TDP while waiting on stragglers
        base_avg_kw = phys.rack_tdp_kw * (0.45 + 0.55 * (outcome.baseline_mfu_pct / 100.0))
        base_energy_per_work = base_avg_kw / max(outcome.baseline_mfu_pct, 1.0)
        comatrix_energy_per_work = avg_rack_kw / max(outcome.comatrix_mfu_pct, 1.0)
        energy_per_token_saved_pct = (1.0 - comatrix_energy_per_work / base_energy_per_work) * 100.0

        pdn_safe = staggered_droop_pct <= phys.max_pdn_droop_pct
        thermal_safe = junction_temp_c <= phys.max_junction_temp_c

        return {
            "naive_lockstep_di_dt_a_per_us": round(naive_di_dt_a_per_us, 2),
            "staggered_di_dt_a_per_us": round(staggered_di_dt_a_per_us, 2),
            "naive_lockstep_droop_pct": round(naive_droop_pct, 3),
            "staggered_pdn_droop_pct": round(staggered_droop_pct, 3),
            "max_pdn_droop_pct": phys.max_pdn_droop_pct,
            "pdn_safe": pdn_safe,
            "junction_temp_c": round(junction_temp_c, 2),
            "max_junction_temp_c": phys.max_junction_temp_c,
            "thermal_safe": thermal_safe,
            "energy_per_token_saved_pct": round(energy_per_token_saved_pct, 2),
            "physics_passed": pdn_safe and thermal_safe,
            "evidence_label": EvidenceLabel.MODELED_TARGET.value,
            "eligible_for_measured": False,
        }


class GpuSpvFinOpsModel:
    """Neocloud / GPU-SPV unit economics & IRR impact model (gpuspv-credit lineage)."""

    def evaluate(
        self,
        genome: FabricCoordinationGenome,
        outcome: CoordinationOutcome,
        *,
        gpu_capex_usd: float = 35_000.0,
        hourly_gpu_rental_usd: float = 3.20,
        annual_hours: float = 8_000.0,
    ) -> dict[str, Any]:
        num_gpus = genome.topology.num_gpus
        fleet_capex = num_gpus * gpu_capex_usd
        baseline_annual_rev = num_gpus * hourly_gpu_rental_usd * annual_hours
        effective_throughput_mult = 1.0 + (outcome.inference_tokens_per_sec_gain_pct / 100.0)
        # Value unlocked: ability to serve more tokens/jobs on existing GPU capex
        annual_value_unlocked_usd = baseline_annual_rev * (effective_throughput_mult - 1.0)
        capex_avoided_usd = fleet_capex * (1.0 - 1.0 / max(effective_throughput_mult, 1.0))

        return {
            "num_gpus": num_gpus,
            "fleet_capex_usd": round(fleet_capex, 2),
            "effective_throughput_multiplier": round(effective_throughput_mult, 3),
            "annual_revenue_uplift_usd": round(annual_value_unlocked_usd, 2),
            "equivalent_gpu_capex_avoided_usd": round(capex_avoided_usd, 2),
            "evidence_label": EvidenceLabel.ESTIMATED.value,
            "eligible_for_measured": False,
        }
