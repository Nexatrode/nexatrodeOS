# TX4 Credit ACK Turn Implementation Plan

> Execute inline via superpowers:executing-plans; prior main/push authorization and question opt-out persist.

**Goal:** spend one unused registry writer opportunity after a credit loan and positive ACK, retaining normal selection/checks.
**Spec:** docs/superpowers/specs/2026-12-03-tx4-credit-ack-turn-design.md
**Architecture:** feature leaf on ELF prerequisite profile; reuse existing per-transmit latch, CPU-only exact candidate; ordinary Owner wrapper lends one privately guarded normal-selector publication. Bit23 is observation only.
**Global Constraints:** no devices; preserve sealed parent/artifacts/workspaces; exact feature-off source recovery againstc837ad37d7b7c18443de9f4eb7c1d5d24fa08f2c; no new state/unsafe/mappings/validation exceptions; selected headroom>=262144.

## Review Focus
- Ordinary positive ACK success alone opens eligibility; no borrowed call from failed ACK, shared publish_next, or bounded groups.
- Live actual TX4 request/generation/route/fit/return/order/protection checks and prior credit latch determine opportunity; clocks/captured pair/mask never authorize it.
- Shared registry latch is spent before fresh IO, survives WouldBlock/veto/fault, cannot lend twice; reset/retirement clear through existing state.
- Normal QRTR credit/control selection and fresh/late FIFO veto/readback/head ordering remain unchanged; full completions, byte-identical fallback and terminal idle are tested.
- Diagnostic bit23 means attempted loan only; physical view title/new profile and source/compiler/native/stack/SDK/seal proofs remain honest.

### Task 1: replay, one-shot implementation and verified image
**Files:** tagged Cargo/Core/FIFO and test fixture include; new Core helper/new FIFO cases; conditional panel title/source/physical tests; guide and delivery scripts.
**Interfaces:** Session::take_tx4_credit_ack_turn()->bool; actual Adapter::publish_first_grant_turn lends one normal-selector publication with fresh empty RX checks and reports extra count.
- [ ] Protocol fixture RED: parent commitsACKonly, expectedACK+one normal record; test minimal positive/credit/fault/boundary cases before implementing.
- [ ] GREENhelper/wrapper; exact feature-off inverse; physical title/markers; functional negative controls.
- [ ] Full Owner/IRQ/Core/off/model and16full normal/state/parent streams; native/stack/codegen/pack audits.
- [ ] One fresh final review, one combined Critical/Important TDD fix pass; ledger deferred Minors/rulings.
- [ ] Commit/push main, clean committed ELF identity, parent integrity and sealed final independent proof.
Expected: python3 .cache/sunfish-native-wifi/private/native-tx4-credit-ack-turn-v1/verify-final.py → all_checks_passed true.
