# TX4 Veto Fallback Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans.

**Goal:** Explain normal writer choices after IMG9966 fresh RX veto without changing protocol.
**Architecture:** Fixed CPU-only first4/latest4 journal, exact opaque first-pair handle, bracketing unchanged ordinary Owner writer.
**Tech Stack:** Rust/AArch64/Microkit and checked protocol/framebuffer tests.
**Spec:** docs/superpowers/specs/2026-12-05-tx4-veto-fallback-design.md

## Global Constraints
No new turn, check bypass, IO, clock, retry, retirement or credit/grant order change. Keep all artifacts/workspaces; main/push already authorized. Manual temporary boot only.

## Review Focus
Exact opaque journal target, not peer-only join; no observation authorizes scheduling. Error/unwind/unknown not interpreted as publication. Counter saturation/unparsed/multiple-callback deltas cannot invent header or gate. Freeze and first4/latest4 retain opening and last evidence. Complete on/off wire+IO equality, clean current native/SDK/image identity.

### Task 1: Observe and verify normal fallback
**Files:** qcom_fifo_tx4_veto_fallback.rs (CPU observer), existing Adapter ordinary wrapper and Ring work field/init; Cargo/module; new panel test/source inverse and protocol cases; guide/spec/plan. Existing ACK panel adds cfg-selected fallback projection.
**Interfaces:** Adapter::publish_tx4_veto_fallback_observed(generation)->Result<Transmit,Error>; Ring::fallback state scoped by RegistryWorkWindow.handle; Core existing AckFollowupOutcome and RegistryPublication snapshots.
- [ ] RED actual120-byte receive case after ACK veto, success header/publication and freeze; protected/control choice, stale/reset, error/unwind and first4/latest4/missing/saturation cases. Expected fail: no fallback observation.
- [ ] Implement CPU observer around unchanged publish_next; GREEN protocol cases.
- [ ] RED/GREEN actual selected framebuffer including high-bit/composite/unknown/foreign and both buffers; exact feature-off source recovery to5df2b380.
- [ ] Full Owner/IRQ/Core suites, complete on/off and16parent streams, compiled functional controls, source inverses.
- [ ] Native selected stack/codegen, whole SDK reproduction,8NC/304capability checks; one fresh final review and one combined Important fix pass; clean commit/push/rebuild.
- [ ] Completion only after native-tx4-veto-fallback-v1/verify-final.py exit0, then manual command.
