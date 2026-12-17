# ADR-0016: Horizon D (`v5.0`) — Metro & Wide-Area Deterministic Optical RDMA

- **Status:** Accepted | **Date:** 2026-12-17 | **Enforcing CI Check:** `tests/test_horizons_d_to_m.py::test_horizon_d_metro_optical_rdma`

## Decision
Implement `MetroOpticalRdmaEngine` in Layer 2 (`packages/comatrix_engine/horizons_fabric.py`) pacing DWDM 16×800G optical channels across 10–100 km metro fiber (`5 µs/km`) using BDP-bounded release slots so wide-area tail inflation remains `< 3%` without bufferbloat.
