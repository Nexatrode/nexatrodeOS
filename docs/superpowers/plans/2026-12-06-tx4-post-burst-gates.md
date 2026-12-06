# TX4 Post Burst Gates Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans.

**Goal:** Observe simultaneous live gates and actual callbacks after the exact burst's RX yield, including guarded/nonordinary writers.
**Architecture:** Pure Session typed snapshot; fixed all-path Adapter bracket in RegistryControlWork; actual selected view. No policy/IO/clocks change.
**Tech Stack:** Rust/Microkit/AArch64; actual Owner/Adapter/Core and physical framebuffer tests.
**Spec:** docs/superpowers/specs/2026-12-06-tx4-post-burst-gates-design.md

## Global Constraints
Immediate parent412df5824796f3adc06192aeef5cf2ad3af30983/native-tx4-return-burst-v1 immutable. No reset/loan/check relaxation or protocol change. All reads CPU-only; exact opaque scope, unchanged generation/fault/credit/grant/FIFO/retirement boundaries. Main/push/preserve authorized; no device commands.

## Review Focus
Capture both current common writer paths without reentrant calls or changing freshness. Scope ambiguity, backing source versus current ACK, ready versus raw-fit, early RX and stale after-fields must stay explicit. Exact header delta under malformed/overflow/error/unwind and alternate publication. Fixed memory/copy/native selected paths. Parent feature closure and strict current artifact/metadata/review/package bindings.

### Task 1: Observe, verify and deliver post-burst gates
**Files:** new rust/src/qcom_tx4_post_burst_gates.rs; rust/src/qcom_fifo_tx4_post_burst_gates.rs; Core/FIFO module declarations, existing two wrapper hooks, RegistryControlWork field/initializer; Cargo leaf; pixel_mpss_tx4_ack_outcome conditional table; tests/sunfish_tx4_post_burst_gates_{cases.rs,source_test.py,panel_test.py}; ancestor inverses; guide/spec/plan. Private native-tx4-post-burst-gates-v1 controllers.
**Interfaces:** Session::tx4_post_burst_state(handle)->Option<Tx4PostBurstState>; Adapter begin/end/freeze pure bracket; Tx4PostBurstTrace first4/latest4; no added hardware/clock calls.
- [ ] Write actual transition/capture RED test (missing field/API compile RED followed functional missing-hook RED as necessary); trace all normal/guarded outcomes to full real ownership and idle. Tests prove negative mutations.
- [ ] Implement CPU-only typed snapshot, bounded bracket, both wrapper hooks; GREEN. Add clocks/foreign/reset/error/unwind/atomic joins/retention/alternate freeze/earlyRX and ready-versus-fit cases.
- [ ] Physical selected title/table RED→GREEN, actual10column width/high/unknown/both buffers; exact feature-off and ancestor inverses.
- [ ] Fresh full suites/parent IO+wire/38inherited+4new compiled negatives, native selected observer paths/stack/codegen/SDK/8NC/304capability/package.
- [ ] Commit; immutable fresh review/single combined fixpass; clean committed ELF equality/mainpush; current strict seal/final verify.
- [ ] Complete only after verify-final.py exit0 and provide manual temporary fastboot boot command for TX4 POST BURST GATES.
