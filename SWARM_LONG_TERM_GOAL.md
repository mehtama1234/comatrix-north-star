# CoMatrix North Star — Long-Term Multi-Agent Swarm Master Goal (v1.0 → v4.0)

> **Mission:** Evolve `comatrix-north-star` from a `v1.0.0` verified computational twin into a **physically measured, hardware-in-loop, OpenLane-taped-out, multi-rack Deterministic GPU Fabric & Sense-to-Silicon OS**—co-scheduling network packets, GPU compute steps, and 48V/800V rack electrical power (`di/dt`) across 10,000+ GPUs.

---

## 1. Swarm Roster (6 Specialized Parallel Workers)

| Worker Role | Primary Ownership | Workspace Mode | Core Deliverable |
|---|---|---|---|
| **1. `fabric-kernel`** | `packages/comatrix_engine/`, `ebpf/`, `nccl-plugin/` | `share` | Real Linux `tc`/eBPF EDT (`SO_TXTIME`) packet pacer + NCCL/NIXL collective shim + 10k-GPU hierarchical fat-tree & Dragonfly+ simulator. |
| **2. `silicon-rtl`** | `packages/comatrix_silicon/`, `rtl/`, `silicon-startup-factory` | `share` | Full AXI-Stream + PTP IEEE-1588 `comatrix_slot_pacer` RTL, Verilator + Cocotb 10,000-vector fuzzing, SymbiYosys formal SVA proofs, and OpenLane 2 / IHP SG13G2 GDSII flow. |
| **3. `physics-grid`** | `packages/comatrix_physics/`, `thermalrack-ai`, `gridcompute-os` | `share` | Coupled 48V/800V DC SPICE PDN transient solver, liquid-cooling CFD surrogate, and FERC 2222 / AI-DC BESS power-smoothing co-controller. |
| **4. `hil-airlock`** | `packages/comatrix_silicon/hil_bridge.py`, `s2s_lab` | `share` | Live `ptp4l` + SmartNIC RDMA (`ethtool`/`perfquery`/`rdma statistic`) collector, FPGA/SmartNIC bench runner, and first real 6-mark `Measured` airlock promotion. |
| **5. `signal-desk-ux`** | `packages/comatrix_portal/`, `startup-factory/apps/comatrix-fabric-os` | `share` | Real-time SSE telemetry streaming, live 2.5D animated cluster digital twin, customer trace upload UI, and automated DPR-2 Playwright visual regression CI. |
| **6. `redteam-verifier`** | `tests/`, `scripts/`, `docs/adr/` | `inherit` | Adversarial Critic expansion (12 attacks), AST 6-layer DAG enforcement, OpenAPI drift gates, fuzzing, and release certification (`v2.0` → `v4.0`). |

---

## 2. Four-Horizon End-to-End Roadmap & Exit Gates

### Horizon A — `v2.0.0`: Real Linux Networking & Bit-Exact Open-EDA Proof (Weeks 1–4)
- **Deliverables:**
  1. Linux eBPF `clsact` / Earliest Departure Time (EDT) pacer + C99 `libcomatrix_nccl.so` shim intercepting `AllReduce` / `AllToAll` / NIXL KV-Cache transfers on loopback/veth/Docker multi-node virtual clusters.
  2. Real `gcc -std=c99 -Werror`, `iverilog`/`verilator`, `yosys`, and Cocotb running in GitHub Actions Linux CI on every PR (0-ns drift proven by real compiled binaries, not only Python golden checks).
  3. 10,000-GPU hierarchical Fat-Tree + Rail-Optimized topology simulator with real PyTorch Kineto/Chakra trace ingestion.
- **Exit Gate:** `100%` pass in Linux CI with real `gcc` + `verilator` + `yosys` + eBPF loopback pacing benchmark showing `>= 25%` barrier tail reduction (`Simulated` / `Emulated`).

### Horizon B — `v3.0.0`: Open-Silicon RTL-to-GDSII & FPGA SmartNIC Bench (Weeks 5–12)
- **Deliverables:**
  1. Complete `comatrix_slot_pacer` + AXI-Stream 400G/800G MAC wrapper + SymbiYosys formal verification (`0` deadlock/overflow counterexamples).
  2. Reproducible OpenLane 2 RTL-to-GDSII run targeting **IHP SG13G2** (matching `silicon-startup-factory/ventures/comatrix-coord-nic`), passing DRC, LVS, and 27-corner PVT timing closure (`>= 750 MHz @ 0.9 V`).
  3. FPGA / SmartNIC (BlueField-3 / Xilinx Alveo / P4 switch) hardware-in-loop bring-up running live `ptp4l` (`<= 100 ns` sync) and capturing the **first physical 6-mark `Measured` airlock promotion**.
- **Exit Gate:** Signed GDSII + DRC/LVS clean report + first verified `Measured` telemetry receipt passing `promote_measured()` with zero PFC pause storms.

### Horizon C — `v4.0.0`: Multi-Rack Production Cutover & Optical SuperNIC Tapeout (Months 4–12)
- **Deliverables:**
  1. Zero-regression shadow-to-active cutover (`ShadowDiffEngine` + 4-specialist HITL stamp workflow) on a multi-rack H100/B200/MI300X training & disaggregated-inference pod.
  2. Closed-loop 800V DC 600 kW rack power-smoothing co-orchestration (`gridcompute-os` + `thermalrack-ai`) holding busbar `di/dt` droop `< 1.5%` under live GEMM workloads.
  3. MPW shuttle / commercial 28nm-photonics + N5 UCIe Optical SuperNIC tapeout package handed off through `silicon-startup-factory` NDA Room 2.
- **Exit Gate:** Sustained `Measured` MFU uplift (`+20–40%`), tokens/sec gain (`+30–50%`), `< 2%` measured rack PDN droop, and customer design-win dossier sealed in `AuditLedger`.

---

## 3. Non-Negotiable Swarm Invariants

1. **Strict 6-Layer AST DAG:** Every PR must pass `python scripts/check_layer_boundaries.py`.
2. **Epistemic Honesty:** Never label `Simulated` or `Emulated` runs as `Measured`. Only a cryptographically signed 6-mark capture passes `promote_measured()`.
3. **Physical Execution Fail-Closed:** `physical_execution_authorized` remains `False` until 4 independent specialist stamps and zero `HitlQueue` 409 halts are verified.
4. **Signal Desk Editorial Craft:** Zero green hues, `Plain words ↔ Technical codes` parity, warm dark mode, 390px phone parity, and DPR-2 Playwright screenshot checks on every UI PR.
