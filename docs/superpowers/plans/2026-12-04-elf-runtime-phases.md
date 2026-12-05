# ELF Runtime Phases Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans.

**Goal:** Account for outer router/service wall intervals during the exact first ELF reply.
**Architecture:** Fixed collector clips disjoint phase intervals to the frozen publication/completion times. Thin service wrapper invokes parent once; separate concise renderer.
**Tech Stack:** Rust/AArch64/Microkit, actual extracted helper and physical framebuffer fixtures.
**Spec:** docs/superpowers/specs/2026-12-04-elf-runtime-phases-design.md

## Global Constraints
Preserve FIFO checks, grant ordering, credits, service calls/budgets and parent captures. Main/push authorized; preserve all workspaces/artifacts. Temporary boot is manual only.

## Review Focus
- Clipping excludes prepublication and postcompletion time and preserves missing-data unknowns.
- Overlap/regressed clocks/changed publication/overflow invalidate measurement, never transport.
- Parent service handler called once with identical error and diagnostic flag restoration.
- Service nested dispatch is included only in service; no exclusive CPU claim for gap.
- Physical projection, exact native stack, committed byteidentity and final package/SDK guards.

### Task 1: Add and deliver outer phase coverage
**Files:** Create rust/src/pixel_mpss_elf_runtime_phases.rs, tests/sunfish_elf_runtime_phases_test.py, tests/sunfish_elf_runtime_phases_source_test.py, tests/sunfish_elf_runtime_phases_panel_test.py, docs/sunfish-elf-runtime-phases.md. Modify Cargo, runtime and receipt selection; compose ancestor source inverses/fixtures.
**Interfaces:** PhaseLedger::record(kind,start,end,Option<(published,Option<done>)>); PhaseLedger::summary()->Option<[u64;4]> in order router/service/gap/total; RuntimeDomain::service_pass_with_elf_phases invokes prior wrapper exactly once and returns same result. Counts[2],invalid bool are explicit diagnostics.
- [ ] Write real collector/wrapper/projection behavioral tests; observe RED with missing behavior. Implement and obtain GREEN, including partial intervals, errors, mismatch, completion inside, overlap and overflow.
- [ ] Run whole host/IRQ/Core and inherited source/runtime/physical suite, compiled mutations and sixteen parent protocol streams.
- [ ] Native build, strict selected stack, whole SDK/loader/CapDL/8NC/304capability and payload verification.
- [ ] One fresh final review; one combined Critical/Important RED→GREEN pass if needed. Commit/push main, clean native byteidentity and fresh package negative controls; seal and independent verification.
- [ ] Completion command: python3 .cache/sunfish-native-wifi/private/native-elf-runtime-phases-v1/verify-final.py → exit0.
