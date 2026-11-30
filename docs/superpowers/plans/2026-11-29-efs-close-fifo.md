# EFS close FIFO Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox syntax for tracking.

**Goal:** Distinguish a close already visible when an EFS error is published from a close arriving later, while preserving protocol behavior.

**Architecture:** Add one optional metadata projection to the existing passive FIFO trace. Copy bounds at the exact existing validated EFS close event; render it with retained lifecycle, pool and IPA state.

**Tech Stack:** Existing Rust no_std protocol/native image, actual CPU FIFO and framebuffer tests, pinned nightly2026-09-25 and Sunfish SDK.

**Spec:** `docs/superpowers/specs/2026-11-29-efs-close-fifo-design.md`.

## Global Constraints

Keep FIFO validation, grant ordering, credits and retirement unchanged. Add no I/O or clock reads. Work on main, preserve previous artifacts, and leave all Pixel commands manual. Standing user instruction opts out of intermediate confirmation; execute inline through delivery.

## Review Focus

- Foreign or missing opaque reservation must not produce close evidence.
- Close after a finished watcher must not use frozen cursor history.
- A close already present in initial unread bytes must retain the arm boundary and correct prefix.
- Ring wrap/eviction/clockless evidence must stay bounded or unknown rather than invent timing.
- Close capture must leave receipt visibility, packet ownership and full FIFO I/O order unchanged.

### Task 1: Exact passive close capture

**Files:** create `rust/src/qcom_fifo_efs_close.rs`, `tests/sunfish_efs_close_window_cases.rs`, `tests/sunfish_efs_close_owner_cases.rs`; modify `rust/src/qcom_glink_fifo.rs`, `rust/src/qcom_fifo_efs_reply.rs`, `rust/src/qcom_fifo_efs_pair.rs`, `tests/sunfish_efs_overlap_cases.rs`, Cargo feature and source normalization tests.

**Interfaces:** consume existing validated `unread,size`, full optional `Reservation` values and `ServerCheckRxWindow::bounds`; produce `RegistryReplyFifo::efs_close_visibility()->Option<ServerCheckRxDone>` and `RegistryReplyWindow::record_efs_close(expected:Option<Reservation>,actual:Option<Reservation>,unread:usize,size:usize)`.

- [x] Write actual Window/Owner tests before implementation. Missing-interface test traits return no observation so the baseline compiles and fails a behavioral assertion.
- [x] Observe RED: a close in initial unread72 at arm100 must have first_visible100/bytes_ahead0; a later close after unread prefix16 at sample200..210 must have last_absent from the previous sample, first_visible210/bytes_ahead16. Both real EFS observer hooks must expose a validated close. Missing/foreign tokens and finished windows must remain None.
- [x] Implement only the optional trace field, read accessor and metadata copy at both existing close transitions. Keep parent source exactly recoverable by removing marked additions.
- [x] Run actual capture cases, full selected Owner/IRQ/Core suites and default-off behavior comparison. Expected: no failures, no changed wire/I/O authority. Compile and reject capture-loss/identity/finished/history counterexamples.
- [x] Record proof and commit this independently testable capture.

### Task 2: Combined view and verified delivery

**Files:** create `rust/src/pixel_mpss_efs_close_fifo.rs`, actual renderer/source tests, result note and delivery documentation; modify only display dispatch in `rust/src/pixel_mpss_ruleset_control.rs`. Private build artifacts remain under `native-efs-close-fifo-v1`.

**Interfaces:** consume the exact optional close getter from Task1 plus existing EFS/pool/ELF/IPA snapshots; produce the direct EFS CLOSE FIFO panel and a verified temporary boot image.

- [x] Write actual renderer assertions for two distinct EFS windows, close-before-arm/later/unknown cases, exact joins, eight opening/latest owners, IPA pending versus complete and both physical framebuffers. Observe failure before the renderer exists, then implement the direct view.
- [x] Validate the actual display and fresh functional mapping controls. Expected: correct row bounds/identities, unknowns preserved, both buffers equal, controls rejected.
- [x] Run required relevant host/source checks, build native ELF, audit selected stack and package exact ELF into the loader. Expected: test logs green and selected headroom at least262144bytes in5242880bytes.
- [x] Obtain fresh whole-change review; address material findings with RED→GREEN. Commit/push on main under standing authorization, rebuild committed source byte-identically and run304 capability mutations plus actual Normal-NC/SDK/loader/CapDL/report audits.
- [x] Finalize hash-bound manifest and independently rehash every artifact. Expected: verification_complete=true, clean pushed main, no device actions. Supply the manual cold fastboot command and exact panel title.
