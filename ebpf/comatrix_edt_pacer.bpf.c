/*
 * CoMatrix North Star (Horizon A / v2.0.0)
 * Linux TC clsact eBPF Earliest Departure Time (EDT / SO_TXTIME) Deterministic Fabric Pacer
 *
 * Stamps monotonic nanosecond release timestamps directly into skb->tstamp based on
 * destination GPU slot reservation + Sense-to-Silicon rack di/dt phase staggering.
 * Requires Linux kernel >= 5.10 with FQ qdisc (tc qdisc add dev eth0 root fq).
 */
#ifndef __COMATRIX_EDT_PACER_BPF_C__
#define __COMATRIX_EDT_PACER_BPF_C__

#include <stdint.h>

#define COMATRIX_MAX_DESTS 1024u
#define COMATRIX_DEFAULT_SLOT_NS 1600u
#define COMATRIX_PHASE_GROUPS 4u
#define COMATRIX_PHASE_STAGGER_NS 20000u

/* Mirror of BPF map value stored per destination GPU endpoint */
struct comatrix_dst_slot_state {
    uint64_t next_free_ns;
    uint32_t slot_duration_ns;
    uint32_t rack_id;
    uint64_t paced_packets;
    uint64_t shadow_only; /* 1 = shadow advisory mode (default), 0 = active pacing */
};

/*
 * Pure deterministic EDT timestamp calculation shared between eBPF TC hook
 * and userspace shadow verifier (zero dynamic allocation, O(1) bounded execution).
 */
static inline uint64_t comatrix_edt_assign_tstamp_ns(
    uint64_t now_ns,
    struct comatrix_dst_slot_state *st
) {
    uint64_t phase_offset_ns =
        (uint64_t)(st->rack_id % COMATRIX_PHASE_GROUPS) * (uint64_t)COMATRIX_PHASE_STAGGER_NS;
    uint64_t earliest_ns = now_ns + phase_offset_ns;
    uint64_t assigned_ns = (st->next_free_ns > earliest_ns) ? st->next_free_ns : earliest_ns;
    uint32_t slot_ns = (st->slot_duration_ns > 0u) ? st->slot_duration_ns : COMATRIX_DEFAULT_SLOT_NS;

    st->next_free_ns = assigned_ns + (uint64_t)slot_ns;
    st->paced_packets += 1ULL;
    return assigned_ns;
}

#ifdef __BPF__
/* Real BPF TC clsact entrypoint when compiled with clang -target bpf -O2 */
#include <linux/bpf.h>
#include <linux/pkt_cls.h>
#include <bpf/bpf_helpers.h>

struct {
    __uint(type, BPF_MAP_TYPE_ARRAY);
    __uint(max_entries, COMATRIX_MAX_DESTS);
    __type(key, uint32_t);
    __type(value, struct comatrix_dst_slot_state);
} comatrix_slot_map SEC(".maps");

SEC("tc")
int comatrix_tc_edt_pacer(struct __sk_buff *skb) {
    uint32_t dst_key = skb->mark & (COMATRIX_MAX_DESTS - 1u);
    struct comatrix_dst_slot_state *st = bpf_map_lookup_elem(&comatrix_slot_map, &dst_key);
    if (!st) {
        return TC_ACT_OK;
    }
    uint64_t now_ns = bpf_ktime_get_tai_ns();
    uint64_t target_ns = comatrix_edt_assign_tstamp_ns(now_ns, st);
    if (!st->shadow_only) {
        skb->tstamp = target_ns;
    }
    return TC_ACT_OK;
}

char _license[] SEC("license") = "Dual BSD/GPL";
#endif /* __BPF__ */

#endif /* __COMATRIX_EDT_PACER_BPF_C__ */
