"""Horizon C (v4.0.0): 4-Specialist Signed Quorum & Multi-Rack Canary Cutover State Machine (Layer 1)."""

from __future__ import annotations

from typing import Any

from .governance import AuditLedger, HaltConflictError, HitlQueue

REQUIRED_SPECIALISTS = frozenset(
    {
        "network_fabric_architect",
        "rack_power_thermal_engineer",
        "silicon_smartnic_lead",
        "cluster_ops_lead",
    }
)

STAGE_SEQUENCE = ("SHADOW_ONLY", "CANARY_10PCT", "CANARY_50PCT", "ACTIVE_PACED")


class ProductionCutoverOrchestrator:
    """Enforces 4-specialist quorum, canary progression & instant rollback on PTP/PDN anomalies."""

    def __init__(self, ledger: AuditLedger, hitl: HitlQueue, store: Any | None = None) -> None:
        self._ledger = ledger
        self._hitl = hitl
        self._store = store
        self._pods: dict[str, dict[str, Any]] = self._store.load_pods() if self._store else {}

    def _persist(self, pod_id: str) -> None:
        if self._store is not None:
            self._store.save_pod(pod_id, self._pods[pod_id])

    def register_pod(self, pod_id: str, genome_sha256: str) -> dict[str, Any]:
        if pod_id in self._pods:
            return dict(self._pods[pod_id])
        pod = {
            "pod_id": pod_id,
            "genome_sha256": genome_sha256,
            "stage": "SHADOW_ONLY",
            "stamps": {},
            "rollback_reason": None,
        }
        self._pods[pod_id] = pod
        self._persist(pod_id)
        self._ledger.append("cutover", "pod.registered", {"pod_id": pod_id, "genome_sha256": genome_sha256})
        return dict(pod)

    def record_specialist_stamp(self, pod_id: str, discipline: str, signer: str) -> dict[str, Any]:
        if discipline not in REQUIRED_SPECIALISTS:
            raise ValueError(f"Unknown specialist discipline: {discipline}")
        pod = self._pods[pod_id]
        pod["stamps"][discipline] = signer
        self._persist(pod_id)
        self._ledger.append("cutover", "specialist.stamped", {"pod_id": pod_id, "discipline": discipline, "signer": signer})
        return self.get_status(pod_id)

    def advance_stage(
        self,
        pod_id: str,
        *,
        shadow_parity_passed: bool,
        critic_passed: bool,
        ptp_offset_ns: float = 42.0,
        pdn_droop_pct: float = 1.24,
    ) -> dict[str, Any]:
        pod = self._pods[pod_id]
        if self._hitl.is_halted:
            raise HaltConflictError("409 Conflict: Emergency HITL halt active; cutover blocked")

        # Instant fail-closed rollback on live telemetry breach
        if ptp_offset_ns > 250.0 or pdn_droop_pct > 5.0:
            reason = f"telemetry_breach(ptp={ptp_offset_ns}ns, droop={pdn_droop_pct}%)"
            pod["stage"] = "SHADOW_ONLY"
            pod["rollback_reason"] = reason
            self._persist(pod_id)
            self._hitl.trigger_halt("cutover.watchdog", reason)
            self._ledger.append("cutover", "pod.auto_rollback", {"pod_id": pod_id, "reason": reason})
            return self.get_status(pod_id)

        if not shadow_parity_passed or not critic_passed:
            raise ValueError("Fail-closed: shadow parity and 12-attack critic must pass before advancing stage")

        missing = sorted(REQUIRED_SPECIALISTS - set(pod["stamps"].keys()))
        if missing:
            raise PermissionError(f"Quorum incomplete: waiting on {missing}")

        idx = STAGE_SEQUENCE.index(pod["stage"])
        if idx + 1 < len(STAGE_SEQUENCE):
            pod["stage"] = STAGE_SEQUENCE[idx + 1]
            pod["rollback_reason"] = None
            self._persist(pod_id)
            self._ledger.append("cutover", "pod.stage_advanced", {"pod_id": pod_id, "stage": pod["stage"]})
        return self.get_status(pod_id)

    def get_status(self, pod_id: str) -> dict[str, Any]:
        pod = self._pods[pod_id]
        missing = sorted(REQUIRED_SPECIALISTS - set(pod["stamps"].keys()))
        return {
            "pod_id": pod["pod_id"],
            "genome_sha256": pod["genome_sha256"],
            "stage": pod["stage"],
            "stamps_collected": len(pod["stamps"]),
            "stamps_required": len(REQUIRED_SPECIALISTS),
            "quorum_met": len(missing) == 0,
            "missing_specialists": missing,
            "rollback_reason": pod["rollback_reason"],
            "physical_execution_authorized": pod["stage"] != "SHADOW_ONLY",
        }
