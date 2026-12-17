"""Deterministic Lockstep GPU Fabric Coordination Engine & Discrete-Event Simulator (Layer 2)."""

from __future__ import annotations

from dataclasses import asdict, dataclass
import math
import random
from typing import Any

from comatrix_contracts import (
    CoordinationOutcome,
    EvidenceLabel,
    FabricCoordinationGenome,
    WorkloadPattern,
)


@dataclass(frozen=True)
class ScheduledPacket:
    packet_id: int
    src_gpu: int
    dst_gpu: int
    src_rack: int
    dst_rack: int
    size_bytes: int
    release_us: float
    flight_us: float
    scheduled_arrival_us: float

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


class DeterministicCoordinator:
    """Computes conflict-free, destination-paced release schedules for AI GPU clusters."""

    def generate_traffic_matrix(self, genome: FabricCoordinationGenome) -> list[tuple[int, int, int]]:
        """Generate deterministic (src_gpu, dst_gpu, size_bytes) packet demands."""
        rng = random.Random(genome.seed)
        topo = genome.topology
        n = topo.num_gpus
        size_bytes = topo.packet_size_kb * 1024
        demands: list[tuple[int, int, int]] = []

        hot_count = min(topo.hotspot_targets, n)
        hot_nodes = rng.sample(range(n), k=hot_count)

        if genome.workload == WorkloadPattern.ALLREDUCE_RING_TREE:
            # Hybrid ring + hotspot parameter-server/tree reduction
            for src in range(n):
                for k in range(topo.packets_per_gpu_step):
                    if rng.random() < topo.hotspot_fraction:
                        dst = hot_nodes[rng.randrange(hot_count)]
                    else:
                        dst = (src + (k + 1) * topo.gpus_per_rack) % n
                    if dst == src:
                        dst = (src + 1) % n
                    demands.append((src, dst, size_bytes))
        elif genome.workload == WorkloadPattern.MOE_ALL_TO_ALL:
            # Skewed Mixture-of-Experts routing (heavy hot-expert incast)
            skew = min(0.92, topo.hotspot_fraction + 0.15)
            for src in range(n):
                for _ in range(topo.packets_per_gpu_step):
                    if rng.random() < skew:
                        dst = hot_nodes[rng.randrange(hot_count)]
                    else:
                        dst = rng.randrange(n)
                    if dst == src:
                        dst = (src + topo.gpus_per_rack) % n
                    demands.append((src, dst, size_bytes))
        else:
            # Disaggregated KV-Cache Prefill (first half) -> Decode (second half)
            split = max(1, n // 2)
            decode_nodes = list(range(split, n)) or [0]
            hot_decode = decode_nodes[: max(1, min(hot_count, len(decode_nodes)))]
            for src in range(n):
                for _ in range(topo.packets_per_gpu_step):
                    if rng.random() < topo.hotspot_fraction:
                        dst = hot_decode[rng.randrange(len(hot_decode))]
                    else:
                        dst = decode_nodes[rng.randrange(len(decode_nodes))]
                    if dst == src:
                        dst = (src + 1) % n
                    demands.append((src, dst, size_bytes))

        return demands

    def compile_schedule(self, genome: FabricCoordinationGenome) -> list[ScheduledPacket]:
        """Compile conflict-free destination-paced release slots (CoMatrix Coordination Engine)."""
        topo = genome.topology
        demands = self.generate_traffic_matrix(genome)
        rng = random.Random(genome.seed + 7)
        order = list(range(len(demands)))
        rng.shuffle(order)

        # Flight time = half-RTT + serialization at line rate
        serialization_us = (topo.packet_size_kb * 1024 * 8) / (topo.link_bandwidth_gbps * 1e3)
        base_flight_us = topo.base_rtt_us * 0.5 + serialization_us
        slot_us = max(genome.slot_duration_us, serialization_us)

        dst_next_free: dict[int, float] = {}
        src_next_free: dict[int, float] = {}
        scheduled: list[ScheduledPacket] = []

        for pid in order:
            src, dst, size_bytes = demands[pid]
            src_rack = src // topo.gpus_per_rack
            dst_rack = dst // topo.gpus_per_rack
            hop_flight = base_flight_us if src_rack == dst_rack else base_flight_us * 1.25

            earliest_src = src_next_free.get(src, 0.0)
            earliest_arrive = max(earliest_src + hop_flight, dst_next_free.get(dst, hop_flight))
            release = earliest_arrive - hop_flight

            src_next_free[src] = release + slot_us
            dst_next_free[dst] = earliest_arrive + slot_us

            scheduled.append(
                ScheduledPacket(
                    packet_id=pid,
                    src_gpu=src,
                    dst_gpu=dst,
                    src_rack=src_rack,
                    dst_rack=dst_rack,
                    size_bytes=size_bytes,
                    release_us=round(release, 4),
                    flight_us=round(hop_flight, 4),
                    scheduled_arrival_us=round(earliest_arrive, 4),
                )
            )

        scheduled.sort(key=lambda p: (p.release_us, p.packet_id))
        return scheduled


class ClusterFabricSimulator:
    """Discrete-event comparator: Baseline (Uncoordinated ECMP) vs CoMatrix (Lockstep)."""

    def __init__(self) -> None:
        self._coordinator = DeterministicCoordinator()

    def _simulate_mode(
        self,
        genome: FabricCoordinationGenome,
        packets: list[ScheduledPacket],
        *,
        coordinated: bool,
    ) -> dict[str, Any]:
        topo = genome.topology
        n = topo.num_gpus
        rng = random.Random(genome.seed + (99 if coordinated else 13))
        serialization_us = (topo.packet_size_kb * 1024 * 8) / (topo.link_bandwidth_gbps * 1e3)
        service_base_us = max(genome.slot_duration_us, serialization_us)

        events: list[tuple[float, float, int, int]] = []  # (arrival, release, dst, size_bytes)
        for p in packets:
            if coordinated:
                rel = p.release_us
                arr = p.scheduled_arrival_us
            else:
                # Uncoordinated bursty release with ECMP hash collisions and stragglers
                rel = rng.uniform(0.0, service_base_us * 2.5)
                straggler = rng.uniform(8.0, 22.0) if rng.random() < 0.08 else 0.0
                jitter = rng.uniform(0.0, topo.base_rtt_us * 0.8)
                arr = rel + p.flight_us + jitter + straggler
            events.append((arr, rel, p.dst_gpu, p.size_bytes))

        events.sort(key=lambda x: x[0])

        dst_free = [0.0] * n
        dst_queue_end_times: list[list[float]] = [[] for _ in range(n)]
        latencies: list[float] = []
        max_queue_depth = 0
        total_bytes = 0
        barrier_us = 0.0

        for arr, rel, dst, size_bytes in events:
            total_bytes += size_bytes
            # Prune completed items from endpoint queue
            q = [t for t in dst_queue_end_times[dst] if t > arr]
            q_depth = len(q) + 1
            if q_depth > max_queue_depth:
                max_queue_depth = q_depth

            start_svc = max(arr, dst_free[dst])
            # Under uncoordinated incast, switch buffer contention & PFC backpressure inflate service time
            congestion_mult = 1.0 if coordinated else (1.0 + 0.18 * max(0, q_depth - 1))
            done = start_svc + service_base_us * congestion_mult

            dst_free[dst] = done
            q.append(done)
            dst_queue_end_times[dst] = q

            latencies.append(done - rel)
            if done > barrier_us:
                barrier_us = done

        latencies.sort()
        p99_idx = min(len(latencies) - 1, math.ceil(0.99 * len(latencies)) - 1)
        p99_us = latencies[p99_idx] if latencies else 0.0

        # Effective MFU: compute_step / (compute_step + exposed_comm_barrier)
        # In uncoordinated mode, GPUs stall waiting for barrier; CoMatrix hides/compresses barrier
        step_total = genome.compute_step_us + barrier_us
        mfu_pct = (genome.compute_step_us / step_total) * 100.0 if step_total > 0 else 0.0

        return {
            "total_bytes": total_bytes,
            "barrier_us": round(barrier_us, 3),
            "p99_latency_us": round(p99_us, 3),
            "max_queue_depth": max_queue_depth,
            "mfu_pct": round(mfu_pct, 2),
            "step_total_us": round(step_total, 3),
        }

    def run_comparison(
        self, genome: FabricCoordinationGenome
    ) -> tuple[CoordinationOutcome, list[ScheduledPacket]]:
        schedule = self._coordinator.compile_schedule(genome)
        base = self._simulate_mode(genome, schedule, coordinated=False)
        coord = self._simulate_mode(genome, schedule, coordinated=True)

        train_reduction_pct = (
            (1.0 - coord["step_total_us"] / base["step_total_us"]) * 100.0
            if base["step_total_us"] > 0
            else 0.0
        )
        infer_tps_gain_pct = (
            (base["step_total_us"] / coord["step_total_us"] - 1.0) * 100.0
            if coord["step_total_us"] > 0
            else 0.0
        )

        outcome = CoordinationOutcome(
            workload=genome.workload.value,
            num_gpus=genome.topology.num_gpus,
            total_packets=len(schedule),
            baseline_bytes_delivered=base["total_bytes"],
            comatrix_bytes_delivered=coord["total_bytes"],
            baseline_barrier_us=base["barrier_us"],
            comatrix_barrier_us=coord["barrier_us"],
            baseline_p99_latency_us=base["p99_latency_us"],
            comatrix_p99_latency_us=coord["p99_latency_us"],
            baseline_max_queue_depth=base["max_queue_depth"],
            comatrix_max_queue_depth=coord["max_queue_depth"],
            baseline_mfu_pct=base["mfu_pct"],
            comatrix_mfu_pct=coord["mfu_pct"],
            training_time_reduction_pct=round(train_reduction_pct, 2),
            inference_tokens_per_sec_gain_pct=round(infer_tps_gain_pct, 2),
            evidence_label=EvidenceLabel.SIMULATED.value,
            eligible_for_measured=False,
        )
        return outcome, schedule
