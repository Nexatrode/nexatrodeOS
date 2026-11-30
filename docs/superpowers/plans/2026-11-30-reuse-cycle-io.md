# Reuse cycle IO implementation plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans inline.

**Goal:** Separate checked I/O in the fully identified receive/return cycles without changing protocol behavior.

**Architecture:** Pure bounded phase model, CPU-counter snapshots at existing parent opportunity/header/consume hooks, borrowed physical renderer. Existing actual FIFO fixtures and native counter getter are used directly.

**Tech Stack:** Rust no_std, actual Session/Adapter/FIFO, physical framebuffer, Python source and packed-image audits.

**Spec:** docs/superpowers/specs/2026-11-30-reuse-cycle-io-design.md

## Global constraints

Parent141 immutable. Main/integration authorized; manual Pixel only. No new clock/device calls, no changes to grants/credits/empty-RX/fault handling or Owner/group budgets. Preserve inherited feature-off source bytes via outer marker stripping. Keep hash-bound proof ledger.

## Review focus

- Actual native callback counts versus raw fake operations; no false pairing or double counting.
- Cost points bind only once to exact parent opportunity, current physical tail and successful consume, never failed sample or wrapped ABA.
- No mutation of protocol state, native timing enables or mandatory checks; on/off complete wire/IO parity including faults.
- Missing/saturation/regression/overflow/ordinal gaps must stay unknown; aggregate validity and retention remain explicit.
- All12records/all40headers, unknown clocks/DEL payload and dense→sparse clearing on both buffers; stack growth scoped and measured.

## Task1: Phase cost evidence

Files: new qcom_reuse_cycle_costs.rs model, qcom_fifo_reuse_cycle_costs.rs hooks, pixel_mpss_reuse_cycle_io.rs view; marker-only edits Cargo/FIFO/Owner/BootTransport/parent-watch/renderer. New model, actual FIFO, native getter, physical renderer and source recovery tests. Guide docs/sunfish-reuse-cycle-io.md.

- [x] Model/actual FIFO/native getter/renderer RED then GREEN; replay packet stream and all error/reset/wrap/omission classes.
- [x] Full Owner/IRQ/Core suites, named full wire/IO parity, fresh controls and strict ancestor source reversal.
- [x] Native build,304cap,SDK/actualNCarchive,scopedstack; one whole-change review/one Important fix pass.
- [ ] Commit/main sync/push; forced isolated root compile, immutable manifest and independent all-input rehash; exact manual command.

The private immutable manifest/independent proof records completion of the final sealing step after this source checkpoint.
