# TX4 reuse ACK turn implementation plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans inline.

**Goal:** Safely attempt a pending reusable ACK sooner while TX4 waits.

**Architecture:** Exact Core predicate plus one nonrecursive ordinary Adapter follow-up at the ordinary Owner entry point after a committed return. Existing FIFO/credit/ordering machinery and journal remain.

**Tech Stack:** Rust no_std, actual Session/Adapter/FIFO tests, Python source/render checks, native Microkit image.

**Spec:** docs/superpowers/specs/2026-11-30-tx4-reuse-ack-turn-design.md

## Global constraints

Default-off sunfish-tx4-reuse-ack-turn; same empty-FIFO checks and grant/credit order. Main branch, no device commands, immutable parent artifacts. No new clock/storage.

## Review focus

- Wrong or frozen typed TX4 target cannot borrow.
- Visible or late RX, including fragments consuming backing, cannot commit stale ACK.
- Failed/uncertain return or follow-up cannot falsely commit or replay.
- TX backpressure and QRTR credit preserve normal bounded fallback.
- Exactly one follow-up; no recursive drain, altered ownership or fabricated completion.

## Task 1: Bounded ordinary turn and evidence

Files: rust/src/qcom_glink_qmi.rs predicate; rust/src/qcom_glink_fifo.rs wrapper and test include; tests/sunfish_tx4_reuse_ack_turn_cases.rs actual FIFO fixtures, tests/sunfish_glink_fifo_test.rs late ACK injection, feature in Cargo.toml; existing panel title and source-helper chain; new Python source/panel test; guide docs/sunfish-tx4-reuse-ack-turn.md.

- [x] Write actual FIFO tests, see missing-turn RED, implement exact predicate/wrapper, GREEN.
- [x] Test bounds, visible/late/fragment RX, pressure/faults, scope and credits; current negative controls.
- [x] Prove source recovery and physical panel; run full Owner/IRQ/Core and relevant on/off bytes.
- [x] Native build, packed304capability audit, SDK/whole archive reproduction, scoped stack check.
- [x] One fresh whole-change review, one Important fix pass; defer Minor findings visibly.
- [x] Commit/push main, force fresh root compile/link from final clean commit, immutable manifest and independent rehash; deliver cold temporary command.

Verified: six focused FIFO tests,833Owner+889IRQ+362Core passing, two pre-existing private-byte cases ignored. Six ACK-turn, seven producer/Core and five renderer mutation controls rejected; both-buffer redraw and parent source recovery pass. Review Important1 fixed with RED1reported/2head then GREEN6focused and all2084suite tests; ordinaryOwner now reports count and shared/guarded loops remain single-attempt/four selections. Corrected image reran304capability negatives, SDK/whole loader/CapDL/report reproduction and actual eightNC archive checks. Selectedstack348352remaining, not wholeWCS. Final immutable manifest gates committed-source recompile, clean synced main and artifact/source rehash before command delivery.
