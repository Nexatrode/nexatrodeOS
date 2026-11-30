# Native Inline Script Realms Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Correct named function global lookup by entering the actual page realm before inline declaration instantiation.

**Architecture:** One owned parser bridge overlay over the immutable verified selection loader. Reuse upstream TemporaryExecutionContext and actual ScriptOrModule, then rerun the complete existing native UI and browser gate plus independent global-binding regressions.

**Tech Stack:** Native upstream LibWeb/LibJS, C++23, existing Rust HTML parser, Microkit/seL4, UTM QEMU HVF.

**Spec:** `docs/superpowers/specs/2026-11-30-ladybird-native-globals-design.md`

## Global Constraints

- All work stays in this existing separate worktree.
- Diskless disposable UTM runtime only; no saved wallet/chats, regular VMs, Pixel or Wi-Fi changes.
- No new authority or compatibility layer. No user testing.
- No commit/push unless requested; keep prerequisite code and build evidence immutable.

## Review Focus

- External and multiple inline classic scripts must share the same actual page bindings.
- Deferred DOM callbacks, timers and Promises must preserve the defining realm.
- Repeated navigation must not reuse retired globals or retain old callbacks.
- Syntax/throw recovery must restore the host context before another script runs.
- Generic headless parser checks must remain available without Window settings.

### Task 1: Repair inline entry and prove global ownership

**Files:** Create `experiments/ladybird-native-globals/{diagnose.py,prepare.py,profile.py,build.py,compose.py,fixtures.py,fixture_server.py,exercise.py,runtime_utm.py,verify.py,record.py,README.md}`; emit `build/ladybird-native-globals`; publish `docs/ladybird-native-globals-verification.json`.

**Interfaces:** Consumes immutable selection `build.json`, compiler command for sites ParserBridge, source `parser_bridge.cpp`, existing runtime command validator and selection `exercise(q,trace,stage,boot)`. Produces native parser object/linked ELF/loader, normal runtime validation and hashed verification evidence.

- [x] Reproduce wrong named-function realm against immutable selection image. Expected: named var/let/const and realm checks false, arrows true; guest exits0 and disposable bundle removed.
- [x] Add explicit failing native assertions for the same source, plus multiple inline/deferred scripts, writes, DOM callbacks/timers/Promises, exceptions and fresh realm navigation. Baseline must fail for the observed realm mismatch.
- [x] Emit the minimal owned bridge change: Window documents enter TemporaryExecutionContext before VM global declaration instantiation; set actual ScriptOrModule for the duration; preserve headless/error paths.
- [x] Strict compile/link and compose new normal image with actual dependencies/fingerprints. Expected: no source mutation in prerequisites, all artifacts match manifests.
- [x] Run focused globals GREEN with real VirtIO click and bounded frame acknowledgments. Expected: no false globals checks, all required literal cases present.
- [x] Run existing host suites and two complete normal cold boots plus globals cases. Expected: all prior history/focus/selection interactions pass, correct realm after repeated navigation, process exit0 and exact bundle removed.
- [x] Obtain one fresh whole-change review; handle Important/Critical findings in one RED→GREEN fix pass; retain rulings.
- [x] Inspect final scanouts and independently validate source/commands/cleanup/evidence; record the result and leave changes uncommitted in the isolated worktree.

Self-review: each of the five review inputs has native cases in this task; only one product entry point changes, so there are no task-to-task interfaces to reconcile. The user's standing continuous-execution authorization supersedes a plan approval pause.
