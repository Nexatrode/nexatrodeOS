# Startup Storage Costs Implementation Plan

> **For agentic workers:** Execute inline via superpowers:executing-plans; user has opted out of questions and requested main.

**Goal:** attribute remaining storage delay and expose exact existing ELF admission gates in one verified temporary image.
**Architecture:** bounded native operation counters and per-request serial step snapshots; new read-only view reuses existing ELF admission journal. No policy, access-width, barrier or scheduling change.
**Tech Stack:** no_std Rust fixed state; actual Owner/native memory/FIFO fixtures, physical renderer, Python source/provenance/native audits.
**Spec:** docs/superpowers/specs/2026-12-03-startup-storage-costs-design.md

## Global Constraints

BASEce9a90ef5b9df5b1d469ae2f0bfeb6f3c0d531a0. Parent native-storage-startup-ledger-v1 immutable. No device actions, new memory authority, allocations, payload hashing, extra shared I/O or check/grant/credit changes. Existing bytewise copy/barriers,128KiB chunks/two-step burst preserved. Twelve capture records and sixteen vectors retained; explicit omissions. Unknown timing/counters must stay unknown. Selected stack >=262144headroom with existing exclusions/mapping. Work on main/push and preserve workspaces per user preference.

## Review Focus

- Unsupported/missing clocks, regressions, pending operations, failed/partial calls and saturated counters never produce valid zero durations or successful byte counts.
- Before/after cost snapshots and step intervals stay with the exact live request across retries, close, error and opaque handle reuse; frozen records do not accrue unrelated work.
- Native wrappers preserve every original span check, volatile byte access and barrier/order on success and error; metadata configuration causes no device effect.
- All twelve record rows/eight ELF ledger slots, omissions, full-width identities/64bit bytes and missing-versus-empty states are physically represented on both buffers.
- Feature-off builds, exact parent source recovery, full actual-storage protocol/I/O parity, selected stack, immutable nested parent evidence and fresh packed-source/SDK/revision identity hold for the delivered image.

### Task 1: bounded measurement and verified image

**Files:** new rust/src/sunfish_rmtfs_startup_costs.rs, sunfish_rmtfs_native_costs.rs, pixel_mpss_storage_costs.rs; tagged Io/native/resource/server/Owner/capture/Cargo/display hooks; new model/native/Owner/physical/source tests; composed storage contract; guide and private controllers.
**Interfaces:** costs::Snapshot/Counter/StepCosts; Io::{set_startup_cost_clock,startup_costs} default unsupported; Server delegates metadata; Capture::cost_step exact live handle. New runtime view uses retained storage/ELF getters only.

- [ ] Write counter/native/Owner/physical acceptance tests; observe missing API/predecessor behavior RED.
- [ ] Implement model and hooks; test failure/no-clock/reuse/freeze/overflow and operation parity GREEN.
- [ ] Run full enabled/off/Core/model suites; actual three-way9request storage and16normal/state streams, fresh functional controls and exact private replay; compare local Linux/Android prerequisite notes.
- [ ] Build native ELF and selected stack/frame/codegen proofs; render/inspect physical panel and preserve sealed parent artifacts.
- [ ] One fresh final review, one combined Important RED→GREEN pass; ledger rulings and deferred minors.
- [ ] Commit/push main, clean release root compile byteidentity; pack/304capability/SDK8NC/boot audits; seal and independent verification.

Expected: native-startup-storage-costs-v1/verify-final.py passes all checks with no device actions; provide exact serial-scoped fastboot boot command and STORAGE COSTS AND ELF title.
