# CoMatrix North Star — Scheduled AI Data Center Networking and Power

## What Problem This Solves (In Plain English)

In a large AI data center, thousands of graphics chips work together to train models and answer user prompts. At the end of every round of math, all of those chips send data to each other across the network at the exact same instant.

Two physical problems happen as a result:
1. **Network waiting:** When thousands of packets reach a network switch port at the same time, switch memory fills up and holds packets in line. Every chip must pause and wait for the single slowest packet before starting the next round of math. This wastes 30% to 60% of total compute time.
2. **Rack power voltage dips:** If you fix the network so all chips finish waiting at the exact same microsecond, they all restart full-power math together. Copper power bars resist sudden jumps in electrical current, pulling the 48-volt rail down by more than 6%—below the 5% safe limit.

**CoMatrix** solves both physical problems together:
- **Scheduled packet timing:** Assigns each chip a non-overlapping microsecond to send its data, keeping switch queues at 2 packets or fewer.
- **Microsecond power staggering:** Offsets when four groups of server racks restart full-power math by 20 millionths of a second, keeping the 48-volt rail steady at 47.40 V (a 1.24% dip, well within the 5% safe limit).
- **Hardware generation from the same schedule:** Automatically produces the Linux timing code, C firmware, digital circuit files, and electrical circuit checks from the exact same verified schedule.
- **Honest separation of simulated vs. measured results:** All current numbers are locked to `Simulated`. Promoting any result to `Measured` requires a cryptographically signed capture from real physical server racks.

---

## Key Verified Simulation Numbers

| Measure | Standard Uncoordinated Network | With CoMatrix Scheduled Timing |
| --- | --- | --- |
| Waiting time (10,240-chip model) | 1,222 microseconds | 91 microseconds |
| Max packets waiting at one port | 24 to 29 packets | 2 packets or fewer |
| Training step time | Baseline | 25.8% to 35.0% faster |
| Answering speed (tokens/second) | Baseline | 34.8% to 53.8% faster |
| Lowest 48-volt rail voltage | 42.79 V (10.85% dip — unsafe) | 47.40 V (1.24% dip — safe) |
| Automated safety & fault tests | — | 12 / 12 passed (73/73 total tests) |

---

## Quickstart (Zero External Python Packages Required)

```bash
# 1. Verify the six-layer software structure
python scripts/check_layer_boundaries.py

# 2. Run the simulation across three common AI workloads
python cli/comatrix_cli.py demo

# 3. Export C firmware, digital circuit files, and 48V circuit simulation
python cli/comatrix_cli.py tapeout-pack --out exports/ci_tapeout

# 4. Start the web interface (Overview, Interactive Lab, Whitepaper, 10-Slide Deck, Tools)
python cli/comatrix_cli.py serve --port 8765

# 5. Run all 73 automated tests
python -m pytest tests -q
```

---

## Key Documents

- [NORTH_STAR_VISION.md](NORTH_STAR_VISION.md) — First-principles architecture and three-stage deployment plan
- [docs/OUTREACH_PLAYBOOK.md](docs/OUTREACH_PLAYBOOK.md) — Plain-English pilot briefs and 30-day read-only test plan
- [docs/PRODUCTION_RUNBOOK.md](docs/PRODUCTION_RUNBOOK.md) — Production deployment, backups, and incident response
- [docs/adr/README.md](docs/adr/README.md) — 27 recorded engineering decisions
- [AGENTS.md](AGENTS.md) — Repository rules and architecture checks
