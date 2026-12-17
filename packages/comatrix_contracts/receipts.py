"""Canonical JSON hashing and 3-channel EvalReceipt contracts (Layer 0)."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
import hashlib
import json
from typing import Any


def canonical_json(payload: Any) -> str:
    """Serialize payload deterministically for cryptographic hashing."""
    return json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=True)


def sha256_canonical(payload: Any) -> str:
    """Compute SHA-256 hex digest of canonical JSON."""
    return hashlib.sha256(canonical_json(payload).encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class CoordinationOutcome:
    """Before/after benchmark comparison for a deterministic coordination run."""

    workload: str
    num_gpus: int
    total_packets: int
    baseline_bytes_delivered: int
    comatrix_bytes_delivered: int
    baseline_barrier_us: float
    comatrix_barrier_us: float
    baseline_p99_latency_us: float
    comatrix_p99_latency_us: float
    baseline_max_queue_depth: int
    comatrix_max_queue_depth: int
    baseline_mfu_pct: float
    comatrix_mfu_pct: float
    training_time_reduction_pct: float
    inference_tokens_per_sec_gain_pct: float
    evidence_label: str = "Simulated"
    eligible_for_measured: bool = False

    def __post_init__(self) -> None:
        if self.evidence_label == "Measured" and not self.eligible_for_measured:
            raise ValueError("Epistemic violation: Measured label requires eligible_for_measured=True")

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class CertificationVerdict:
    """Signed release certification verdict matching human-approval-qualification.v1."""

    verdict: str  # "promote" | "hold" | "block"
    genome_sha256: str
    reasons: tuple[str, ...]
    digest_sha256: str
    signature_hmac: str
    physical_execution_authorized: bool = False

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class EvalReceipt:
    """3-Channel Evaluation Evidence Receipt (mystuff ADR-0007 compatible)."""

    schema_version: str
    genome_sha256: str
    channel_1_metrics: dict[str, Any]
    channel_2_safety_and_physics: dict[str, Any]
    channel_3_provenance: dict[str, Any]
    receipt_sha256: str = field(default="")

    def __post_init__(self) -> None:
        if not self.receipt_sha256:
            digest = sha256_canonical(
                {
                    "schema_version": self.schema_version,
                    "genome_sha256": self.genome_sha256,
                    "channel_1_metrics": self.channel_1_metrics,
                    "channel_2_safety_and_physics": self.channel_2_safety_and_physics,
                    "channel_3_provenance": self.channel_3_provenance,
                }
            )
            object.__setattr__(self, "receipt_sha256", digest)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
