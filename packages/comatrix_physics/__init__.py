"""Layer 3: Sense-to-Silicon Physics Guard, FinOps, 4-Tier Verification, Pareto Optimizer & Tier-D Chaos."""

from .chaos import TierDChaosSuite
from .grid_bess import GridBessCoOrchestrator
from .horizons_physics import (
    GpuSpvFinancializationEngine,
    GwUtilityCoDispatcher,
    SovereignIsolationGuard,
    ThermalReliabilityShaper,
)
from .optimizer import ParetoCoOptimizer
from .pdn_thermal import GpuSpvFinOpsModel, SenseToSiliconPhysicsGuard
from .spice_pdn import emit_ngspice_pdn_netlist, simulate_pdn_transient_waveform
from .verification import AdversarialCriticGate, FourTierVerificationPyramid

__all__ = [
    "AdversarialCriticGate",
    "FourTierVerificationPyramid",
    "GpuSpvFinOpsModel",
    "GpuSpvFinancializationEngine",
    "GridBessCoOrchestrator",
    "GwUtilityCoDispatcher",
    "ParetoCoOptimizer",
    "SenseToSiliconPhysicsGuard",
    "SovereignIsolationGuard",
    "ThermalReliabilityShaper",
    "TierDChaosSuite",
    "emit_ngspice_pdn_netlist",
    "simulate_pdn_transient_waveform",
]
