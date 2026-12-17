/*
 * CoMatrix North Star (Horizon A / v2.0.0)
 * Zero-Malloc C99 Collective Interception Shim Implementation
 */
#include "comatrix_nccl_shim.h"

#define COMATRIX_MAX_PTP_OFFSET_NS 250.0

comatrix_pace_decision_t comatrix_shim_pace_request(
    uint64_t epoch_ptp_ns,
    uint64_t dst_next_free_ns,
    uint32_t slot_ns,
    uint32_t phase_groups,
    uint32_t phase_stagger_ns,
    double   ptp_offset_ns,
    uint8_t  shadow_only,
    const comatrix_comm_req_t *req
) {
    comatrix_pace_decision_t dec;
    dec.epoch_ptp_ns = epoch_ptp_ns;
    dec.slot_ns = (slot_ns > 0u) ? slot_ns : 1600u;
    dec.shadow_only = shadow_only;
    dec.ptp_halt_triggered = 0u;

    /* Fail-closed PTP drift guard (> 250 ns forces shadow mode & halt flag) */
    if (!req || ptp_offset_ns < 0.0 || ptp_offset_ns > COMATRIX_MAX_PTP_OFFSET_NS) {
        dec.ptp_halt_triggered = 1u;
        dec.shadow_only = 1u;
        dec.release_ptp_ns = epoch_ptp_ns;
        return dec;
    }

    uint32_t groups = (phase_groups > 0u) ? phase_groups : 1u;
    uint64_t rack_offset_ns = (uint64_t)(req->rack_id % groups) * (uint64_t)phase_stagger_ns;
    uint64_t earliest_ns = epoch_ptp_ns + rack_offset_ns;
    dec.release_ptp_ns = (dst_next_free_ns > earliest_ns) ? dst_next_free_ns : earliest_ns;
    return dec;
}
