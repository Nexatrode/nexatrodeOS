# Native Document Completion Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans; implement inline, one fresh review at the end.

**Goal:** Let real upstream HTMLParserEndState own native document completion and recover safely across Stop/navigation.

**Architecture:** Immutable successor over native-blocking-scripts. Real EndState/events/timing replace the NativeScripts event driver. Native admission/transport and frontend EOF setup remain; a traced Document completion handle and explicit retirement keep queued callbacks safe.

**Tech Stack:** pinned Ladybird C++23/Rust, seL4 Microkit ARM64, UTM QEMU/HVF, Python3.

**Spec:** docs/superpowers/specs/2026-11-30-ladybird-native-completion-design.md

## Global Constraints

- Existing separate worktree; no staging/commit/push or protected-data/shared-main/Pixel-Wi-Fi changes.
- Preserve immutable predecessors and their source/build/verification evidence.
- Actual upstream state machine/PageTransitionEvent/WebIDL; no duplicate scheduler, successful stubs or ignored undefined symbols.
- Keep64KiB HTML/DOM text,512nodes,16inline/8external16KiB scripts, native resource/origin bounds and32active-document guard.
- Keep123 inherited host checks and every inherited native case; two normal4vCPU/HVF/2GiB cold boots,1600x1000/2x output, exact cleanup.
- No manual test/unlock/design questions; continuous inline execution; no implementation subagents.

## Review Focus

- Navigation during any readiness/script/completion callback must stop old queue shifts, layout/status writes and further events.
- Stop during a queued or executing completion phase must not fire readiness/DCL/load twice or strand the page.
- Queued work for permanently discarded native settings must release old documents; GC and timers must not preserve authority.
- Resource guards created/released by callbacks must drive upstream phases with genuine Promise/task ordering.
- Headless parsing, real Window parser attachment and frontend/history readiness must retain distinct valid lifetimes.

### Task 1: Real document completion and retirement

**Files:** Create experiments/ladybird-native-completion/{prepare.py,build.py,compose.py,profile.py,completion_profile.py,document_profile.py,window_profile.py,scripts_profile.py,frontend_profile.py,element_profile.py,completion.h,completion.cpp,vm_runtime.c,contract.py,contract_test.py,bridge.cpp,parser_host.h,parser_bridge.h,fixtures.py,gates.py,fixture_server.py,driver.py,exercise.py,gated_exercise.py,diagnose.py,runtime_utm.py,acceptance.py,acceptance_test.py,verify.py,record.py,README.md}. Generated source/headers/binaries/evidence only in build/ladybird-native-completion.

**Interfaces:** Consume immutable blocking-scripts manifests/loader, NativeHTML parser APIs and native script/resource accounting. Produce NativeCompletion::start(Document&), cancel(Document&), pending(Document const&), pending(); real EndState cancellation and safe task retirement; compatible NativeScripts::parser_finished/pump/stop_parser/retire. Frontend uses actual completion to settle status/history.

- [x] Add a pageshow/readiness fixture; observe immutable predecessor lacking actual page completion natively.
- [x] Restore actual upstream EndState, Document progress/readiness, PageTransitionEvent/bindings and supported complete-loading work with strict linking.
- [x] Restore actual Unix clock reads for complete-loading timestamps with only the existing RTC mapped read-only; test native time and reject authority drift.
- [x] Replace NativeScripts event dispatch with actual completion start/accounting; preserve parser attachment through completion and headless EOF.
- [x] Retire EndState/timers/queued discarded-document tasks; guard reentrant readiness/script/queued-event callbacks.
- [x] Preserve partial-page input and Stop semantics through pending parser and already-started completion; extend frontend idle/history readiness.
- [x] Test event identity/order/timing and stylesheet/deferred/async/image waits, Promise jobs, forced GC, held history/reload and navigation from every completion phase in disposable UTM.
- [x] Run inherited123 host checks plus fail-closed acceptance/retirement tests and focused native gates.
- [x] One fresh whole-change review; resolve accepted Critical/Important findings in one RED/GREEN fix pass.
- [x] Two complete normal cold boots with all ancestor/new cases; inspect frames and audit exact source/artifact/runtime identity/cleanup.
- [x] Record verification/task ledger; preserve uncommitted worktree, protected data and broader active goal.
