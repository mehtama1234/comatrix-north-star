# ADR-0014: Coupled 48V/800V SPICE PDN Transient Solver & Linux HIL Collector

**In short.** Cross-validate rack `di/dt` voltage droop with an executable `ngspice` RLC transient netlist + deterministic microsecond waveform solver, and ship a real Linux `ptp4l`/`ethtool` HIL collector feeding the fail-closed 6-mark `Measured` airlock.

- **Status:** Accepted
- **Date:** 2026-12-17
- **Deciders:** Power Integrity, Lab Bring-Up & Verification
- **Enforcing CI Check:** `tests/test_horizon_b_v3.py` & `.github/workflows/ci.yml`

## Decision
1. Emit executable `spice/comatrix_pdn_transient.sp` (`ngspice -b` verified in Linux CI) alongside a deterministic RLC ODE waveform solver (`simulate_pdn_transient_waveform()`) served at `GET /api/spice-waveform` and rendered in Step 3 of the Signal Desk UI.
2. Ship `scripts/hil_collect_linux.py` reading real `pmc` (`ptp4l`) sync offsets and `ethtool -S` RDMA congestion counters, with `--dry-run-emulated` hard-locked to `eligible_for_measured = False`.

## Verification
- `tests/test_horizon_b_v3.py::test_ngspice_pdn_netlist_and_rlc_transient_waveform`
- `tests/test_horizon_b_v3.py::test_linux_hil_collector_emulated_dry_run_fail_closed`
