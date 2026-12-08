# ELF Admission Domain Phases Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans.

**Goal:** Explain the exact first ELF request's prequeue wait without changing transport policy, and deliver a verified image.
**Architecture:** Separate bounded CPU-only admission observer, actual Native validation endpoints and counter snapshots, immutable exact request watch, independently rendered selected panel; retain receipt and WRQ observers.
**Tech Stack:** Rust no_std native and real owner/adapter fixtures, Python source/panel/proof gates, pinned AArch64 SDK.
**Spec:** docs/superpowers/specs/2026-12-07-elf-admission-domain-phases-design.md

## Global Constraints
BASEf2c2eefb069ac3306580dee4f5803a35b3ff82e6. Default-off leaf depends on sunfish-elf-zero-table-groups. No protocol/FIFO/grant/credit/fault/route/table/memory-attribute changes. No device commands. Main/push/preserve/inline authorization persists; omit design questions.8192-operation diagnostic cap; invalid data stays unknown. New native frame5MiB, selected headroom>=262144, exclusions retained. Unique .wifi/releases/native-elf-admission-domain-phases-v1, title ELF ADMISSION PHASES, parent immutable zero-table release. No speed/connection claim before device evidence.

## Review Focus
- Foreign, duplicate, stale-generation, failed-queue and reset lifecycle must not open/reset/finish the exact first ELF's watch or retire any authority.
- Saturation/clock absence/regression/faults/counter mismatch must stop or invalidate only diagnostics, and coexist with WRQ/registry/receipt captures.
- Whole-operation containment and counting must cover the actual checked calls, with no mixed clocks or double-counted phases.
- Both framebuffers must show the selected full-width new fields and meaningful unknowns without old caller glyphs surviving a redraw.
- Current saved binaries, named mutations, selected native/stack/package and complete parent evidence must be authenticated by both final consumers; no disposable cache dependencies.

### Task 1: Bounded exact-request admission capture
**Files:** create rust/src/qcom_elf_admission_domain.rs, rust/src/qcom_fifo_elf_admission_domain.rs, tests/sunfish_elf_admission_domain_cases.rs, tests/sunfish_elf_admission_domain_test.py, tests/sunfish_elf_admission_domain_source_test.py; modify Cargo.toml, qcom_glink_fifo.rs, qcom_glink_qmi.rs, qcom_modem_owner.rs, sunfish_mpss_linux_transport_native.rs, actual Native/FIFO test fixtures and ancestor inverses.
**Interfaces:** AdmissionDomainCosts (begin/active/finish/reset/record/close_outer/note_fault/snapshot/saturated); AdmissionDomainSummary (elapsed, counter deltas, coverage, numeric); Adapter begin/finish exact h and existing marker, snapshot; Io begin/finish/reset/costs; Owner forwards summary and invokes begin after received counter copy and finish only after matching successful queue.
- [ ] Write pure model tests for complete partition, zero-duration known, unknown/fault/overflow/counter mismatch and8192cap; see missing helper RED, implement GREEN.
- [ ] Write actual Adapter/Owner lifecycle tests for first ELF, duplicate/foreign/failure/queued/receipt/reset and wrap cases; observe intended RED and GREEN. Use exact request binding and no device reads.
- [ ] Extend actual native observed/run fixture for earlier capture, coexistence, containment and result/fault preservation. RED→GREEN; record baseline counter-copy ordering.
- [ ] Add exact f2 source-off recovery, update ancestor inverses/inventories, run current owner/IRQ/Core and source/model/native tests. Build selected native candidate and inspect actual new paths/stack before accepting. Commit; task-done whole task.

### Task 2: Selected admission panel and durable verified release
**Files:** create rust/src/pixel_mpss_elf_admission_domain.rs, tests/sunfish_elf_admission_domain_panel_test.py, docs/sunfish-elf-admission-domain-phases.md; modify actual selected receipt entry; new private release controllers.
**Interfaces:** consume exact Summary plus independent old ELF costs, existing admission ledger/footer; retain all captured data though32callers are not selected on this screen.
- [ ] Independent raster fixture exercises actual selected entry, bothframes, high/unknown/counter/overflow/cap/boundary fields, old glyph clearing and startup/footer. See missing/wrong entry RED then GREEN.
- [ ] Clone immutable parent safely to unique profile; keep canonical13inputs, old domain/zero controls and stronger executable reproduction, add actual current admission model/lifecycle/native/panel proofs and named mutations to both consumers. Exercise coherent foreign binaries, stale inputs and malformed proofs.
- [ ] Run complete current suites and normal/wrapped enabled/off full wire+IO replays; all inherited controls, new controls, actual new native/stack paths,304capability/8NC/SDK/package and clean committed byte identity.
- [ ] Freeze originals, one fresh final whole-change reviewer, one combined Important fix pass with RED→GREEN and full suite; defer minors; preserve originals. Push main, close all writers, seal and independently cache-denied verify. task-done after review/verification prerequisites, then exact manual cold-fastboot command.
