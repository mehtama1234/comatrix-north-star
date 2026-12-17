# ADR-0005: Fail-Closed `Measured` Airlock & Two-Room Public/NDA Customer Portal

**In short.** All simulations and emulations are hard-locked to non-`Measured` labels. Only a 6-mark physical cluster/NIC telemetry capture receipt passing the server-side fail-closed airlock may be promoted to `Measured`. Public showcases and customer NDA cluster replays are strictly separated into two rooms.

- **Status:** Accepted
- **Date:** 2026-12-16
- **Deciders:** Epistemic Integrity, Security & Commercial GTM
- **Enforcing CI Check:** `tests/test_contracts_and_airlock.py` & `tests/test_portal_and_mcp.py`

## Context
Adapted from `ai-hardware-analysis` ADR-002 and `silicon-startup-factory` ADR-002. Frontier Labs, Hyperscalers, and Neoclouds require absolute honesty separating illustrative/simulated projections from physical cluster measurements, alongside strict confidentiality for customer cluster topologies and workload traces.

## Decision
1. **Explicit Evidence Labels:** Every metric packet carries an `EvidenceLabel`: `Measured`, `Simulated`, `Modeled target`, `Estimated`, `Illustrative`, `Not run yet`, or `Not installed`.
2. **Fail-Closed `Measured` Airlock (`promote_measured()`):**
   - Pre-silicon/simulation outputs are hard-locked to `eligible_for_measured = False`.
   - Promotion to `Measured` requires a `MeasuredAirlockReceipt` containing all 6 physical verification marks:
     1. `cluster_id` (physical cluster identifier)
     2. `nic_serials` (non-empty list of hardware NIC/switch serial numbers)
     3. `switch_telemetry_sha256` (64-hex SHA-256 of raw hardware counter dump)
     4. `ptp_sync_offset_ns` (hardware PTP/IEEE-1588 sync proof `<= 250 ns`)
     5. `workload_trace_sha256` (64-hex SHA-256 of executed workload)
     6. `operator_signature_hmac` (verified operator sign-off)
   - Missing or malformed marks fail closed with `AirlockRejectionError`.
3. **Two-Room Customer Portal (`packages/comatrix_portal/`):**
   - **Room 1 (Public Showcase `/` & `/deck`):** Interactive before/after 64-GPU cluster simulator, architecture narrative, and 16:9 investor/partner deck with zero customer NDA telemetry and explicit `Simulated` / `Illustrative` badges.
   - **Room 2 (NDA Workbench `/nda` & `/api/nda/dossier.zip`):** Bearer-token-protected enclave (`X-Robots-Tag: noindex, nofollow`) for uploading/replaying customer cluster topologies, running shadow diffs, and downloading a cryptographically signed `.zip` proof dossier.

## Alternatives Considered
- **Single public dashboard with toggle flags:** Rejected; risks accidental NDA data leakage and epistemic confusion.

## Consequences
- Eliminates credibility risk during technical diligence with Frontier Labs and Hyperscalers.

## Verification
- `tests/test_contracts_and_airlock.py`
- `tests/test_portal_and_mcp.py`
