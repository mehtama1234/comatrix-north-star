"""Immutable FabricCoordinationGenome v1 contract and epistemic enums (Layer 0)."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from enum import Enum
from typing import Any

from .receipts import sha256_canonical


class EvidenceLabel(str, Enum):
    MEASURED = "Measured"
    SIMULATED = "Simulated"
    MODELED_TARGET = "Modeled target"
    ESTIMATED = "Estimated"
    ILLUSTRATIVE = "Illustrative"
    NOT_RUN_YET = "Not run yet"
    NOT_INSTALLED = "Not installed"


class WorkloadPattern(str, Enum):
    ALLREDUCE_RING_TREE = "allreduce_ring_tree"
    MOE_ALL_TO_ALL = "moe_all_to_all"
    DISAGGREGATED_KV_CACHE = "disaggregated_kv_cache"


@dataclass(frozen=True)
class ClusterTopologySpec:
    racks: int = 8
    gpus_per_rack: int = 8
    link_bandwidth_gbps: float = 400.0
    base_rtt_us: float = 4.0
    packet_size_kb: int = 64
    packets_per_gpu_step: int = 4
    hotspot_fraction: float = 0.65
    hotspot_targets: int = 8
    nic_slot_table_capacity: int = 4096

    def __post_init__(self) -> None:
        if self.racks < 1 or self.gpus_per_rack < 1:
            raise ValueError("racks and gpus_per_rack must be >= 1")
        if self.link_bandwidth_gbps <= 0 or self.base_rtt_us <= 0:
            raise ValueError("link_bandwidth_gbps and base_rtt_us must be > 0")
        if not (0.0 <= self.hotspot_fraction <= 1.0):
            raise ValueError("hotspot_fraction must be in [0.0, 1.0]")

    @property
    def num_gpus(self) -> int:
        return self.racks * self.gpus_per_rack


@dataclass(frozen=True)
class PhysicsEnvelopeSpec:
    rack_tdp_kw: float = 120.0
    nominal_bus_voltage_v: float = 48.0
    pdn_inductance_nh: float = 18.0
    pdn_resistance_mohm: float = 0.45
    max_pdn_droop_pct: float = 5.0
    ambient_coolant_c: float = 32.0
    thermal_resistance_c_per_kw: float = 0.42
    max_junction_temp_c: float = 88.0
    phase_stagger_groups: int = 4
    phase_stagger_step_us: float = 20.0

    def __post_init__(self) -> None:
        if self.rack_tdp_kw <= 0 or self.nominal_bus_voltage_v <= 0:
            raise ValueError("rack_tdp_kw and nominal_bus_voltage_v must be > 0")
        if self.phase_stagger_groups < 1:
            raise ValueError("phase_stagger_groups must be >= 1")
        if self.phase_stagger_step_us < 0:
            raise ValueError("phase_stagger_step_us must be >= 0")


@dataclass(frozen=True)
class FabricCoordinationGenome:
    """Immutable, SHA-256-locked coordination genome (schema v1)."""

    genome_id: str
    workload: WorkloadPattern
    topology: ClusterTopologySpec
    physics: PhysicsEnvelopeSpec
    slot_duration_us: float = 1.6
    compute_step_us: float = 180.0
    seed: int = 20261216
    target_hardware: str = "smartnic_fpga_overlay"
    evidence_label: EvidenceLabel = EvidenceLabel.SIMULATED
    eligible_for_measured: bool = False
    physical_execution_authorized: bool = False
    schema_version: str = "fabric-coordination-genome.v1"

    def __post_init__(self) -> None:
        if self.slot_duration_us <= 0 or self.compute_step_us <= 0:
            raise ValueError("slot_duration_us and compute_step_us must be > 0")
        if self.evidence_label == EvidenceLabel.MEASURED and not self.eligible_for_measured:
            raise ValueError(
                "Fail-closed epistemic guard: pre-silicon/simulated genome cannot be Measured"
            )

    def to_dict(self) -> dict[str, Any]:
        raw = asdict(self)
        raw["workload"] = self.workload.value
        raw["evidence_label"] = self.evidence_label.value
        return raw

    def genome_sha256(self) -> str:
        return sha256_canonical(self.to_dict())
