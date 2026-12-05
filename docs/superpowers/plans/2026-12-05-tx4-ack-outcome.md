# TX4 ACK Outcome Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans.

**Goal:** Disambiguate the existing first TX4one-shot ACK follow-up without altering protocol behavior.
**Architecture:** Fixed CPU-only observation inside first typed registry pair, bracketing the unchanged call; existing full control journal projected alongside result.
**Tech Stack:** Rust/AArch64/Microkit, actual checked protocol replays and physical framebuffer tests.
**Spec:** docs/superpowers/specs/2026-12-05-tx4-ack-outcome-design.md

## Global Constraints
No scheduling/retirement/FIFO/domain/route/order/grant/credit exception. No extra hardware or clock reads. All opaque identity and error/unwind boundaries preserved. Main/push authorized, preserve every workspace/profile, manual temporary boot only.

## Review Focus
- Observation never controls eligibility, retry, wire data or returned errors, and binds exact opaque first-pair request.
- Missing/error/unwind/no-callback evidence is unknown, not published or zero header data; real zero-valued headers remain visible.
- Journal ordinal brackets require exact handle equality and complete parsed retention for row joins; no first-conversion/later-ACK or intent/port alias join.
- Full40header positions, high32bit values, partial/foreign scopes and both buffers remain correct.
- Feature-off source and feature-on/off checked IO/wire streams stay identical; native stack, current title/log bindings,53plus-current review coverage and whole SDK/package identity gate delivery.

### Task 1: Observe, test and deliver the exact existing follow-up
**Files:** New qcom_tx4_ack_outcome.rs, pixel_mpss_tx4_ack_outcome.rs, protocol/physical/source tests, docs guide. Modify only typed pair/init, existing ACK wrapper/veto observation, feature and display selection, test inclusion and ancestor inverses.
**Interfaces:** First pair AckFollowupOutcome; CPU observer begin/veto/end; RuntimeDomain::show_tx4_ack_outcome; feature sunfish-tx4-ack-outcome inherits sunfish-elf-admission-between.
- [ ] Failing actual observer/renderer cases, implement GREEN with no return/check/order change.
- [ ] Full suites, complete16streams and on/off IO equality, inverse, compiled functional controls and physical render.
- [ ] Native/stack/package SDK8NC/304capability proof, one fresh review/one fix pass, clean committed identity/main push.
- [ ] Complete only when native-tx4-ack-outcome-v1/verify-final.py exits0.
