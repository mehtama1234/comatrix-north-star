# ADR-0013: 400G/800G AXI-Stream SuperNIC Top, CSR Map & OpenLane 2 IHP SG13G2 Flow

**In short.** Wrap `comatrix_slot_pacer` in a synthesizable 512-bit AXI-Stream SuperNIC top (`comatrix_supernic_top.sv`) with a fail-closed CSR register block (`CSR_CTRL_SHADOW_ONLY=1` at reset, hardware PTP drift watchdog latching halt > 250 ns), OpenLane 2 IHP SG13G2 physical layout pack, and SymbiYosys formal config.

- **Status:** Accepted
- **Date:** 2026-12-17
- **Deciders:** Silicon Architecture & Physical Design
- **Enforcing CI Check:** `tests/test_horizon_b_v3.py` & `.github/workflows/ci.yml`

## Decision
1. Emit `comatrix_supernic_top.sv` + self-checking `comatrix_supernic_top_tb.sv` proving AXI-Stream release timing, shadow-mode reset default, and automatic fail-closed PTP drift halt latching.
2. Emit machine-readable `csr_map.json`, `floorplan.json` (`42 mm²`, 750 MHz @ 0.9 V), OpenLane 2 `openlane/config.json` + `comatrix_supernic_top.sdc` (`1.333 ns`), and SymbiYosys `formal/comatrix_slot_pacer.sby`.
3. Expose the die floorplan and CSR map directly in Step 2 of the Signal Desk UI via `GET /api/silicon-floorplan`.

## Verification
- `tests/test_horizon_b_v3.py::test_supernic_tapeout_pack_rtl_csr_openlane_sby`
- `python cli/comatrix_cli.py tapeout-pack --out exports/tapeout_pack`
