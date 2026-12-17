"""Export OpenAPI 3.1.0 specification for CoMatrix North Star Two-Room Portal (ADR-0010)."""

from __future__ import annotations

import json
from pathlib import Path
import sys

OPENAPI_SPEC = {
    "openapi": "3.1.0",
    "info": {
        "title": "CoMatrix North Star — Two-Room Deterministic GPU Fabric OS API",
        "version": "27.1.0",
        "description": (
            "Public Room 1 simulation/physics/Pareto/chaos endpoints and Bearer-protected "
            "Room 2 NDA trace replay & signed .zip proof dossier endpoints."
        ),
    },
    "components": {
        "securitySchemes": {
            "ndaBearer": {
                "type": "http",
                "scheme": "bearer",
                "description": "Room 2 NDA enclave Bearer token.",
            }
        }
    },
    "paths": {
        "/livez": {
            "get": {
                "summary": "Kubernetes/Render liveness probe (bypasses rate limiter)",
                "responses": {"200": {"description": "Process alive"}},
            }
        },
        "/readyz": {
            "get": {
                "summary": "Kubernetes/Render readiness probe verifying SQLite WAL writability & AuditLedger chain",
                "responses": {
                    "200": {"description": "Ready"},
                    "503": {"description": "Degraded storage or audit chain"},
                },
            }
        },
        "/health": {
            "get": {
                "summary": "Liveness, AuditLedger chain integrity & HITL halt status",
                "responses": {"200": {"description": "Healthy status payload"}},
            }
        },
        "/api/simulate": {
            "get": {
                "summary": "Run default 64-GPU AllReduce baseline vs CoMatrix simulation (Room 1)",
                "responses": {"200": {"description": "Simulated coordination & physics receipt"}},
            }
        },
        "/api/interactive-eval": {
            "post": {
                "summary": "Live backend 4-Tier Verification Pyramid & 7-Attack Critic evaluation",
                "responses": {"200": {"description": "Live verification result with conflict flags"}},
            }
        },
        "/api/pareto": {
            "get": {
                "summary": "Run autonomous MAP-Elites Pareto Co-Optimizer (Throughput x di/dt Droop)",
                "responses": {"200": {"description": "Pareto frontier and rejected candidates"}},
            }
        },
        "/api/chaos": {
            "get": {
                "summary": "Run Tier-D 4-fault chaos & 800V DC 600 kW rack surge suite",
                "responses": {"200": {"description": "Resilience and fail-closed 409 halt report"}},
            }
        },
        "/api/scale-sweep": {
            "get": {
                "summary": "Run 64-to-1,024 GPU scale-out benchmark sweep",
                "responses": {"200": {"description": "Barrier time and queue depth scaling curve"}},
            }
        },
        "/api/scale-10k": {
            "get": {
                "summary": "Run 64-to-10,240 GPU 3-tier Rail-Optimized Fat-Tree scale-out sweep",
                "responses": {"200": {"description": "10,240-GPU hierarchical scaling curve"}},
            }
        },
        "/api/silicon-floorplan": {
            "get": {
                "summary": "Return comatrix-coord-nic 42 mm2 die floorplan and APB/CSR register map",
                "responses": {"200": {"description": "Silicon floorplan and CSR map JSON"}},
            }
        },
        "/api/spice-waveform": {
            "get": {
                "summary": "Run coupled 48V/800V RLC PDN transient waveform solver (0..160 us)",
                "responses": {"200": {"description": "Microsecond naive vs staggered busbar V(t) arrays"}},
            }
        },
        "/api/grid-bess": {
            "get": {
                "summary": "Evaluate 800V DC 600 kW Grid/BESS power smoothing & SuperCap CapEx avoidance",
                "responses": {"200": {"description": "Grid/BESS FinOps and curtailment report"}},
            }
        },
        "/api/horizons-d-to-m": {
            "get": {
                "summary": "Execute Horizons D->M (v5.0->v14.0) ComatrixBench planetary conformance suite",
                "responses": {"200": {"description": "Ten-horizon conformance and simulation report"}},
            }
        },
        "/api/horizons-n-to-z": {
            "get": {
                "summary": "Execute Horizons N->Z (v15.0->v27.0) full 26-horizon A->Z Planetary Compute OS conformance suite",
                "responses": {"200": {"description": "Thirteen-horizon N->Z and 26-horizon A->Z conformance report"}},
            }
        },
        "/api/stream": {
            "get": {
                "summary": "Server-Sent Events (SSE) live telemetry snapshot stream",
                "responses": {"200": {"description": "text/event-stream telemetry payload"}},
            }
        },
        "/api/workloads": {
            "get": {
                "summary": "Side-by-side comparison across AllReduce, MoE All-to-All, and Disaggregated KV-Cache",
                "responses": {"200": {"description": "Three-workload comparison payload"}},
            }
        },
        "/metrics": {
            "get": {
                "summary": "Prometheus text exposition metrics for barrier, queue, PDN droop, ledger & HITL halt",
                "responses": {"200": {"description": "text/plain Prometheus metrics"}},
            }
        },
        "/api/nda/replay": {
            "post": {
                "summary": "Room 2 NDA cluster topology replay (noindex, nofollow)",
                "security": [{"ndaBearer": []}],
                "responses": {
                    "200": {"description": "Authenticated NDA replay result"},
                    "401": {"description": "Missing or invalid NDA Bearer token"},
                },
            }
        },
        "/api/nda/trace-replay": {
            "post": {
                "summary": "Room 2 NDA heterogeneous PyTorch/NCCL/NIXL collective trace replay",
                "security": [{"ndaBearer": []}],
                "responses": {
                    "200": {"description": "Trace-hashed replay result"},
                    "401": {"description": "Missing or invalid NDA Bearer token"},
                },
            }
        },
        "/api/nda/dossier.zip": {
            "get": {
                "summary": "Download SHA-256-indexed Room 2 NDA proof dossier (.zip)",
                "security": [{"ndaBearer": []}],
                "responses": {
                    "200": {"description": "application/zip proof dossier"},
                    "401": {"description": "Missing or invalid NDA Bearer token"},
                },
            }
        },
        "/api/nda/cutover-quorum": {
            "post": {
                "summary": "Room 2 NDA 4-specialist quorum and canary stage progression state machine",
                "security": [{"ndaBearer": []}],
                "responses": {
                    "200": {"description": "Cutover quorum status"},
                    "401": {"description": "Missing or invalid NDA Bearer token"},
                    "409": {"description": "Quorum incomplete or safety halt active"},
                },
            }
        },
    },
}


def main() -> int:
    repo_root = Path(__file__).resolve().parent.parent
    out = repo_root / "docs" / "openapi.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    rendered = json.dumps(OPENAPI_SPEC, indent=2) + "\n"
    if "--check" in sys.argv:
        if not out.exists() or out.read_text(encoding="utf-8") != rendered:
            print("OpenAPI drift detected! Run: python scripts/export_openapi.py")
            return 1
        print("OK: docs/openapi.json is up to date.")
        return 0
    out.write_text(rendered, encoding="utf-8")
    print(f"Exported OpenAPI 3.1.0 spec to {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
