"""Hash-chained AuditLedger, HitlQueue (409 guard), ShadowDiffEngine, ReleaseEvalGate (Layer 1)."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime, timezone
import hashlib
import hmac
from typing import Any

from comatrix_contracts import CertificationVerdict, CoordinationOutcome, canonical_json, sha256_canonical


class HaltConflictError(RuntimeError):
    """HTTP 409 equivalent raised when a safety halt blocks cluster cutover."""

    status_code = 409


@dataclass(frozen=True)
class AuditEntry:
    seq: int
    timestamp_utc: str
    actor: str
    action: str
    payload_sha256: str
    prev_hash: str
    entry_hash: str


class AuditLedger:
    """Append-only SHA-256 hash-chained audit log with HMAC export."""

    GENESIS_HASH = "0" * 64

    def __init__(self, hmac_secret: str = "dev-comatrix-ledger-secret") -> None:
        self._hmac_secret = hmac_secret
        self._entries: list[AuditEntry] = []

    def append(self, actor: str, action: str, payload: dict[str, Any]) -> AuditEntry:
        prev = self._entries[-1].entry_hash if self._entries else self.GENESIS_HASH
        seq = len(self._entries) + 1
        ts = datetime.now(timezone.utc).isoformat()
        payload_hash = sha256_canonical(payload)
        entry_hash = sha256_canonical(
            {
                "seq": seq,
                "timestamp_utc": ts,
                "actor": actor,
                "action": action,
                "payload_sha256": payload_hash,
                "prev_hash": prev,
            }
        )
        entry = AuditEntry(
            seq=seq,
            timestamp_utc=ts,
            actor=actor,
            action=action,
            payload_sha256=payload_hash,
            prev_hash=prev,
            entry_hash=entry_hash,
        )
        self._entries.append(entry)
        return entry

    def verify_chain(self) -> bool:
        expected_prev = self.GENESIS_HASH
        for idx, entry in enumerate(self._entries, start=1):
            if entry.seq != idx or entry.prev_hash != expected_prev:
                return False
            recomputed = sha256_canonical(
                {
                    "seq": entry.seq,
                    "timestamp_utc": entry.timestamp_utc,
                    "actor": entry.actor,
                    "action": entry.action,
                    "payload_sha256": entry.payload_sha256,
                    "prev_hash": entry.prev_hash,
                }
            )
            if not hmac.compare_digest(recomputed, entry.entry_hash):
                return False
            expected_prev = entry.entry_hash
        return True

    def export_signed(self) -> dict[str, Any]:
        records = [asdict(e) for e in self._entries]
        sig = hmac.new(
            self._hmac_secret.encode("utf-8"),
            canonical_json(records).encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()
        return {"count": len(records), "chain_valid": self.verify_chain(), "hmac_sha256": sig, "entries": records}

    @property
    def entries(self) -> tuple[AuditEntry, ...]:
        return tuple(self._entries)


class HitlQueue:
    """Human-in-the-loop cutover queue with RBAC and 409 fail-closed halt guards."""

    APPROVER_ROLES = frozenset({"infra_admin", "fabric_approver"})

    def __init__(self, ledger: AuditLedger) -> None:
        self._ledger = ledger
        self._items: dict[str, dict[str, Any]] = {}
        self._halted = False
        self._halt_reason: str | None = None

    def trigger_halt(self, actor: str, reason: str) -> None:
        self._halted = True
        self._halt_reason = reason
        self._ledger.append(actor, "hitl.halt_triggered", {"reason": reason})

    def clear_halt(self, actor: str, role: str, reason: str) -> None:
        if role not in self.APPROVER_ROLES:
            raise PermissionError(f"Role '{role}' cannot clear safety halt")
        self._halted = False
        self._halt_reason = None
        self._ledger.append(actor, "hitl.halt_cleared", {"role": role, "reason": reason})

    def submit_cutover(self, request_id: str, genome_sha256: str, cluster_id: str) -> dict[str, Any]:
        if self._halted:
            raise HaltConflictError(f"409 Conflict: Safety halt active ({self._halt_reason})")
        item = {
            "request_id": request_id,
            "genome_sha256": genome_sha256,
            "cluster_id": cluster_id,
            "status": "pending",
            "approved_by": None,
        }
        self._items[request_id] = item
        self._ledger.append("system", "hitl.cutover_submitted", item)
        return dict(item)

    def approve_cutover(self, request_id: str, actor: str, role: str) -> dict[str, Any]:
        if self._halted:
            raise HaltConflictError(f"409 Conflict: Safety halt active ({self._halt_reason})")
        if role not in self.APPROVER_ROLES:
            raise PermissionError(f"Role '{role}' is not authorized to approve cluster cutover")
        if request_id not in self._items:
            raise KeyError(f"Unknown HITL request: {request_id}")
        item = self._items[request_id]
        item["status"] = "approved"
        item["approved_by"] = actor
        self._ledger.append(actor, "hitl.cutover_approved", {"request_id": request_id, "role": role})
        return dict(item)

    @property
    def is_halted(self) -> bool:
        return self._halted


class ShadowDiffEngine:
    """Evaluates live baseline (ECMP/RoCEv2) vs candidate CoMatrix schedule in shadow parity."""

    def evaluate(self, outcome: CoordinationOutcome) -> dict[str, Any]:
        safety_regressions = 0
        regression_reasons: list[str] = []

        if outcome.comatrix_bytes_delivered != outcome.baseline_bytes_delivered:
            safety_regressions += 1
            regression_reasons.append("payload_byte_mismatch")
        if outcome.comatrix_p99_latency_us > outcome.baseline_p99_latency_us:
            safety_regressions += 1
            regression_reasons.append("p99_tail_regression")
        if outcome.comatrix_barrier_us > outcome.baseline_barrier_us:
            safety_regressions += 1
            regression_reasons.append("barrier_time_regression")

        barrier_speedup = (
            outcome.baseline_barrier_us / outcome.comatrix_barrier_us
            if outcome.comatrix_barrier_us > 0
            else 0.0
        )
        return {
            "workload": outcome.workload,
            "barrier_speedup_x": round(barrier_speedup, 3),
            "p99_reduction_pct": round(
                (1.0 - outcome.comatrix_p99_latency_us / max(outcome.baseline_p99_latency_us, 1e-9))
                * 100.0,
                2,
            ),
            "queue_depth_delta": outcome.comatrix_max_queue_depth - outcome.baseline_max_queue_depth,
            "safety_regression_count": safety_regressions,
            "regression_reasons": regression_reasons,
            "parity_passed": safety_regressions == 0,
        }


class ReleaseEvalGate:
    """Fail-closed release promotion gate emitting signed CertificationVerdict."""

    def __init__(self, hmac_secret: str = "dev-comatrix-release-secret") -> None:
        self._hmac_secret = hmac_secret

    def certify(
        self,
        *,
        genome_sha256: str,
        shadow_report: dict[str, Any],
        critic_passed: bool,
        physics_passed: bool,
        hitl_approved: bool = False,
    ) -> CertificationVerdict:
        reasons: list[str] = []
        if shadow_report.get("safety_regression_count", 1) > 0:
            reasons.append("shadow_safety_regression")
        if not critic_passed:
            reasons.append("adversarial_critic_failed")
        if not physics_passed:
            reasons.append("sense_to_silicon_physics_failed")

        if reasons:
            verdict = "block"
        elif not hitl_approved:
            verdict = "hold"
            reasons.append("awaiting_hitl_cutover_signoff")
        else:
            verdict = "promote"
            reasons.append("all_gates_and_hitl_verified")

        payload = {
            "verdict": verdict,
            "genome_sha256": genome_sha256,
            "reasons": reasons,
            "physical_execution_authorized": verdict == "promote",
        }
        digest = sha256_canonical(payload)
        sig = hmac.new(
            self._hmac_secret.encode("utf-8"),
            digest.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()
        return CertificationVerdict(
            verdict=verdict,
            genome_sha256=genome_sha256,
            reasons=tuple(reasons),
            digest_sha256=digest,
            signature_hmac=sig,
            physical_execution_authorized=(verdict == "promote"),
        )
