# Storage Begin Paint Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: inline superpowers:executing-plans; user already opted out of questions and authorized main/push/preservation.

**Goal:** Prevent the startup redraw from bypassing the storage/quiet presentation gate.
**Architecture:** One helper owns existing full-paint admission; normal begin and notified paths share it. Keep error display immediate; no protocol policy change.
**Tech Stack:** no_std Rust; extracted actual begin/helper and real Gate/quiet tests; existing transport/storage/native/physical verification.
**Spec:** docs/superpowers/specs/2026-12-04-storage-begin-paint-design.md

## Global Constraints

BASEdbfe569bc43131c27a03b81809e5227a08d70df8. Preserve all prior profiles/workspaces, no device actions. No allocation/new clock API/hardware or Owner query/storage/FIFO/grant/credit/writer/mapping changes. One quiet decision per full request, exact default-off inverse. Selected stack>=262144 within5MiB with TLS/indirect/unrelated exclusions. Feature sunfish-storage-begin-paint inherits sunfish-storage-defer-paint; title STORAGE BEGIN DEFER. Main/push as authorized.

## Review Focus

- Promotion can start storage before begin returns; normal startup must not redraw then.
- Direct fatal startup errors and failures during pending-badge processing still display immediately.
- Quiet-denied debt survives to completion/5s expiry/error without another report change; no nested gate consumes permission twice.
- Missing report/non-Service opening/idle service retain visible startup; live router/storage busy still defer, with one settled redraw.
- Callback and startup use the same actual helper; source recovery and fresh packed provenance remain exact.

### Task 1: share full-paint admission and deliver verified image

**Files:** tagged child in rust/Cargo.toml; helper and begin/notified routes in rust/src/pixel_mpss_runtime.rs; tagged title in rust/src/pixel_mpss_storage_gap_tx4.rs; tests/sunfish_storage_begin_test.py, source and panel wrappers; compose tests/sunfish_storage_paint_source_test.py; docs/sunfish-storage-begin-paint.md; private controllers.
**Interfaces:** request_full_show(&mut self,display:&Display,repaint:bool), existing registry_display_busy/Gate.request_full/full/OackPaintGate.allow/timed_show. No new field or public protocol API.

- [ ] Write actual begin reproduction and source inverse/feature assertions; run RED (active startup still paints).
- [ ] Extract existing full admission into one helper; route begin/notified; GREEN active/idle/error/quiet cases and old tests.
- [ ] Full enabled/off Core/Owner/IRQ/models, current/parent/off16protocol+3storage schedules, private replay, retained49controls plus new begin controls, source/runtime/physical proofs.
- [ ] Native build, selected stack/frame/codegen and physical inspection; one final whole-change review, one Important RED→GREEN pass if needed.
- [ ] Commit/push, clean byte identity, fresh304capability/SDK8NC/loader/boot audits, seal and independent final verifier.

Expected: native-storage-begin-paint-v1/verify-final.py passes; give manual temporary cold fastboot boot command for02281FQC200058. No device action.
