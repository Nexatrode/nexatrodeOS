# ELF Writer Receipt Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [x]`) syntax for tracking.

**Goal:** Expose existing exact writer choices and receipt intervals together for the next manual cold boot.
**Architecture:** One feature inherits bounded reserve; one pure overlay calls the existing queued-writer view and replaces four rows. No transport observations or arbitration changes.
**Tech Stack:** Rust/no_std, Python actual-renderer fixture, existing native build/audit tools.
**Spec:** docs/superpowers/specs/2026-11-29-elf-writer-receipt-design.md

## Global Constraints

Keep FIFO checks, advertisement-before-ACK, QRTR credit and real receipt retirement unchanged. Use main as explicitly requested. Preserve all delivered profiles. No device commands. Reuse captures without new clocks. Unknown timestamps remain FFFFFFFF; diagnostic mismatch cannot authorize a reply.

## Review Focus

Eight retained records omit middle passes; preserve omission counters. No window versus no writer versus clock regression remain distinct. Reserve identity mismatch must be visible. FIFO absent must not become zero latency. Live IPA pending must remain independent of historical completion. Pin each in the actual renderer fixture.

### Task 1: combined existing-capture overlay

Files: new rust/src/pixel_mpss_elf_writer_receipt.rs, tests/sunfish_elf_writer_receipt_panel_test.py and source_test.py; modify bounded-reserve display hook and Cargo feature; update ancestor stripper.
- [x] Write physical renderer fixture with literal row expectations and absence/regression/mismatch/unknown checks. Run against a no-op overlay: expected assertion failure.
- [x] Add feature sunfish-elf-writer-receipt inheriting sunfish-elf-bounded-reserve; integrate marked display-only hook; implement four replacement rows.
- [x] Run panel and exact-parent source recovery tests; expected OK. Run independent mutations for omitted counter, wrong FIFO timestamp, reserve match and live IPA state; each must fail behaviorally.
- [x] Commit verified code and guide.

### Task 2: package and verify

Files: private native-elf-writer-receipt-v1 profile, public guide.
- [x] Pin/hash parent220 artifacts and exact source/feature inputs. Compile/run fresh Owner/IRQ/Core suites; expected810/866/355 passes with two documented pre-existing ignores.
- [x] Build AArch64 target, audit selected stack, pack Microkit/boot, run304 capability mutations, verify native text/payload and pinned SDK/loader/CapDL/NC archive; expected PASS.
- [x] Fresh reviewer of whole change; address Important/Critical with red→green, no speculative policy fixes. Verify source rebuild byte identity, commit/push main, hash manifest and parent immutability.
- [x] Deliver exact temporary fastboot command and expected panel, limits and no device execution.
