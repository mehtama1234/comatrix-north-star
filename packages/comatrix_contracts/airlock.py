"""Fail-closed 6-Mark Measured Airlock (Layer 0)."""

from __future__ import annotations

from dataclasses import asdict, dataclass
import hashlib
import hmac
import re
from typing import Any

from .genome import EvidenceLabel

_HEX64 = re.compile(r"^[0-9a-f]{64}$")


class AirlockRejectionError(ValueError):
    """Raised when a physical capture fails one or more of the 6 airlock marks."""


@dataclass(frozen=True)
class MeasuredAirlockReceipt:
    """Six-mark physical cluster/NIC telemetry capture receipt."""

    cluster_id: str
    nic_serials: tuple[str, ...]
    switch_telemetry_sha256: str
    ptp_sync_offset_ns: float
    workload_trace_sha256: str
    operator_id: str
    operator_signature_hmac: str
    genome_sha256: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def sign_airlock_receipt(
    *,
    cluster_id: str,
    nic_serials: tuple[str, ...],
    switch_telemetry_sha256: str,
    ptp_sync_offset_ns: float,
    workload_trace_sha256: str,
    operator_id: str,
    genome_sha256: str,
    hmac_secret: str,
) -> str:
    """Create canonical HMAC-SHA256 operator signature for the 6-mark receipt."""
    msg = "|".join(
        [
            cluster_id,
            ",".join(nic_serials),
            switch_telemetry_sha256,
            f"{ptp_sync_offset_ns:.3f}",
            workload_trace_sha256,
            operator_id,
            genome_sha256,
        ]
    )
    return hmac.new(hmac_secret.encode("utf-8"), msg.encode("utf-8"), hashlib.sha256).hexdigest()


def promote_measured(
    receipt: MeasuredAirlockReceipt,
    *,
    hmac_secret: str,
    max_ptp_offset_ns: float = 250.0,
) -> dict[str, Any]:
    """Fail-closed server-side promotion gate from Simulated -> Measured."""
    errors: list[str] = []

    if not receipt.cluster_id.strip():
        errors.append("Mark 1 failed: cluster_id is required")
    if not receipt.nic_serials or any(not s.strip() for s in receipt.nic_serials):
        errors.append("Mark 2 failed: non-empty nic_serials required")
    if not _HEX64.match(receipt.switch_telemetry_sha256):
        errors.append("Mark 3 failed: switch_telemetry_sha256 must be 64-hex SHA-256")
    if receipt.ptp_sync_offset_ns < 0 or receipt.ptp_sync_offset_ns > max_ptp_offset_ns:
        errors.append(
            f"Mark 4 failed: ptp_sync_offset_ns ({receipt.ptp_sync_offset_ns}) exceeds {max_ptp_offset_ns} ns"
        )
    if not _HEX64.match(receipt.workload_trace_sha256):
        errors.append("Mark 5 failed: workload_trace_sha256 must be 64-hex SHA-256")
    if not receipt.operator_id.strip():
        errors.append("Mark 6 failed: operator_id is required")

    expected_sig = sign_airlock_receipt(
        cluster_id=receipt.cluster_id,
        nic_serials=receipt.nic_serials,
        switch_telemetry_sha256=receipt.switch_telemetry_sha256,
        ptp_sync_offset_ns=receipt.ptp_sync_offset_ns,
        workload_trace_sha256=receipt.workload_trace_sha256,
        operator_id=receipt.operator_id,
        genome_sha256=receipt.genome_sha256,
        hmac_secret=hmac_secret,
    )
    if not hmac.compare_digest(receipt.operator_signature_hmac, expected_sig):
        errors.append("Mark 6 failed: operator_signature_hmac verification failed")

    if errors:
        raise AirlockRejectionError("; ".join(errors))

    return {
        "promoted": True,
        "evidence_label": EvidenceLabel.MEASURED.value,
        "eligible_for_measured": True,
        "cluster_id": receipt.cluster_id,
        "genome_sha256": receipt.genome_sha256,
        "ptp_sync_offset_ns": receipt.ptp_sync_offset_ns,
        "nic_count": len(receipt.nic_serials),
    }
