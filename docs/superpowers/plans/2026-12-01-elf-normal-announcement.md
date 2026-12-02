# ELF normal announcement return implementation plan

> Execute inline using superpowers:executing-plans.

**Goal:** prove and, if safe, enable one normal announcement-buffer return while exact queued ELF waits behind a negative full-pool grant.
**Architecture:** keep selected record/checked writer/commit path; guarded per-target one-shot changes reuse encoding; a scoped retirement safeguard retains independent physical completion, with read-only status.
**Tech Stack:** existing Rust Session/Adapter/Owner, native display, host checked FIFO peer fixture.
**Spec:** docs/superpowers/specs/2026-12-01-elf-normal-announcement-design.md

## Global Constraints

Main, no device commands, preserve artifacts. Default-off/new native explicit opt-in. FIFO checks, fresh advertisement-beforeACK, QRTR credits, faults and exact service ownership remain. No direct I/O primitive, clock site or additional writer/receive call; subsequent protocol traffic can change. One attempt latch spent beforecallback. Selected stack≥262144, exclusions remain explicit.

## Review Focus

- Selected Control receive must have no service ticket/context, fully accepted announcement, pending return; protected WRQ and unrelated target never change encoding.
- Exact first ELF operational marker and live route/ticket predicate must survive private migration/reused handles without passive trace authority.
- WouldBlock spends exactly one attempt; uncertain/postwrite/unwind quarantines without duplicate return/ACK or premature retirement.
- Fresh backing/advertisement/ACK and pending QRTR credit preserve existing arbitration even if new RX arrives between them.
- Full checked streams must actually end in successful idle and exact real owner retirement, not exhausted loop budgets or equal cursors alone; unknowns/32bit values/omissions remain accurate.

### Task 1: Replay and implement one normal announcement completion

- [x] Add failing actual checked test for same selected return6rather than14. Expected: oldpolicy emits14, test assertion fails.
- [x] Implement guarded default-off feature/module, existing writer pre/post hooks, native opt-in and overlay; extend replay guards/streams/faults and source reversal. Expected: RED→GREEN, full streams preserve complete replies/credits/grant order/exact ownership, no guard bypass.
- [x] Run full host suites/defaultoffparity/physical tests/mutants; compile native/check stack. Expected: all cases pass, selectedmargin≥262144; otherwise no hardware image recommendation.
- [x] One fresh source reviewer, one combined Important fix pass; report all rulings/deferred minors. Expected: no unresolved Critical/Important.
- [ ] Pack/audit SDK/capabilities, commit/push main, clean committed byte identity, preserve101parentartifacts, seal and independently verify. Final task-done command python3 .cache/sunfish-native-wifi/private/native-elf-normal-announcement-v1/verify-final.py. Expected: all proof passes before manual cold boot command.

Review fix pass additionally requires exact outgoing completion identity, one actual original incoming RX_DONE across both drains in all16streams, private/no-op cases, and unchanged baseline fresh-ACK consumption semantics.
