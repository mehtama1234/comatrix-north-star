# CoMatrix North Star — Commercial Outreach & Shadow-Mode Pilot Playbook

> **Epistemic Posture:** All pre-pilot figures below are explicitly labeled **Simulated / Modeled Targets (`eligible_for_measured = false`)** until verified via a signed 6-mark `ptp4l` + SmartNIC hardware capture on the customer's test pod.

---

## Launch Kit Attachments (`exports/launch_kit/`)
1. `comatrix_executive_deck_10slides.pdf` — 10-slide 16:9 archival executive briefing
2. `comatrix_technical_whitepaper_v27.pdf` — 8-section technical monograph (`v27.2.0-editorial`)
3. `comatrix_v4_data_room.zip` — HMAC-SHA256-signed 17-file technical & foundry data room
4. `customer_pilot_trace_dossier.zip` — Example Room 2 NDA trace-replay proof dossier

---

## Persona A — GPU Neoclouds & Frontier AI Factories (Era 1: eBPF EDT + NCCL Shim)

**Pain Point:** 30–60% of H100/B200/MI300X wall-clock time lost in collective barriers (AllReduce, MoE All-to-All, NIXL disaggregated KV-cache) where reactive ECN/DCQCN/PFC only acts *after* queues build.

**Ready-to-Send Email:**
> **Subject:** Cutting MoE / KV-Cache barrier stalls (-25% to -35% modeled) with zero switch forklift
>
> Hi [Name],
>
> Reactive congestion control (DCQCN/ECN/PFC) only reacts after switch buffers fill—leaving frontier GPU pods waiting at every collective barrier.
>
> We built **CoMatrix North Star**, a deterministic packet-pacing + rack-phase power co-scheduler that runs today as a zero-forklift Linux TC eBPF EDT (`skb->tstamp`) + `libcomatrix_nccl` shim in **strict shadow mode** (`CSR_CTRL_SHADOW_ONLY=1`). In our 64→10,240-GPU Fat-Tree and ngspice RLC models, it holds endpoint queues `<= 2` packets, cuts simulated step time by **25.8%–35.0%**, and keeps 48V/800V busbar droop at **1.28%** (< 5% rail floor).
>
> **Proposed 2-Week Shadow Pilot (Zero Risk):**
> 1. Send us one anonymized PyTorch Kineto / Chakra or NIXL trace — we return a SHA-256-signed proof dossier showing your exact predicted step-time & CapEx impact.
> 2. Run our read-only `ptp4l` + RDMA collector on a 2–8 node staging pod to verify `<= 250 ns` sync and shadow parity before touching a single live job.
>
> Attached: 10-slide executive deck + technical whitepaper. Open to a 15-minute live walkthrough of the 2.5D workbench?

---

## Persona B — 800V DC Data Center Power Operators & GPU-SPV Private Credit Lenders

**Pain Point:** Synchronous AI compute resumption induces `di/dt` current surges (`>6%` busbar droop), forcing expensive supercapacitor IPS shelves (`>$5M` per 96 MW pod) and compressing GPU-SPV debt service coverage ratios (DSCR).

**Ready-to-Send Email:**
> **Subject:** Software-defined 48V/800V di/dt smoothing (>$5M CapEx avoided / 96 MW pod, DSCR 1.31x -> 1.56x modeled)
>
> Hi [Name],
>
> Synchronized AI training steps create microsecond current surges that dip 48V/800V rack rails below the 5% safe floor—forcing hyperscalers to over-provision supercapacitor shelves and leaving GPU-SPV lenders exposed to lower effective MFU.
>
> **CoMatrix North Star** micro-staggers rack compute resumption across 4 phase groups × 20 µs—verified in executable `ngspice` RLC transient models (`42.79 V -> 47.40 V`, `6.02% -> 1.28%` droop)—while providing an auditable, hash-chained `AuditLedger` and 4-specialist canary quorum for institutional credit underwriting.
>
> In our modeled 96 MW pod + $250M GPU-SPV underwriting run, this avoids **>$5M in supercapacitor CapEx** and lifts modeled **DSCR from 1.31x to 1.56x** (~105 bps spread compression).
>
> Attached: 10-slide briefing + HMAC-signed Executive Data Room. Happy to walk your engineering or credit committee through the live physics & SPV calculator.

---

## Persona C — SmartNIC, DPU & Optical Interconnect Silicon Partners (Era 2–3: `comatrix-coord-nic`)

**Pain Point:** Hand-written SmartNIC RTL drifts from host collective software; optical/CPO interconnects need sub-100 ns deterministic slot pacers with hardware fail-closed PTP watchdogs.

**Ready-to-Send Email:**
> **Subject:** OpenLane 2 / 512-bit AXI-Stream SuperNIC Slot Pacer RTL + 42 mm² UCIe Chiplet (`comatrix-coord-nic`)
>
> Hi [Name],
>
> We auto-emit bit-exact C99 firmware (`comatrix_pacer.c`) and synthesizable 512-bit AXI-Stream SystemVerilog RTL (`comatrix_supernic_top.sv` with hardware `CSR_CTRL_SHADOW_ONLY=1` reset and 250 ns PTP drift watchdog) directly from our deterministic fabric timetable—verified on every commit via `gcc`, `iverilog`, `yosys`, `ngspice`, SymbiYosys SVA, and Cocotb.
>
> Our companion **42 mm² Optical SuperNIC chiplet (`comatrix-coord-nic`)** is packaged with OpenLane 2 IHP SG13G2 constraints (`750 MHz @ 0.9 V`, modeled BOM `$19.66`, `97.27%` gross margin) and ready for FPGA/SmartNIC co-development or shuttle tapeout.
>
> Attached: 10-slide deck + 16-file RTL/OpenLane/SPICE tapeout summary. Interested in reviewing the AXI-Stream RTL and co-design roadmap?

---

## 30-Day Shadow-Mode Pilot SOW Checklist
| Phase | Duration | Deliverable | Safety Gate |
| --- | --- | --- | --- |
| **1. Trace Replay** | Days 1–5 | Room 2 NDA ingestion of customer Kineto/NIXL trace -> signed `.zip` dossier | Offline only (`physical_execution_authorized = False`) |
| **2. HIL Read-Only** | Days 6–15 | Run `scripts/hil_collect_linux.py` on 2–8 staging nodes (`ptp4l` + RDMA counters) | 6-mark airlock verification (`ptp_offset_ns <= 250`) |
| **3. Shadow Parity** | Days 16–25 | Compile `comatrix_edt_pacer.bpf.c` + `libcomatrix_nccl` in `SHADOW_ONLY` mode | Zero packet drops; `ShadowDiffEngine` parity pass |
| **4. Canary Review** | Days 26–30 | 4-specialist quorum review (`fabric`, `physics`, `silicon`, `ops`) | Explicit human sign-off required before `CANARY_10PCT` |
