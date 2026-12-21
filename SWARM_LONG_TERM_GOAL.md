# CoMatrix — Long-Term Engineering Plan (Stages A through C)

This file tracks the three foundational stages that move CoMatrix from a computer simulation to a production-ready platform and custom network chip.

## Stage A (`v2.0`) — Linux Timing Software & 10,240-Chip Scaling Proof
- **Linux server timing:** Stamp exact packet departure times inside standard Linux servers (`ebpf/comatrix_edt_pacer.bpf.c`) and collective libraries (`nccl-plugin/comatrix_nccl_shim.c`), defaulting to read-only observation mode.
- **Large-cluster simulation:** Model 64 to 10,240 graphics chips across three tiers of switches; confirm waiting drops from 1,222 microseconds to 91 microseconds.
- **Automated fault checks:** Run 12 red-team fault scenarios plus automated Linux compilation (`gcc`, `iverilog`, `yosys`).

## Stage B (`v3.0`) — Network Chip Design & 48-Volt Electrical Circuit Proof
- **800G network chip logic:** Auto-generate the 512-bit network card top-level circuit (`comatrix_supernic_top.sv`) with hardware clock watchdogs and open-source foundry constraints (750 MHz at 0.9 V).
- **48V/800V circuit verification:** Run the open-source `ngspice` electrical simulator on every commit to prove that spacing 4 rack groups by 20 microseconds lifts minimum busbar voltage from 42.79 V (unsafe) to 47.40 V (safe).
- **Real hardware collector:** Provide a Linux script (`scripts/hil_collect_linux.py`) that records clock sync and network card counters for the 6-check `Measured` verification gate.

## Stage C (`v4.0`) — Production Rollout Controls, 800V Power & Signed Customer Archive
- **4-person rollout gate:** Require independent approvals from networking, power, hardware, and operations engineers before advancing from read-only observation to 10%, 50%, and 100% active pacing, with automatic rollback on clock drift or voltage dip.
- **96 MW hall power model:** Model 800-volt rack battery savings (over $5M avoided hardware per 96 MW hall).
- **Signed data room:** Package all 17 verification, circuit, and cost files into one cryptographically signed ZIP archive.
