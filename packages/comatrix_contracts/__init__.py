"""Layer 0: Zero-dependency universal contracts for CoMatrix North Star."""

from .airlock import AirlockRejectionError, MeasuredAirlockReceipt, promote_measured
from .genome import (
    ClusterTopologySpec,
    EvidenceLabel,
    FabricCoordinationGenome,
    PhysicsEnvelopeSpec,
    WorkloadPattern,
)
from .receipts import (
    CertificationVerdict,
    CoordinationOutcome,
    EvalReceipt,
    canonical_json,
    sha256_canonical,
)

__all__ = [
    "AirlockRejectionError",
    "CertificationVerdict",
    "ClusterTopologySpec",
    "CoordinationOutcome",
    "EvalReceipt",
    "EvidenceLabel",
    "FabricCoordinationGenome",
    "MeasuredAirlockReceipt",
    "PhysicsEnvelopeSpec",
    "WorkloadPattern",
    "canonical_json",
    "promote_measured",
    "sha256_canonical",
]
