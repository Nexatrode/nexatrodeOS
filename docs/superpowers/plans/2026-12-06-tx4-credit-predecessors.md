# TX4 Credit Predecessors Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans.

**Goal:** Identify normally ready credits before TX4's post-burst writer callbacks without changing scheduling.
**Architecture:** Pure typed Core candidate getter; optional fields in existing exact post-burst capture; actual unique header QRTR join; selected conditional projection.
**Tech Stack:** Rust, Microkit/AArch64, real Core/Owner/Adapter and physical framebuffer tests.
**Spec:** docs/superpowers/specs/2026-12-06-tx4-credit-predecessors-design.md

## Global Constraints
Immediate parent0129c040cab600251323436e694f80053eb4b43b/native-tx4-post-burst-gates-v1 immutable. No policy, IO, clock, latch, grant, credit, FIFO, ownership, fault or retirement boundary changes. Main/push/preserve/no-device authorized.

## Review Focus
Pre-entry candidate versus actual selection; absent and partially sent credit; full-width route/address/remote fields and failclosed packed overflow; fixed-memory/stale after-fields/error/unwind; opaque scope/freeze/alternate publication; fresh exact closure, parent inverse and final current bindings.

### Task 1: Capture, test and deliver credit predecessors
**Files:** new rust/src/qcom_tx4_credit_predecessors.rs; Core module/Cargo declaration; existing post-burst state and bracket fields; conditional pixel_mpss_tx4_ack_outcome projection; new tests/sunfish_tx4_credit_predecessors_{cases.rs,source_test.py,panel_test.py}; ancestor inverses; guide/spec/plan; private native-tx4-credit-predecessors-v1 controllers.
**Interfaces:** Session::tx4_credit_candidate()->Option<Tx4CreditCandidate>, called only by validated existing post state; PostRecord::wire_qrtr optional existing unique header metadata. Parent fields unchanged feature-off.
- [ ] Write actual candidate/bracket API RED, implement minimal pure getter/fields, observe GREEN; add real protected traffic/receipts/foreign/reset/clockless/ambiguous/error tests.
- [ ] Physical selected projection RED→GREEN with full-width and unknown fields, packed overflow and both buffers. Feature-off exact parent and ancestor inverse.
- [ ] Fresh full suites, complete parent wire/IO parity and compiled negatives; native selected observer stack/codegen/SDK reproduction/8NC/304capability/package.
- [ ] Commit, immutable fresh whole-change review and one combined fixpass; clean committed ELF byte identity, main push, exact current seal/final verifier.
- [ ] Complete only after verify-final.py0; provide manual temporary boot command for TX4 CREDIT PREDECESSORS.
