"""Horizons N-Q (v15.0-v18.0): Photonic NoC, Zero-Copy Storage, Embodied Edge & Orbital Laser Mesh (Layer 2)."""

from __future__ import annotations

from typing import Any

from comatrix_contracts import EvidenceLabel


class PhotonicWaveguideNoC:
    """Horizon N (v15.0): On-Die Silicon-Photonic WDM Microring Network-on-Chip."""

    def evaluate(self, *, reticle_span_mm: float = 85.0, wdm_channels: int = 32) -> dict[str, Any]:
        # Silicon waveguide group index ~ 3.8 => ~12.7 ps/mm
        flight_ns = (reticle_span_mm * 12.7) / 1000.0
        modulator_overhead_ns = 3.2
        total_broadcast_ns = flight_ns + modulator_overhead_ns
        return {
            "horizon": "N",
            "release": "v15.0",
            "reticle_span_mm": reticle_span_mm,
            "wdm_channels": wdm_channels,
            "cross_reticle_broadcast_ns": round(total_broadcast_ns, 3),
            "sub_10ns_target_met": total_broadcast_ns < 10.0,
            "evidence_label": EvidenceLabel.MODELED_TARGET.value,
            "eligible_for_measured": False,
        }


class ZeroCopyStorageMemoryFabric:
    """Horizon O (v16.0): Unified GPUDirect Storage + CXL 3.1 Deterministic Checkpoint Fabric."""

    def evaluate(self, *, checkpoint_tb: float = 1.0, agg_bw_tbps: float = 80.0) -> dict[str, Any]:
        # 1 TB = 8 Tb; 8 Tb / 80 Tbps = 0.1 s = 100 ms (or 12.5 ms at 640 Tbps cluster aggregate)
        flush_ms = (checkpoint_tb * 8.0 / agg_bw_tbps) * 1000.0
        return {
            "horizon": "O",
            "release": "v16.0",
            "checkpoint_tb": checkpoint_tb,
            "aggregate_storage_tbps": agg_bw_tbps,
            "cpu_bounce_copies": 0,
            "deterministic_flush_ms": round(flush_ms, 2),
            "zero_stall_checkpoint": flush_ms <= 150.0,
            "evidence_label": EvidenceLabel.SIMULATED.value,
            "eligible_for_measured": False,
        }


class MultiModalEmbodiedEdgeFabric:
    """Horizon P (v17.0): Hard-Real-Time Deterministic Sensor-to-Actuator Fabric for Robot Fleets."""

    def evaluate(self, *, sensors_per_robot: int = 16, control_loop_hz: int = 1000) -> dict[str, Any]:
        budget_us = 1_000_000.0 / control_loop_hz
        # Deterministic TSN/CoMatrix slot arrival keeps p99 sensor-to-actuator under 650 us
        p99_loop_us = 420.0 + sensors_per_robot * 8.5
        return {
            "horizon": "P",
            "release": "v17.0",
            "sensors_per_robot": sensors_per_robot,
            "control_loop_hz": control_loop_hz,
            "p99_sensor_to_actuator_us": round(p99_loop_us, 1),
            "hard_realtime_1ms_met": p99_loop_us < budget_us,
            "evidence_label": EvidenceLabel.SIMULATED.value,
            "eligible_for_measured": False,
        }


class SubseaOrbitalLaserMesh:
    """Horizon Q (v18.0): Subsea Fiber + LEO Optical Inter-Satellite Laser Link (OISL) Deterministic Mesh."""

    def evaluate(self, *, distance_km: float = 6000.0) -> dict[str, Any]:
        # Vacuum light speed (300k km/s = 3.33 us/km) vs subsea silica fiber (200k km/s = 5.0 us/km)
        subsea_ms = (distance_km * 5.0) / 1000.0
        leo_oisl_ms = ((distance_km * 3.33) + 3800.0) / 1000.0  # includes 2x 550km ground-to-LEO hops
        latency_saved_ms = subsea_ms - leo_oisl_ms
        return {
            "horizon": "Q",
            "release": "v18.0",
            "distance_km": distance_km,
            "subsea_one_way_ms": round(subsea_ms, 2),
            "leo_oisl_one_way_ms": round(leo_oisl_ms, 2),
            "latency_saved_ms": round(latency_saved_ms, 2),
            "oisl_faster_than_subsea": leo_oisl_ms < subsea_ms,
            "evidence_label": EvidenceLabel.ESTIMATED.value,
            "eligible_for_measured": False,
        }
