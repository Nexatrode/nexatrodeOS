# ELF service I/O implementation plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans.

**Goal:** Measure previously unprofiled service-handler I/O in the exact pendingELFwindow.
**Architecture:** Thin scoped timing wrapper calls unchanged service_pass exactlyonce, restores prior diagnostic flag; existing renderer plus4counters.
**Tech Stack:** Rust/AArch64/Microkit and actual helper/nativeTiming/physical framebuffer fixtures.
**Spec:** docs/superpowers/specs/2026-12-04-elf-service-io-design.md

## Global Constraints
Keep all FIFO/lifecycle/route/grant/credit checks and service order/budget. No heap or new clocks; enabling existing profiling adds its existing clockreads. Preserve profiles/workspaces, main/push, manual temporary boot only.

## Review Focus
- Exact pending publishedELFscope only; no toggle on mismatch/unpublished/done/absent stage.
- Restore diagnostic flag on Err and when service completesELF; retain prior enabledstate.
- Exactlyone unchanged servicepass; protocol/I/O operation order and error unchanged.
- Saturated counters/unknown capture remain honest; no exclusive CPU attribution.
- Native frame, payload/SDK/toolpin/archive/304capability and cleanbyteidentity remain release gates.

### Task 1: Extend, test and deliver existing timing coverage
**Files:** Create rust/src/pixel_mpss_elf_service_io.rs,tests/sunfish_elf_service_io_test.py,tests/sunfish_elf_service_io_panel_test.py,tests/sunfish_elf_service_io_source_test.py,docs/sunfish-elf-service-io.md. Modify rust/Cargo.toml,rust/src/pixel_mpss_runtime.rs,rust/src/pixel_mpss_elf_writer_receipt.rs and compose existing source-inverse/physical fixtures.
**Interfaces:** RuntimeDomain::service_pass_with_elf_io(&mut self,&mut Startup)->Result<(),u32>; elf_service_io:[u32;4]; feature sunfish-elf-service-io; existing completion renderer.
- [ ] Actual helper/nativeIoTiming behavioral RED for activewindow and Err; implement thin wrapper and counters GREEN including priorenabled/completion-in-handler/missing/mismatch/done/overflow cases.
- [ ] Actual entry/physical projection row4counts/title; sourceinverse and minimal cfg including defaultoff; validcompiled wrongscope/missingcleanup/extra-service/projection controls.
- [ ] Fresh full Owner/IRQ/Core and inherited runtime/paint/source/physical checks,16complete protocol transcripts; native and selectedwrapper/display stack, full packagedboot/payload/SDK/8NC/304capability proofs.
- [ ] One fresh final review, one combined Important/Critical fix pass if necessary. Mainpush, clean committed byteidentity, fresh package/pairedtool controls, seal and independent final checker.
- [ ] Completion command:`python3 .cache/sunfish-native-wifi/private/native-elf-service-io-v1/verify-final.py` exits0.
