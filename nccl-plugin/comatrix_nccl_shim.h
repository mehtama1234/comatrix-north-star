/*
 * CoMatrix North Star (Horizon A / v2.0.0)
 * Zero-Malloc C99 Collective Interception Shim (NCCL / RCCL / NIXL)
 * Default mode: shadow_only = 1 (physical_execution_authorized = false).
 */
#ifndef COMATRIX_NCCL_SHIM_H
#define COMATRIX_NCCL_SHIM_H

#include <stdint.h>
#include <stddef.h>

typedef enum {
    COMATRIX_OP_ALLREDUCE = 0,
    COMATRIX_OP_MOE_ALL_TO_ALL = 1,
    COMATRIX_OP_NIXL_KV_CACHE = 2
} comatrix_collective_op_t;

typedef struct {
    uint16_t src_gpu;
    uint16_t dst_gpu;
    uint16_t rack_id;
    uint32_t payload_bytes;
    comatrix_collective_op_t op;
} comatrix_comm_req_t;

typedef struct {
    uint64_t epoch_ptp_ns;
    uint64_t release_ptp_ns;
    uint32_t slot_ns;
    uint8_t  shadow_only;
    uint8_t  ptp_halt_triggered;
} comatrix_pace_decision_t;

comatrix_pace_decision_t comatrix_shim_pace_request(
    uint64_t epoch_ptp_ns,
    uint64_t dst_next_free_ns,
    uint32_t slot_ns,
    uint32_t phase_groups,
    uint32_t phase_stagger_ns,
    double   ptp_offset_ns,
    uint8_t  shadow_only,
    const comatrix_comm_req_t *req
);

#endif /* COMATRIX_NCCL_SHIM_H */
