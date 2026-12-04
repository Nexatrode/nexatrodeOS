# Storage Paint Deferral Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: execute inline with superpowers:executing-plans; user opted out of questions, main/push and workspace preservation authorized.

**Goal:** Remove ordinary framebuffer work from active storage transfers while retaining settled/error display and all protocol checks.
**Architecture:** Extend existing Services-stage registry busy predicate using cached rmtfs_report.active_request; existing presentation Gate retains debt. No transport change.
**Tech Stack:** no_std Rust; extracted actual runtime/Gate tests, existing real Owner/Core/native/storage and physical fixtures.
**Spec:** docs/superpowers/specs/2026-12-04-storage-paint-defer-design.md

## Global Constraints

BASE05afdc4bce9f5319835580bd127bcaf15d730b09. Preserve parent native-storage-gap-tx4-v1, all older profiles/workspaces. No device actions, allocations, new clock API/status/shared I/O, new authority, burst/copy/FIFO/grant/credit/writer changes. Feature default off, title STORAGE PAINT DEFER. Selected direct-path stack>=262144 with same5MiB mapping and explicit exclusions. Source inverse restores05afdc4b and composes prior inverses. Main/push per user request.

## Review Focus

- Active request with router continuation clear still defers ordinary paint; completed report resumes one full redraw.
- Error render remains immediate even if cached active flag persists after a failed transfer.
- Missing report and non-Service stages cannot suppress startup/settled display; old router busy behavior remains.
- Progress/checkpoint/old quiet gate ordering and debt retention survive footer and full render paths.
- Feature-off source/protocol identity and fresh packed committed image/SDK/authority/selected stack provenance remain honest.

### Task 1: defer active-storage paint and deliver verified image

**Files:** rust/Cargo.toml; tagged predicate and quiet-admission composition in rust/src/pixel_mpss_runtime.rs; tagged Gate.request_full in rust/src/pixel_mpss_registry_paint.rs; tagged title in rust/src/pixel_mpss_storage_gap_tx4.rs; new tests/sunfish_storage_paint_test.py and sunfish_storage_paint_source_test.py; compose tests/sunfish_storage_gap_source_test.py; docs/sunfish-storage-paint-defer.md and private controllers.
**Interfaces:** existing registry_display_busy()->bool, Gate.progress/full, cached RMTFS Report.active_request. No new public type or protocol method.

- [ ] Write actual predicate/Gate/progress behavioral cases and default-off inverse; run RED showing active-storage paint admitted.
- [ ] Add minimal opt-in busy term/title; GREEN focus and old presentation tests.
- [ ] Full enabled/off tests and actual parent/on/off storage/protocol streams; new behavioral mutants and retained gap runtime/physical/source checks; preserve private/parent evidence.
- [ ] Build native; inspect panel; selected stack/frame/codegen gates; one final whole-change review and one combined Important RED→GREEN pass if required.
- [ ] Commit/push; clean byte-identical root build; fresh loader/SDK/8NC/304capability/boot checks; bind/seal and independent final verification.

Expected: native-storage-paint-defer-v1/verify-final.py succeeds, then give serial02281FQC200058 manual temporary fastboot boot command. No Pixel actions before this gate.
