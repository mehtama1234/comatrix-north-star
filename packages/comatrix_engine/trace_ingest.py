"""PyTorch / NCCL / NIXL Collective JSON Trace Ingestion & Replay (Layer 2)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from comatrix_contracts import (
    ClusterTopologySpec,
    FabricCoordinationGenome,
    PhysicsEnvelopeSpec,
    WorkloadPattern,
    sha256_canonical,
)

from .coordinator import ClusterFabricSimulator


def parse_collective_trace(trace_data: dict[str, Any]) -> dict[str, Any]:
    """Normalize an external PyTorch/NCCL/NIXL collective trace JSON into a replayable genome."""
    racks = int(trace_data.get("racks", 8))
    gpus_per_rack = int(trace_data.get("gpus_per_rack", 8))
    links = trace_data.get("link_bandwidths_gbps") or [400.0]
    min_bw = float(min(links))
    degraded_links = int(trace_data.get("degraded_links", 0))
    effective_bw = max(100.0, min_bw * (1.0 - 0.12 * degraded_links))

    op_name = str(trace_data.get("collective_op", "allreduce")).lower()
    if "moe" in op_name or "alltoall" in op_name or "all_to_all" in op_name:
        wl = WorkloadPattern.MOE_ALL_TO_ALL
    elif "kv" in op_name or "nixl" in op_name or "prefill" in op_name:
        wl = WorkloadPattern.DISAGGREGATED_KV_CACHE
    else:
        wl = WorkloadPattern.ALLREDUCE_RING_TREE

    genome = FabricCoordinationGenome(
        genome_id=str(trace_data.get("trace_id", "ingested-trace")),
        workload=wl,
        topology=ClusterTopologySpec(
            racks=max(2, min(16, racks)),
            gpus_per_rack=max(2, min(16, gpus_per_rack)),
            link_bandwidth_gbps=effective_bw,
            packet_size_kb=int(trace_data.get("packet_size_kb", 64)),
            packets_per_gpu_step=int(trace_data.get("packets_per_gpu_step", 4)),
            hotspot_fraction=float(trace_data.get("hotspot_fraction", 0.65)),
        ),
        physics=PhysicsEnvelopeSpec(
            rack_tdp_kw=float(trace_data.get("rack_tdp_kw", 120.0)),
            nominal_bus_voltage_v=float(trace_data.get("nominal_bus_voltage_v", 48.0)),
            phase_stagger_groups=int(trace_data.get("phase_stagger_groups", 4)),
            phase_stagger_step_us=float(trace_data.get("phase_stagger_step_us", 20.0)),
        ),
    )
    outcome, schedule = ClusterFabricSimulator().run_comparison(genome)
    return {
        "trace_sha256": sha256_canonical(trace_data),
        "heterogeneous_links_gbps": links,
        "effective_bottleneck_gbps": effective_bw,
        "genome": genome,
        "outcome": outcome,
        "schedule": schedule,
    }


def load_collective_trace(path: str | Path) -> dict[str, Any]:
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    return parse_collective_trace(raw)
