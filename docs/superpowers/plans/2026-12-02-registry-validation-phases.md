# Registry Validation Phases Implementation Plan

> **For agentic workers:** Use superpowers:executing-plans inline. User question opt-out and main/push authorization persist.

**Goal:** distinguish extra protocol work from native validation phase costs.
**Architecture:** bounded pure aggregate, reuse existing Native stage callbacks, exact existing registry scope, standalone projection preserving40headers.
**Tech Stack:** Rust/Python/native build and sealed delivery.
**Spec:** docs/superpowers/specs/2026-12-02-registry-validation-phases-design.md

## Global Constraints

No devices; preserve157parent artifacts and prior workspaces. All physical checks, grant order and credits intact. Diagnostics never authorize actions. No inferred zero for partial/faulted/clockless data. Exact source recovery against8e34ef167797c0ce461ecfbe43a5aac952b1ec00. Stack>=262144 selected scope. One fresh review; at most one Important fix pass, no re-review.

## Review Focus

- Registry phase clock versus WRQ clock overlap: preserve original capture, invalidate incompatible clocks.
- Gate faults/panics and partial stages stay authoritative; observer data cannot bypass or reset quarantine.
- Aggregates partition pre/post envelopes, reject regression/overflow, freeze at matching arm, no publication-window relabeling.
- QRTR counters retain evicted metadata, RX-only, explicit unknown/other and saturation; header ordering unchanged.
- Added persistent fields/local callbacks fit measured native stack; actual capture/panel scope and image source/hash proofs hold.

### Task 1: scoped validation diagnostic and verified image

**Files:** qcom_registry_domain_costs.rs (pure aggregate/tests); tagged qcom_glink_fifo/owner/native/work and Cargo/dispatcher; pixel_mpss_registry_validation_phases.rs; physical/source tests; docs guide.
**Interfaces:** RegistryDomainCosts begin/finish/record/note_fault; immutable getter through Io/Adapter/Owner; raw-work QRTR histogram.

- [ ] Model RED on missing accumulation; GREEN tests partition, invalid/fault/overflow/regression/freeze/clockless.
- [ ] Wire existing stage capture; preserve disabled source exactly; test full native fault/protocol suites and QRTR retention.
- [ ] Physical fixture RED→GREEN and functional mutants; full Owner/IRQ/Core/model/off suites and16normal/state/parent streams.
- [ ] Build native; inspect phases/frame/stack; package304capability/SDK8Normal-NC and clean committed ELF identity.
- [ ] One fresh final review; resolve Important once with RED→GREEN/full suite. Commit/push main; seal157parent/final independent verification.

Expected final command: python3 .cache/sunfish-native-wifi/private/native-registry-validation-phases-v1/verify-final.py → all_checks_passed true.
