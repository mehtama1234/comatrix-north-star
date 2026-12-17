"""Hardware-in-Loop (HIL) Telemetry Ingestion & 6-Mark Measured Airlock Bridge (Layer 4)."""

from __future__ import annotations

from typing import Any

from comatrix_contracts import (
    AirlockRejectionError,
    MeasuredAirlockReceipt,
    promote_measured,
    sha256_canonical,
)


def ingest_hil_capture(
    capture: dict[str, Any],
    *,
    hmac_secret: str,
    max_ptp_offset_ns: float = 250.0,
) -> dict[str, Any]:
    """Parse SmartNIC/switch RDMA counters + ptp4l offsets and run the fail-closed 6-mark airlock."""
    counters = capture.get("switch_counters") or {}
    pfc_pauses = int(counters.get("pfc_pause_frames", 0))
    ecn_marks = int(counters.get("ecn_marked_packets", 0))
    cnp_frames = int(counters.get("cnp_frames", 0))
    ptp_offset_ns = float(capture.get("ptp_sync_offset_ns", 9999.0))

    # Compute deterministic SHA-256 over raw counters if not pre-supplied
    sw_sha = str(capture.get("switch_telemetry_sha256") or sha256_canonical(counters))
    wl_sha = str(capture.get("workload_trace_sha256") or "")

    receipt = MeasuredAirlockReceipt(
        cluster_id=str(capture.get("cluster_id", "")),
        nic_serials=tuple(capture.get("nic_serials") or ()),
        switch_telemetry_sha256=sw_sha,
        ptp_sync_offset_ns=ptp_offset_ns,
        workload_trace_sha256=wl_sha,
        operator_id=str(capture.get("operator_id", "")),
        operator_signature_hmac=str(capture.get("operator_signature_hmac", "")),
        genome_sha256=str(capture.get("genome_sha256", "")),
    )

    try:
        promoted = promote_measured(
            receipt, hmac_secret=hmac_secret, max_ptp_offset_ns=max_ptp_offset_ns
        )
        return {
            "status": "promoted_to_measured",
            "airlock_passed": True,
            "promotion": promoted,
            "rdma_health": {
                "pfc_pause_frames": pfc_pauses,
                "ecn_marked_packets": ecn_marks,
                "cnp_frames": cnp_frames,
                "zero_pfc_storm": pfc_pauses == 0,
            },
            "remediation": [],
        }
    except AirlockRejectionError as exc:
        reasons = [r.strip() for r in str(exc).split(";") if r.strip()]
        return {
            "status": "rejected_fail_closed",
            "airlock_passed": False,
            "evidence_label": "Simulated",
            "eligible_for_measured": False,
            "rejection_reasons": reasons,
            "rdma_health": {
                "pfc_pause_frames": pfc_pauses,
                "ecn_marked_packets": ecn_marks,
                "cnp_frames": cnp_frames,
                "zero_pfc_storm": pfc_pauses == 0,
            },
            "remediation": [
                "Ensure PTP daemon (ptp4l) offset is <= 250 ns before capture.",
                "Attach all 6 hardware marks with valid operator HMAC-SHA256 signature.",
            ],
        }
