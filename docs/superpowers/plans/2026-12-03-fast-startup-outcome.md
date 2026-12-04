# Fast Startup Outcome Implementation Plan

> Execute inline via superpowers:executing-plans; prior main/push authorization and question opt-out persist.

**Goal:** reuse retained end-to-end startup data after the early registry gate cleared.
**Architecture:** read-only bounded renderer with a leaf feature and highest-priority display dispatch. Transport/Core/Owner/native code remains byte-identical to parent.
**Tech Stack:** Rust no_std, actual dual-framebuffer fixture, Python source/provenance checks, existing native SDK/boot audit.
**Spec:** docs/superpowers/specs/2026-12-03-fast-startup-outcome-design.md

## Global Constraints

No device commands. Preserve parent native-tx4-credit-ack-turn-v1 (221sealed artifacts), evidence and workspaces. Parent inverse BASE844e24789d0872c6a245380374dc5c96c4735788. No new state/unsafe/IO/sample/policy/check exceptions. Selected headroom>=262144 with existing declared exclusions. Main/push and inline execution remain authorized.

## Review Focus
- Eight current read slots cannot overflow or overwrite the four displayed initial-read positions or lower outcome rows; hidden records/counts stay honest.
- Live IPA flags, exact ELF host credit and historical IPA latch remain distinct; absent data cannot look complete.
- TX4 attribution requires3→4,node0/port9 and matching publication; markers/clocks never authorize scheduling or prove new ACK turn committed.
- Unknown/regressed clocks, missing post request, full-width request identities, explicit omission counts and dual framebuffer clearing remain correct.
- Final physical compiler inputs, inherited unchanged transport policy, enabled/off/parent streams, image/SDK/stack/revision and seal bind final source; no stale successful log or cached mutation is presented as fresh.

### Task 1: bounded outcome renderer and verified image
**Files:** new pixel_mpss_fast_startup_outcome.rs; tagged Cargo/display module+dispatch; physical/source tests and inverse composition; guide/result notes and private delivery scripts.
**Interfaces:** RuntimeDomain::show_fast_startup_outcome(&self,&Display,&ModemOwner), same retained getters as READY STARTUP OUTCOME; no new transport API.
- [ ] RED actual old outcome renderer against eight-slot/current-title/scope expectations; source contract fails before leaf/dispatch.
- [ ] Implement read-only view; all physical/missing/clockless/scope cases GREEN, exact inverse and unchanged Core/Owner/native proof.
- [ ] Functional physical mutants, full Owner/IRQ/Core/off/model and16complete streams; native/frame/selected-stack/codegen/pack checks.
- [ ] One fresh final review; one combined Important RED→GREEN fix pass; record deferred Minors and Rulings.
- [ ] Commit/push main, clean committed rebuild byte identity,221parent integrity, final seal and independent verification.
Expected: python3 .cache/sunfish-native-wifi/private/native-fast-startup-outcome-v1/verify-final.py reports all_checks_passed true.
