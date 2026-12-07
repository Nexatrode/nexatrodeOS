# TX4 Ordinary Credit Turn Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans.

**Goal:** Publish one already-ready normal credit before an ordinary unbacked advertisement in the exact post-return TX4 window.
**Architecture:** Explicit per-target runtime arm/spend state, pure candidate selector, existing priority fallback; no diagnostic authorization or extra IO/call. Scalar actual callback trace in existing exact pair.
**Tech Stack:** Rust/Microkit, checked Adapter/Core and physical renderer tests.
**Spec:** docs/superpowers/specs/2026-12-06-tx4-ordinary-credit-turn-design.md

## Global Constraints
Parent87e58e6b75bb988051b3b6932794fb6dd346389b/native-tx4-credit-predecessors-v1 immutable. Main/push/preserve/no-device authorized. Keep FIFO checks, grant ordering, credits, ownership/quarantine/retirement intact. One normal selection attempt per real live target; no budget reset/extra writer.

## Review Focus
Actual runtime arming versus diagnostics; exact opaque scope and reuse/reset; pending positive/negative grants and protected work; original normal credit order/fairness; one pre-callback spend across WouldBlock/late veto/unwind; honest intentional wire/IO reorder proofs, full-width selected display, current private gates/source/SDK/review/package evidence.

### Task 1: Replay, implement and deliver bounded ordinary credit turn
**Files:** new rust/src/qcom_tx4_ordinary_credit_turn.rs; Core state/default/pair/selection/callback hooks; existing FIFO return-burst end hook; Cargo/Core module; conditional existing selected panel; new tests/sunfish_tx4_ordinary_credit_{cases.rs,source_test.py,panel_test.py}, ancestor inverses, guide/spec/plan; private native-tx4-ordinary-credit-turn-v1 controllers.
**Interfaces:** arm_tx4_ordinary_credit(handle), tx4_ordinary_credit_candidate(ordinary,protected)->Option<(target,credit,remote)>; begin/finish actual selected callback. No IO/clock in new helpers.
- [ ] Real failing eligible replay, minimal implementation GREEN; add all live refusal/budget/error/ownership/fallback and complete retirement cases.
- [ ] Characterize enabled/off affected streams; authenticate exact intended packet/check reorder and unaffected complete streams; physical selected view RED/GREEN, parent inverse.
- [ ] Full suites and all compiled negatives; native selected proofs/SDK/8NC/304capability/package.
- [ ] Commit, immutable fresh whole-change review and one combined fixpass; committed identity, mainpush and current strict seal/final verifier.
- [ ] Complete only after final verifier0 and give exact manual cold fastboot command.
