# Storage Gap and TX4 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: execute inline with superpowers:executing-plans; user opted out of questions and requested main.

**Goal:** Attribute interburst runtime work while preserving exact TX4 writer evidence in one verified image.
**Architecture:** Fixed cumulative phase counters feed per-request adjacent-step deltas through a pure Owner setter. Reuse existing clocks and all retained TX4 producer state. No scheduling/policy change.
**Tech Stack:** no_std Rust fixed arrays; real Owner/native/wire/physical fixtures; source inverses and private image/provenance controllers.
**Spec:** docs/superpowers/specs/2026-12-04-storage-gap-tx4-design.md

## Global Constraints

BASE3849d3f898b86d60e65a8e17c6ea3fe3df5ccd78. Parent native-startup-storage-costs-v1 immutable. No device actions, allocations, extra clock/status/FIFO/shared I/O, new authority, scheduling/copy/fence/grant/credit/check changes. Two steps/128KiB unchanged. Fixed12requests/16vectors/40headers with explicit omissions. Missing/saturated/overlap/reset data unknown. Selected stack>=262144 with same scope/mapping. Main/push and preserve workspaces per user preference.

## Review Focus

- Invalid, overlapping, missing and saturated service spans never become measured zero, double-counted durations or negative residuals; subsequent healthy scopes retain usable evidence.
- Adjacent metadata stays with the exact authenticated storage handle through failed begin/binding, backpressure, missing intermediate snapshots, freeze/reuse and stopped reentry.
- Actual runtime hooks reuse every original clock call and operation order, correctly classify taken IPA/TFTP/painting paths and add no hardware or transport effect on success or failure.
- Physical40headers, all32bit gates, missing/ambiguous storage target, wrong TX4 pair/publication/peer, missing type6 payload and both framebuffer halves stay truthful.
- Parent/off feature closures, exact source recovery, complete actual protocol/storage parity, expanded stack and immutable nested evidence agree with fresh committed packed revision/SDK/capability identity.

### Task 1: scoped runtime work and verified image

**Files:** new rust/src/sunfish_storage_gap_work.rs and pixel_mpss_storage_gap_tx4.rs; tagged Capture/Owner/runtime/Cargo/display hooks; pure/actual Owner/runtime/physical/source tests; guide and private controllers; supplementary native stack audit.
**Interfaces:** gap_work::{Counters,Snapshot,Delta,GapWork}; Counters.record(slot,start,end),snapshot; GapWork.step(Option<Snapshot>),delta; Owner.set_storage_runtime_snapshot; Capture.gap_step(exact_handle,snapshot). Runtime feeds snapshots before unchanged burst.

- [ ] RED pure model, actual metadata/burst/fault/freeze fixtures, runtime clock/order integration and physical predecessor/absent/pair/header tests.
- [ ] Implement minimal fixed measurement and display; compare exact prior source/clock/I/O order; GREEN focus tests.
- [ ] Full enabled/off suites, fresh model/Owner/runtime/physical controls, normal/state/parent/private/actual-storage parity and source contracts.
- [ ] Native ELF, expanded selected stack/frame/codegen and physical render inspection; preserve immutable parent and nested inputs.
- [ ] One fresh final review; one combined Important RED→GREEN pass; ledger rulings/deferred minors.
- [ ] Commit/push, clean release root byte identity, fresh304capability/SDK8NC/whole-loader/boot audits, seal and independent final verification.

Expected: native-storage-gap-tx4-v1/verify-final.py succeeds; give serial02281FQC200058 temporary fastboot boot command and STORAGE GAP AND TX4 panel title. No device actions.
