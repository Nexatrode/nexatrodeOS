# ELF Queue And Phases Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans.

**Goal:** Identify the existing writer gates/records during the current ELF queue wait while retaining receipt and outer-phase outcomes.
**Architecture:** A pure selected renderer calls the existing queued-writer view and overlays existing receipt/ledger DTOs; no new capture.
**Tech Stack:** Rust/AArch64/Microkit, actual selected-entry framebuffer fixtures.
**Spec:** docs/superpowers/specs/2026-12-04-elf-queue-phases-design.md

## Global Constraints
Keep all FIFO/validation/grant/credit/order/budget/capture behavior and clocks. Main/push authorized. Preserve artifacts/workspaces. Temporary cold boot is manual only.

## Review Focus
- New selection active only with leaf; default-off exact source recovery and unchanged RuntimeDomain.
- Retained writer omissions/unfinished/regressed/missing metadata stay explicit.
- Receipt clocks and frozen outer ledger are independent; do not convert unknown to zero or infer causation from counts.
- Full live IPA/WLAN outcomes and two framebuffer projection remain correct.
- Current SDK reproduction, parity, selected stack, package controls and clean committed identity gate delivery.

### Task 1: Project and deliver existing queue/receipt/phase evidence
**Files:** Create rust/src/pixel_mpss_elf_queue_phases.rs, tests/sunfish_elf_queue_phases_panel_test.py, tests/sunfish_elf_queue_phases_source_test.py, docs/sunfish-elf-queue-phases.md. Modify rust/Cargo.toml, rust/src/pixel_mpss_elf_writer_receipt.rs and ancestor inverse composition only.
**Interfaces:** RuntimeDomain::show_elf_queue_phases(&self,&Display,&ModemOwner); feature sunfish-elf-queue-phases inherits runtime-phases.
- [ ] Actual entry/projection behavioral RED, implement pure view GREEN. Retain8writer records and flags, reserved identity, receipt windows, live IPA and missing/regression/zero-frequency behavior; phase invalid/missing cases.
- [ ] Fresh complete host/IRQ/Core and source/runtime/physical suite, current compiled display mutations and16checked parent-identical streams.
- [ ] Native/selected-stack and full packaged SDK/CapDL/8NC/304capability verification.
- [ ] One fresh final review; one combined Critical/Important RED→GREEN pass if necessary. Commit/push main, clean native byteidentity, fresh package/SDK/parity controls, seal and independent verifier.
- [ ] Completion command: python3 .cache/sunfish-native-wifi/private/native-elf-queue-phases-v1/verify-final.py exits0.
