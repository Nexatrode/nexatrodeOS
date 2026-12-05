# Fast storage receipt implementation plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans.

**Goal:** Deliver a verified existing receipt view with physically confirmed storage paint fixes retained.
**Architecture:** Feature-only display dispatch bypass; existing receipt renderer and collectors unchanged.
**Tech Stack:** Rust/AArch64/Microkit, Python physical framebuffer fixtures.
**Spec:** docs/superpowers/specs/2026-12-04-fast-storage-receipt-design.md

## Global Constraints
No protocol/capture/clock/grant/credit/validation/storage changes. Preserve profiles and workspaces. Work on main; manual device boot only.

## Review Focus
- Feature closure must retain both physical speed fixes.
- Child must bypass newer display routes without changing default parent output.
- Receipt absence, regressed clocks and omissions must remain honest.
- Native build and packed capabilities must match committed source.
- Existing source inverses must compose without dropping parent assertions.

### Task 1: Select, test and package existing receipt view
**Files:** Modify rust/Cargo.toml, rust/src/pixel_mpss_elf_writer_receipt.rs; compose tests/sunfish_storage_begin_source_test.py and tests/sunfish_storage_paint_source_test.py; create tests/sunfish_fast_storage_receipt_test.py and source contract, docs/sunfish-fast-storage-receipt.md.
**Interfaces:** consumes unchanged RuntimeDomain::show_elf_writer_receipt and current feature graph; produces default-off display-only feature.
- [ ] Add physical wrapper expecting receipt fields with child and newer gap flag enabled; run and observe wrong-route failure.
- [ ] Add bounded feature dispatch exclusion and unique title; rerun existing full receipt edge cases and parent panel, compose exact source inverses.
- [ ] Run full selected Owner/IRQ/Core suites, source contracts and actual runtime paint fixtures. Build native and selected stack; full boot/payload/SDK/capability checks.
- [ ] One fresh final review, one combined Important/Critical fix pass if necessary. Commit/push, clean byteidentity build and independently hash delivery evidence.
- [ ] Task completion: `python3 .cache/sunfish-native-wifi/private/native-fast-storage-receipt-v1/verify-final.py` must exit0.
