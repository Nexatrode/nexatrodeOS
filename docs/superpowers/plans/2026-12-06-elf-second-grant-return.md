# ELF Second Grant Return Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans.

**Goal:** Let one later denied grant reclaim an already-selected announcement buffer while exact firstELF is queued.
**Architecture:** Opt-in two-success prerequisites and one additional spent latch on the actual transmit. Existing checked writer performs normalreturn, freshAD, ACK, credit and ELF. Same full-control panel.
**Tech Stack:** Rust no_std, nativeMicrokit, Python verification.
**Spec:** docs/superpowers/specs/2026-12-06-elf-second-grant-return-design.md

## Global Constraints
Main/push/preserve authorized. No devicecommands. Parent865d0d74 immutable. Keep all FIFO/domain/cursor/grant/credit checks. Disabled behavior unchanged.

## Review Focus
Blockedfirst never armssecond; blockedsecond cannotrepeat. PositiveACK must actuallycommit after successfulfirstreturn. Originalownreturn must complete exactly once across publication/retirement. Reset/retirement cannotcarryspentstate. Fullpacket/IO/fault/lateRX/wrap behavior stayschecked; no publishedowner reclamation.

### Task 1: Bounded second normal return and verified image
**Files:** rust/src/qcom_elf_second_grant.rs, qcom_glink_qmi.rs, qcom_glink_fifo.rs, pixel_mpss_runtime.rs, Cargo.toml; tests/sunfish_elf_second_grant_cases.rs and sourceinverse; docs guide; native-elf-second-grant-return-v1 privateproducers.
**Interfaces:** enable_elf_second_grant_return; eligibility/firstresult/ACKcommit/beginsecond helpers.
- [ ] Write exact second564grant replay and guard/failure cases; run old behavior to functionalRED. Expected normal6 versus oldreuse14.
- [ ] Implement minimaloperationalguard opt-in; run samecasesGREEN then completehost/IRQ/Core/Python and unchangedexistingparities.
- [ ] Buildnative; stack/codegen/SDK/package verification and clean committedbyteidentity.
- [ ] Onefreshwholechange review and oneImportantfixpass; pushmain; finalseal/strictverifier0; manualcoldfastbootcommand.
