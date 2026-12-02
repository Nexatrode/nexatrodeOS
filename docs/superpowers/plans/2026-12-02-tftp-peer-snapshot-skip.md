# TFTP Peer Snapshot Skip Implementation Plan

> Execute inline using superpowers:executing-plans; user question opt-out persists.

**Goal:** skip provably unchanged TFTP bookkeeping while retaining physical-operation checks and show actual skip outcomes.
**Architecture:** bounded CPU-only derivation and installed-state comparison; old refresh fallback; existing ELF-scoped counters and pure renderer.
**Tech Stack:** Rust Session/Adapter/Owner, checked Fake FIFO, native AArch64 proof scripts.
**Spec:** docs/superpowers/specs/2026-12-02-tftp-peer-snapshot-skip-design.md

## Global Constraints

Main; no device commands; preserve all previous images and workspaces. No clocks/callbacks/device IO on the exact no-op branch. All transport FIFO/fault/grant/credit checks unchanged. Resolve handles every time. Session validity plus full ordered metadata equality required. Invalid preflight falls back through the old fresh gate. Selected stack >=262144 with existing exclusions. Parent135artifacts preserved. One final fresh review and one combined Important fix pass; no re-review.

## Review Focus

- Identical addresses with different kind/firmware status must refresh; tests flip one field at a time.
- Opaque stale/foreign/released handles cannot qualify using cached addresses; live resolution and fault-precedence tests.
- First empty install/reset must not skip merely because arrays are empty; valid-bit and generation tests.
- No-op return cannot authorize a later physical operation; inject faults after skip and at subsequent receive/write boundaries.
- Scoped counter freeze/error/overflow and stack growth must remain explicit; actual Adapter/Owner, budget and framebuffer tests.

### Task 1: exact no-op bookkeeping skip and verified image

**Files:** new rust/src/qcom_fifo_peer_snapshot.rs, rust/src/pixel_mpss_elf_peer_snapshot.rs; tagged Cargo/Session/FIFO/Owner/sample-model/dispatcher hooks; tests/sunfish_tftp_peer_snapshot_cases.rs, tests/sunfish_peer_snapshot_source_test.py, tests/sunfish_peer_snapshot_panel_test.py; docs/sunfish-tftp-peer-snapshot-skip.md.
**Interfaces:** new refresh_tftp_peer_snapshot_if_changed(generation,held,retained,previous)->Result<Option<snapshot>,Error>; immutable Session metadata equality; sample watch [u32;4] counters TRY/SKIP/REFRESH/BAD, scope overflow.

- [x] Write actual checked unchanged-snapshot regression against the old path, observe functional RED; add lifecycle/field/fault/Owner tests.
- [x] Implement CPU derivation and exact no-op branch, fallback, feature/Owner wiring and scoped counters; tests GREEN and policy mutants rejected.
- [x] Add physical panel fixture and source inverse; observe RED then GREEN, framebuffer mutants rejected.
- [x] Full suites, legacy16 normal/state/parent streams plus dedicated changed/no-op Owner/Adapter integration; native build and selected stack pass.
- [ ] One fresh final source review, one combined Important fix pass with RED/GREEN evidence; record rulings and minors.
- Final delivery gate: package,304capability negatives,SDK reproduction, commit/pushmain, clean committed ELF identity, preserve135parent artifacts, seal and independent verify before manual fastboot command.
