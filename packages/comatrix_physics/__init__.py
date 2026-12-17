"""Layer 3: Sense-to-Silicon Physics Guard, FinOps, 4-Tier Verification, Pareto Optimizer & Tier-D Chaos."""

from .chaos import TierDChaosSuite
from .grid_bess import GridBessCoOrchestrator
from .optimizer import ParetoCoOptimizer
from .pdn_thermal import GpuSpvFinOpsModel, SenseToSiliconPhysicsGuard
from .spice_pdn import emit_ngspice_pdn_netlist, simulate_pdn_transient_waveform
from .verification import AdversarialCriticGate, FourTierVerificationPyramid

__all__ = [
    "AdversarialCriticGate",
    "FourTierVerificationPyramid",
    "GpuSpvFinOpsModel",
    "GridBessCoOrchestrator",
    "ParetoCoOptimizer",
    "SenseToSiliconPhysicsGuard",
    "TierDChaosSuite",
    "emit_ngspice_pdn_netlist",
    "simulate_pdn_transient_waveform",
]
