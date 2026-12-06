# TX4 Return Burst Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans.

**Goal:** Test one bounded group of normal checked writes after an exact queuedTX4's ordinary receive return.
**Architecture:** Independent per-transmit spentflag; unchanged Core selectors and existing guarded singlewriter, max4calls. CPU-only separate exact-pair evidence, reused full journal.
**Tech Stack:** Rust/AArch64/Microkit, real Session/Adapter/Owner and physical display fixtures.
**Spec:** docs/superpowers/specs/2026-12-06-tx4-return-burst-design.md

## Global Constraints
No oldloan reset, guard bypass, grant/credit/receive/retirement exception or shared-writer recursive loan. Count all known extra commits. No device access during preparation; main/push/preserve authorized. Additional normal writer calls and clocks/IO described as policy change.

## Review Focus
Caller must have committed ordinary ReceiveDone; pure ready/exact policy and budget consumption beforeIO. No diagnostic authorization. EmptyRX fresh/prehead and notification ownership, error/unwind/stale/reset. Same selection/order and no protected work or recursive borrowing. Complete independent receipts/terminal idle and bounded4attempts. Full native direct paths/current evidence, honest policy metadata and strict exact-parent configuration.

### Task 1: Implement and deliver bounded checked grouping
**Files:** new qcom_tx4_return_burst.rs, new protocol/panel/source tests; Cargo/qcom_glink_qmi transmit+pair init, qcom_glink_fifo ordinary coordinator; current view row13/title; ancestor inverses; guide/spec/plan. Private native-tx4-return-burst-v1 controllers.
**Interfaces:** Session::take_tx4_return_burst()->Option<RequestHandle>; CPU-only begin/step/finish trace; Adapter::publish_tx4_return_burst(generation,target,returned)->Result<u32,Error>. New feature inherits sunfish-tx4-veto-fallback.
- [ ] RED actual held fifth/control receive+new120request after originalACKveto: currentfirstReturn extra0, desiredsamefirstReturn+4extras withreturn/AD/ACK/TX4 order.
- [ ] Implement one per-Tx budget + guard loop; GREEN exact control/header/body and complete3/4/5 receipts, cursor/flight idle; parent equal wire streams.
- [ ] Cover capped attempts, control/credit/TFTP priority, RX at each boundary, blocked notification, faults/unwind, failed original return, spent/reset/clockless policy. Expected functional failures for removed bounds/guards/protection.
- [ ] Selected physical title/row13/provenance/unknown/foreign/clockless/both buffers and no overlaps; feature-off source exactly9c2ced10.
- [ ] Full host/source/native/codegen/selected-stack/package/SDK8NC304capability gates; actual parent comparison on unaffected streams and group-specific completewire comparison.
- [ ] Commit, one fresh final whole-change review/one combined Important fixpass, clean committed rebuild/mainpush.
- [ ] Complete only after native-tx4-return-burst-v1/verify-final.py exit0; manual cold temporary boot command.
