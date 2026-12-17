"""Horizons K & M (v12.0 & v14.0): Recursive Gen-N+1 Silicon Evolution & ComatrixBench Open RFC Suite (Layer 4)."""

from __future__ import annotations

from typing import Any

from comatrix_contracts import EvidenceLabel, FabricCoordinationGenome, sha256_canonical
from comatrix_engine import (
    ConstrainedSafeRLScheduler,
    CpoOcsCoScheduler,
    CxlPooledKvFabric,
    MetroOpticalRdmaEngine,
)
from comatrix_physics import (
    GpuSpvFinancializationEngine,
    GwUtilityCoDispatcher,
    SovereignIsolationGuard,
    ThermalReliabilityShaper,
)

from .emitters import emit_silicon_venture_genome


class RecursiveSiliconEvolver:
    """Horizon K (v12.0): Closed-Loop Fab-to-Rack Gen-N -> Gen-(N+1) Silicon Evolution."""

    def evolve_next_gen(
        self,
        genome: FabricCoordinationGenome,
        *,
        predicted_barrier_us: float = 52.9,
        observed_delta_pct: float = 1.4,
    ) -> dict[str, Any]:
        gen1 = emit_silicon_venture_genome(genome)
        calibration_factor = 1.0 + (observed_delta_pct / 100.0)
        recalibrated_ok = abs(observed_delta_pct) < 2.0

        # Propose Gen-2 Optical SuperNIC (32 MB SRAM, 1.6T optical CPP, 4 chiplets)
        gen2 = dict(gen1)
        gen2["venture_slug"] = "comatrix-coord-nic-gen2"
        gen2["venture_name"] = "CoMatrix Gen-2 1.6T Optical SuperNIC Chiplet"
        gen2["parent_genome_sha256"] = genome.genome_sha256()
        gen2["silicon"] = {
            **gen1["silicon"],
            "process_node_production": "tsmc_n3e_plus_cpo_2p5d",
            "sram_mb": 32.0,
            "clock_mhz": 900.0,
            "packaging": {
                **gen1["silicon"]["packaging"],
                "chiplets": 4,
            },
        }
        return {
            "horizon": "K",
            "release": "v12.0",
            "predicted_barrier_us": predicted_barrier_us,
            "observed_delta_pct": observed_delta_pct,
            "surrogate_calibration_factor": round(calibration_factor, 4),
            "recalibration_within_2pct": recalibrated_ok,
            "gen2_venture_slug": gen2["venture_slug"],
            "gen2_genome_sha256": sha256_canonical(gen2),
            "gen2_spec": gen2,
            "evidence_label": EvidenceLabel.MODELED_TARGET.value,
            "eligible_for_measured": False,
        }


class ComatrixBenchConformanceSuite:
    """Horizon M (v14.0): Open UEC/PTP/CXL Deterministic Coordination RFC & Planetary Mesh Conformance."""

    def run_all_horizons(self, genome: FabricCoordinationGenome) -> dict[str, Any]:
        d = MetroOpticalRdmaEngine().evaluate()
        e = ConstrainedSafeRLScheduler().evaluate()
        f = CpoOcsCoScheduler().evaluate()
        g = CxlPooledKvFabric().evaluate()
        h = ThermalReliabilityShaper().evaluate()
        i = SovereignIsolationGuard().evaluate()
        j = GwUtilityCoDispatcher().evaluate()
        k = RecursiveSiliconEvolver().evolve_next_gen(genome)
        l = GpuSpvFinancializationEngine().evaluate()

        rfc_checks = [
            {"rfc": "RFC-COMATRIX-01_UEC_METRO_BDP", "passed": d["zero_bufferbloat"]},
            {"rfc": "RFC-COMATRIX-02_SAFE_RL_SHIELD", "passed": e["safety_violations"] == 0},
            {"rfc": "RFC-COMATRIX-03_CPO_OCS_SYNC", "passed": f["optical_power_savings_pct"] >= 35.0},
            {"rfc": "RFC-COMATRIX-04_CXL3_POOLED_KV", "passed": g["ttft_sla_met"]},
            {"rfc": "RFC-COMATRIX-05_3DIC_THERMAL_MTBF", "passed": h["thermal_throttling_eliminated"]},
            {"rfc": "RFC-COMATRIX-06_SOVEREIGN_NON_INTERFERENCE", "passed": i["disjoint_slot_non_interference"]},
            {"rfc": "RFC-COMATRIX-07_GW_GRID_SUB500MS", "passed": j["sub_500ms_iso_sla_met"]},
            {"rfc": "RFC-COMATRIX-08_RECURSIVE_GEN2_CALIB", "passed": k["recalibration_within_2pct"]},
            {"rfc": "RFC-COMATRIX-09_SPV_COVENANT_GRADE", "passed": l["covenant_grade_uplift"]},
        ]
        all_conformant = all(c["passed"] for c in rfc_checks)
        m = {
            "horizon": "M",
            "release": "v14.0",
            "rfc_suite": "ComatrixBench-v14.0",
            "checks_passed": sum(1 for c in rfc_checks if c["passed"]),
            "checks_total": len(rfc_checks),
            "all_conformant": all_conformant,
            "rfc_checks": rfc_checks,
            "evidence_label": EvidenceLabel.SIMULATED.value,
            "eligible_for_measured": False,
        }
        return {
            "schema_version": "comatrix-horizons-d-to-m.v14",
            "genome_sha256": genome.genome_sha256(),
            "all_horizons_passed": all_conformant,
            "evidence_label": EvidenceLabel.SIMULATED.value,
            "eligible_for_measured": False,
            "horizons": {"D": d, "E": e, "F": f, "G": g, "H": h, "I": i, "J": j, "K": k, "L": l, "M": m},
        }
