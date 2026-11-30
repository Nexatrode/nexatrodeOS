# ELF Admission RX Work Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Identify admission gates and ordered decoded RX work surrounding the exact ELF receipt.
**Architecture:** Existing admission ledger plus24record passive journal embedded in the existing exact watch, normal decode hook with no extra clock/I/O, reference getters and one panel.
**Tech Stack:** Rust/no_std, actual adapter fake-memory fixture and physical framebuffer, pinned native image tools.
**Spec:** docs/superpowers/specs/2026-11-29-elf-admission-rx-work-design.md

## Global Constraints

Keep validated FIFO order, advertisement-before-ACK, QRTR credit and genuine retirement. No device commands. Main explicitly requested. Preserve delivered87artifacts. No new clock/device reads. Unknown/regressed deltas remainFFFFFFFF. Most recent validated sample START must be named accordingly, not decode time. Journal is diagnostic and never eligibility.

## Review Focus

Opaque receipt identity despite reused intent; decoder acceptance before possible consume fault; cumulative-byte overflow; clockless or backwards snapshots; omission boundaries and complete-prefix claims. Test each with actual bounded producer or adapter and renderer.

### Task1: passive capture and panel

- [ ] Add RED tests for active capture across unrelated/control records and exact match/freeze/reset, failures, bounded retention/overflow and no extra I/O; verify expected behavioral failures.
- [ ] Implement default-off feature inheriting writer-receipt, marked watch storage/init/decode hook, reference getter and Owner forwarder. Add actual panel rendering phases/ledger/decoded prefix/receipt/live state.
- [ ] Run actual producer/adapter/renderer suites, full parent recovery and independent wrong identity/stop/retention/sample/map controls; expected GREEN/bad controls fail. Commit.

### Task2: verified package

- [ ] Fresh Owner/IRQ/Core selected suites and wire/I/O comparisons; no false claim of hardware timing.
- [ ] New native-elf-admission-rx-work-v1 profile, all pinned source/SDK/loader links. Build, selected stack, boot/payload,304capability and full SDK/NC archive reproduction PASS.
- [ ] Fresh whole-change reviewer; fix Important/Critical RED→GREEN once. Preserve explicit limits and input bindings.
- [ ] Commit/push, committed-source byte-identical rebuild, manifest and immutable-parent hashes. Deliver exact manual cold-fastboot command and expected title.
