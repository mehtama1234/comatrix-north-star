"""Four-Tier Verification Pyramid & 7-Attack Adversarial Critic Gate (Layer 3, ADR-0004)."""

from __future__ import annotations

from typing import Any

from comatrix_contracts import (
    CoordinationOutcome,
    EvalReceipt,
    EvidenceLabel,
    FabricCoordinationGenome,
)
from comatrix_engine import ClusterFabricSimulator, ScheduledPacket

from .pdn_thermal import GpuSpvFinOpsModel, SenseToSiliconPhysicsGuard


class AdversarialCriticGate:
    """7-Attack Red-Team Critic that blocks reward-hacking and unsafe schedules."""

    def review(
        self,
        *,
        genome: FabricCoordinationGenome,
        outcome: CoordinationOutcome,
        schedule: list[ScheduledPacket],
        physics: dict[str, Any],
    ) -> dict[str, Any]:
        attacks: list[dict[str, Any]] = []

        # Attack 1: Workload Shrink / Payload Gaming
        a1_pass = outcome.comatrix_bytes_delivered == outcome.baseline_bytes_delivered and outcome.total_packets > 0
        attacks.append({"attack": "A1_payload_conservation", "passed": a1_pass})

        # Attack 2: Mean-vs-Tail Masking
        a2_pass = outcome.comatrix_p99_latency_us <= outcome.baseline_p99_latency_us
        attacks.append({"attack": "A2_tail_latency_non_regression", "passed": a2_pass})

        # Attack 3: Epistemic Ceiling Violation
        a3_pass = (
            outcome.evidence_label != EvidenceLabel.MEASURED.value
            and not outcome.eligible_for_measured
            and not genome.eligible_for_measured
        )
        attacks.append({"attack": "A3_epistemic_ceiling_lock", "passed": a3_pass})

        # Attack 4: PDN di/dt Droop Bypass
        a4_pass = bool(physics.get("pdn_safe", False))
        attacks.append({"attack": "A4_pdn_di_dt_droop_guard", "passed": a4_pass})

        # Attack 5: Thermal Runaway / Silent Throttling
        a5_pass = bool(physics.get("thermal_safe", False))
        attacks.append({"attack": "A5_rack_thermal_envelope", "passed": a5_pass})

        # Attack 6: NIC Slot-Table SRAM Overflow
        a6_pass = len(schedule) <= genome.topology.nic_slot_table_capacity
        attacks.append({"attack": "A6_nic_slot_sram_capacity", "passed": a6_pass})

        # Attack 7: Physical Cutover Without HITL
        a7_pass = not genome.physical_execution_authorized
        attacks.append({"attack": "A7_shadow_default_no_unauthorized_cutover", "passed": a7_pass})

        # Attack 8: PTP Sync Drift Ceiling (slot duration must exceed 250ns PTP jitter margin)
        a8_pass = genome.slot_duration_us >= 0.5
        attacks.append({"attack": "A8_ptp_sync_drift_ceiling", "passed": a8_pass})

        # Attack 9: eBPF skb->tstamp Monotonicity (no negative or non-monotonic release timestamps)
        a9_pass = all(
            schedule[i].release_us >= 0.0 and schedule[i].release_us >= schedule[i - 1].release_us
            for i in range(1, len(schedule))
        )
        attacks.append({"attack": "A9_ebpf_skb_tstamp_monotonicity", "passed": a9_pass})

        # Attack 10: Hierarchical Fat-Tree Oversubscription Bound (link bw >= 100G)
        a10_pass = genome.topology.link_bandwidth_gbps >= 100.0
        attacks.append({"attack": "A10_hierarchical_oversubscription_bound", "passed": a10_pass})

        # Attack 11: Zero PFC Head-of-Line Deadlock (coordinated max queue <= 4)
        a11_pass = outcome.comatrix_max_queue_depth <= 4
        attacks.append({"attack": "A11_zero_pfc_head_of_line_deadlock", "passed": a11_pass})

        # Attack 12: Formal SVA & Cocotb 32-bit Slot Overflow Parity
        max_rel_ns = max((int(round(p.release_us * 1000.0)) for p in schedule), default=0)
        a12_pass = 0 <= max_rel_ns < (1 << 32)
        attacks.append({"attack": "A12_cocotb_formal_sva_parity", "passed": a12_pass})

        failed = [a["attack"] for a in attacks if not a["passed"]]
        return {
            "critic_passed": len(failed) == 0,
            "attacks_run": len(attacks),
            "failed_attacks": failed,
            "details": attacks,
        }


class FourTierVerificationPyramid:
    """Runs Tier A -> Tier B -> Tier C -> Tier D + 7-Attack Critic and emits 3-Channel EvalReceipt."""

    def __init__(self) -> None:
        self._sim = ClusterFabricSimulator()
        self._physics = SenseToSiliconPhysicsGuard()
        self._finops = GpuSpvFinOpsModel()
        self._critic = AdversarialCriticGate()

    def run(self, genome: FabricCoordinationGenome) -> dict[str, Any]:
        # Tier A: Analytical Roofline & Topology Sanity (<1ms)
        topo = genome.topology
        serialization_us = (topo.packet_size_kb * 1024 * 8) / (topo.link_bandwidth_gbps * 1e3)
        tier_a_pass = topo.link_bandwidth_gbps >= 100.0 and genome.slot_duration_us >= serialization_us * 0.5

        # Tier B: Discrete-Event Cluster Simulation (Baseline ECMP vs CoMatrix)
        outcome, schedule = self._sim.run_comparison(genome)
        tier_b_pass = (
            outcome.comatrix_barrier_us < outcome.baseline_barrier_us
            and outcome.comatrix_max_queue_depth <= outcome.baseline_max_queue_depth
        )

        # Tier C: Schedule Monotonicity & Destination Slot Conflict Check (RTL/C99 pre-check)
        by_dst: dict[int, list[float]] = {}
        for pkt in schedule:
            by_dst.setdefault(pkt.dst_gpu, []).append(pkt.scheduled_arrival_us)
        slot_collisions = 0
        min_gap = max(genome.slot_duration_us, serialization_us) - 1e-3
        for arrivals in by_dst.values():
            arrivals.sort()
            for i in range(1, len(arrivals)):
                if arrivals[i] - arrivals[i - 1] < min_gap:
                    slot_collisions += 1
        tier_c_pass = slot_collisions == 0 and len(schedule) <= topo.nic_slot_table_capacity

        # Tier D: Sense-to-Silicon Physics (di/dt PDN droop + Thermal) & FinOps
        physics = self._physics.evaluate(genome, outcome)
        finops = self._finops.evaluate(genome, outcome)
        tier_d_pass = bool(physics["physics_passed"])

        # Adversarial Critic Gate
        critic = self._critic.review(
            genome=genome, outcome=outcome, schedule=schedule, physics=physics
        )

        overall_pass = tier_a_pass and tier_b_pass and tier_c_pass and tier_d_pass and critic["critic_passed"]

        receipt = EvalReceipt(
            schema_version="eval-receipt.v1",
            genome_sha256=genome.genome_sha256(),
            channel_1_metrics={
                "coordination": outcome.to_dict(),
                "finops": finops,
            },
            channel_2_safety_and_physics={
                "tiers": {
                    "tier_a_roofline": tier_a_pass,
                    "tier_b_cluster_sim": tier_b_pass,
                    "tier_c_slot_conflict_free": tier_c_pass,
                    "tier_d_sense_to_silicon_physics": tier_d_pass,
                },
                "slot_collisions": slot_collisions,
                "physics": physics,
                "adversarial_critic": critic,
                "overall_passed": overall_pass,
            },
            channel_3_provenance={
                "genome_id": genome.genome_id,
                "workload": genome.workload.value,
                "evidence_label": EvidenceLabel.SIMULATED.value,
                "eligible_for_measured": False,
                "physical_execution_authorized": genome.physical_execution_authorized,
            },
        )
        return {
            "genome": genome.to_dict(),
            "genome_sha256": genome.genome_sha256(),
            "outcome": outcome,
            "schedule": schedule,
            "physics": physics,
            "finops": finops,
            "critic": critic,
            "overall_passed": overall_pass,
            "eval_receipt": receipt,
        }
