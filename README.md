# CoMatrix North Star — Deterministic GPU Fabric & Sense-to-Silicon OS

**End-to-end Deterministic GPU Fabric Coordination Engine**, uniting the thesis of [CoMatrix.io](https://comatrix.io) (*"The smartest GPU is the one that isn't waiting"*) with reusable primitives from `startup-factory`, `silicon-startup-factory`, `ai-hardware-analysis` (`sense-to-silicon`), `mystuff`, `inferlens-bench`, `thermalrack-ai`, `gridcompute-os`, and `gpuspv-credit`.

- **Zero external PyPI runtime dependencies** (Python 3.12 stdlib + SQLite WAL)
- **Strict 6-layer AST-enforced package DAG** (`scripts/check_layer_boundaries.py`)
- **8 Canonical MADR ADRs** ([`docs/adr/README.md`](docs/adr/README.md))
- **Fail-closed `Measured` Airlock** & **Two-Room NDA Portal**
- **Synthesizable SystemVerilog RTL + Zero-Malloc C99 NIC Pacer Emitters** + drop-in **`ChipVentureGenome v1`** handoff to `silicon-startup-factory`

## Quickstart

```bash
# 1. Verify strict 6-layer package boundaries
python scripts/check_layer_boundaries.py

# 2. Run the full end-to-end verification & benchmark pipeline (AllReduce, MoE, KV-Cache)
python cli/comatrix_cli.py demo

# 3. Export hardware RTL + C99 NIC firmware + Silicon Startup Factory venture bundle
python cli/comatrix_cli.py emit-hardware --out exports/hw_bundle

# 4. Launch the Two-Room Signal Desk Portal (Public Simulator + NDA Replay + 16:9 Deck + /ops)
python cli/comatrix_cli.py serve --port 8090

# 5. Run the complete pytest suite
python -m pytest tests -q
```

## Documentation

- [`PORTFOLIO_SYNTHESIS.md`](PORTFOLIO_SYNTHESIS.md) — Deep review of CoMatrix.io and reusable asset mapping across your portfolio
- [`NORTH_STAR_VISION.md`](NORTH_STAR_VISION.md) — Six-layer architecture and epistemic/safety invariants
- [`docs/adr/README.md`](docs/adr/README.md) — 8 Canonical MADR Architecture Decision Records
- [`AGENTS.md`](AGENTS.md) — Canonical guide for coding agents and engineers
