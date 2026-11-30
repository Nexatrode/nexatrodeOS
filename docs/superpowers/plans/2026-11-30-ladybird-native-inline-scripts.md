# Native Inline Classic Scripts Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Run inline scripts through real HTMLScriptElement and ClassicScript lifecycles.

**Architecture:** Own overlays for ParserBridge, HTMLScriptElement, ClassicScript and NativeScripts over the verified globals image. Add a fixture-only native script-record predicate to the owned frontend; retain all real DOM/VM/GC algorithms and previous UI tests.

**Tech Stack:** C++23 LibWeb/LibJS, existing Rust HTML parser, Microkit/seL4, native UTM QEMU/HVF runtime.

**Spec:** `docs/superpowers/specs/2026-11-30-ladybird-native-inline-scripts-design.md`

## Global Constraints

- Use only this existing worktree and disposable diskless UTM runtimes,4vCPU/HVF,1600x1000 at2x.
- No user testing, commits/pushes, saved wallet/chats, regular VMs, shared main or Pixel/Wi-Fi changes.
- Keep every completed predecessor immutable.
- Bound inline admissions separately to16 per document and source to16384 UTF8 bytes, keeping the existing8 external admissions and16 outstanding loads unchanged.

## Review Focus

- Inline scripts that insert other scripts must restore currentScript and host attribution on normal and throwing returns.
- A declared function directly used as a timer/event callback must retain its defining ScriptOrModule without claiming it is currently executing a script element.
- DOM mutation/reinsertion and MIME/nomodule/empty rules must not cause duplicate execution or a fake external load event.
- Oversize source, recursive insertion and admission exhaustion must recover without unbounded allocations/queued inline work.
- Navigation during script/error callbacks must not resume old parser work or leak an old realm.

### Task1: Native lifecycle and full regression proof

**Files:** Create `experiments/ladybird-native-inline-scripts/` with isolated prepare/profile/build/compose scripts, fixtures, native probe header, exercise/runtime, host verification and acceptance/record/README. Emit only `build/ladybird-native-inline-scripts`; publish its verification JSON.

**Interfaces:** Consume immutable globals `build.json`/loader plus selection painter and sites script profiles; produce own strict-linked native ELF/normal loader and source-bound runtime evidence. `NativeScripts::admit_inline(HTMLScriptElement&) -> bool` owns separate16-count quota. Existing parser entry signature and actual HTMLScriptElement layout remain unchanged.

- [x] Add and run native currentScript/error/dynamic-inline regressions against the immutable globals loader. Expected: currentScript check false and dynamic inline inert; exact guest cleanup.
- [x] Restore upstream inline preparation and execution, move parser native handoff to prepare-only, retain generic headless evaluator; add bounded inline admission.
- [x] Run focused native GREEN for parser/currentScript/nested dynamic scripts/errors, including native ScriptOrModule predicate and directly registered named callbacks. If identity fails, trace and repair only the proven host attribution boundary.
- [x] Add literal MIME/nomodule/reinsert/no-load/budget/navigation-recovery cases, observe relevant failures before fixes, then strict build/link with complete dependency seals.
- [x] Run105 existing host checks and two complete normal cold boots with inherited history/focus/editing/global gates and new inline cases; all required literal flags present, no unexpected errors, actual2x scanouts and exited/deleted exact runtime.
- [x] Perform one fresh whole-change review, resolve Important/Critical findings in one RED/GREEN pass; record declined scope/minors.
- [x] Inspect final scanouts and independently validate source/command/artifact/cleanup hashes, record completion; keep branch/worktree uncommitted.

Self-review: one cohesive native lifecycle task; all five review inputs are pinned by the listed native tests. Standing continuous-execution authorization supersedes an approval pause. No integration is requested.
