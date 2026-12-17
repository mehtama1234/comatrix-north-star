"""Horizon B (v3.0.0): Linux SmartNIC / ptp4l / RDMA Hardware-in-Loop (HIL) Telemetry Collector.

Collects live IEEE-1588 PTP sync offsets (`pmc`) and RDMA/NIC congestion counters
(`ethtool -S` / `rdma statistic`) on Linux hosts to assemble a 6-mark MeasuredAirlockReceipt.
Supports `--dry-run-emulated` for CI/offline verification (hard-locked to non-Measured).
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "packages"))

from comatrix_contracts import sha256_canonical  # noqa: E402
from comatrix_contracts.airlock import sign_airlock_receipt  # noqa: E402


def _read_ptp_offset_ns() -> float | None:
    if not shutil.which("pmc"):
        return None
    proc = subprocess.run(
        ["pmc", "-u", "-b", "0", "GET CURRENT_DATA_SET"],
        capture_output=True,
        text=True,
        timeout=5,
    )
    if proc.returncode != 0:
        return None
    m = re.search(r"offsetFromMaster\s+([-0-9.]+)", proc.stdout)
    return abs(float(m.group(1))) if m else None


def _read_ethtool_counters(iface: str) -> dict[str, int]:
    if not shutil.which("ethtool"):
        return {}
    proc = subprocess.run(
        ["ethtool", "-S", iface],
        capture_output=True,
        text=True,
        timeout=5,
    )
    if proc.returncode != 0:
        return {}
    counters = {"pfc_pause_frames": 0, "ecn_marked_packets": 0, "cnp_frames": 0}
    for line in proc.stdout.splitlines():
        low = line.lower()
        nums = re.findall(r"(\d+)$", line.strip())
        if not nums:
            continue
        val = int(nums[-1])
        if "pfc" in low and "pause" in low:
            counters["pfc_pause_frames"] += val
        elif "ecn" in low:
            counters["ecn_marked_packets"] += val
        elif "cnp" in low:
            counters["cnp_frames"] += val
    return counters


def collect_hil_capture(
    *,
    cluster_id: str,
    iface: str,
    nic_serials: list[str],
    workload_trace_sha256: str,
    genome_sha256: str,
    operator_id: str,
    hmac_secret: str | None = None,
    dry_run_emulated: bool = False,
) -> dict[str, Any]:
    if dry_run_emulated:
        counters = {"pfc_pause_frames": 0, "ecn_marked_packets": 4, "cnp_frames": 0}
        ptp_ns = 44.0
        evidence_posture = "Emulated"
    else:
        counters = _read_ethtool_counters(iface) or {"pfc_pause_frames": 0, "ecn_marked_packets": 0, "cnp_frames": 0}
        ptp_ns = _read_ptp_offset_ns()
        if ptp_ns is None:
            ptp_ns = 9999.0  # Fail closed if pmc/ptp4l is unavailable
        evidence_posture = "HardwareCapture"

    sw_sha = sha256_canonical(counters)
    sig = ""
    if hmac_secret and not dry_run_emulated:
        sig = sign_airlock_receipt(
            cluster_id=cluster_id,
            nic_serials=tuple(nic_serials),
            switch_telemetry_sha256=sw_sha,
            ptp_sync_offset_ns=ptp_ns,
            workload_trace_sha256=workload_trace_sha256,
            operator_id=operator_id,
            genome_sha256=genome_sha256,
            hmac_secret=hmac_secret,
        )

    return {
        "schema_version": "comatrix-hil-capture.v1",
        "capture_mode": evidence_posture,
        "eligible_for_measured": (not dry_run_emulated and ptp_ns <= 250.0 and bool(sig)),
        "cluster_id": cluster_id,
        "interface": iface,
        "nic_serials": nic_serials,
        "switch_counters": counters,
        "switch_telemetry_sha256": sw_sha,
        "ptp_sync_offset_ns": ptp_ns,
        "workload_trace_sha256": workload_trace_sha256,
        "genome_sha256": genome_sha256,
        "operator_id": operator_id,
        "operator_signature_hmac": sig,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="CoMatrix Linux HIL Telemetry Collector")
    parser.add_argument("--cluster-id", default="lab-pod-01")
    parser.add_argument("--iface", default="eth0")
    parser.add_argument("--nic-serials", default="BF3-LAB-001,BF3-LAB-002")
    parser.add_argument("--workload-sha", default="a" * 64)
    parser.add_argument("--genome-sha", default="b" * 64)
    parser.add_argument("--operator-id", default="hil-operator")
    parser.add_argument("--secret", default=None)
    parser.add_argument("--dry-run-emulated", action="store_true")
    parser.add_argument("--out", default=None)
    args = parser.parse_args(argv)

    payload = collect_hil_capture(
        cluster_id=args.cluster_id,
        iface=args.iface,
        nic_serials=[s.strip() for s in args.nic_serials.split(",") if s.strip()],
        workload_trace_sha256=args.workload_sha,
        genome_sha256=args.genome_sha,
        operator_id=args.operator_id,
        hmac_secret=args.secret,
        dry_run_emulated=args.dry_run_emulated,
    )
    rendered = json.dumps(payload, indent=2) + "\n"
    if args.out:
        Path(args.out).write_text(rendered, encoding="utf-8")
    else:
        print(rendered)
    return 0


if __name__ == "__main__":
    sys.exit(main())
