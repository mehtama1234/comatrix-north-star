"""Layer 3: Sense-to-Silicon Physics Guard, FinOps, 4-Tier Verification, Pareto Optimizer & Tier-D Chaos."""

from .chaos import TierDChaosSuite
from .optimizer import ParetoCoOptimizer
from .pdn_thermal import GpuSpvFinOpsModel, SenseToSiliconPhysicsGuard
from .verification import AdversarialCriticGate, FourTierVerificationPyramid

__all__ = [
    "AdversarialCriticGate",
    "FourTierVerificationPyramid",
    "GpuSpvFinOpsModel",
    "ParetoCoOptimizer",
    "SenseToSiliconPhysicsGuard",
    "TierDChaosSuite",
]
