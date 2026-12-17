"""ADR-0012 verification: Horizon A v2.0.0 (eBPF EDT, NCCL shim, 10k Fat-Tree, Kineto/Chakra, Formal SVA & SSE)."""

import json
from pathlib import Path

from comatrix_engine import load_collective_trace, run_hierarchical_10k_sweep
from comatrix_portal import TwoRoomPortalApp

REPO_ROOT = Path(__file__).resolve().parent.parent


def test_ebpf_edt_and_nccl_shim_safety_invariants() -> None:
    ebpf_src = (REPO_ROOT / "ebpf" / "comatrix_edt_pacer.bpf.c").read_text(encoding="utf-8")
    assert "comatrix_edt_assign_tstamp_ns" in ebpf_src
    assert "skb->tstamp = target_ns" in ebpf_src
    assert "shadow_only" in ebpf_src

    shim_src = (REPO_ROOT / "nccl-plugin" / "comatrix_nccl_shim.c").read_text(encoding="utf-8")
    assert "malloc(" not in shim_src
    assert "COMATRIX_MAX_PTP_OFFSET_NS" in shim_src
    assert "ptp_halt_triggered = 1u" in shim_src


def test_hierarchical_10k_gpu_fat_tree_sweep() -> None:
    report = run_hierarchical_10k_sweep()
    assert report["topology"] == "rail_optimized_3tier_fat_tree"
    assert report["points"][-1]["num_gpus"] == 10240
    assert report["points"][-1]["comatrix_max_queue"] == 2
    assert report["points"][-1]["comatrix_barrier_us"] < report["points"][-1]["baseline_barrier_us"]
    assert report["eligible_for_measured"] is False


def test_kineto_chakra_trace_ingestion() -> None:
    sample = REPO_ROOT / "examples" / "sample_kineto_chakra_trace.json"
    res = load_collective_trace(sample)
    assert res["kineto_comm_events"] == 3
    assert res["kineto_total_comm_bytes"] > 0
    assert res["outcome"].inference_tokens_per_sec_gain_pct > 25.0


def test_portal_v2_endpoints_10k_sse_and_kineto_nda() -> None:
    app = TwoRoomPortalApp(nda_token="v2-nda-key")

    st, _, body = app.handle_request("GET", "/api/scale-10k")
    assert st == 200
    assert json.loads(body)["points"][-1]["num_gpus"] == 10240

    st, hdrs, sse = app.handle_request("GET", "/api/stream")
    assert st == 200
    assert hdrs["Content-Type"] == "text/event-stream"
    assert b"event: telemetry" in sse
    assert b'"attacks_run": 12' in sse

    kineto = (REPO_ROOT / "examples" / "sample_kineto_chakra_trace.json").read_bytes()
    st, hdrs, body = app.handle_request(
        "POST",
        "/api/nda/trace-replay",
        headers={"Authorization": "Bearer v2-nda-key"},
        body=kineto,
    )
    assert st == 200
    assert hdrs["X-Robots-Tag"] == "noindex, nofollow"
    assert json.loads(body)["critic"]["attacks_run"] == 12
