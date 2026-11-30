# Native Blocking Scripts Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans; implement inline, one fresh review at the end.

**Goal:** Run parser-blocking classic scripts asynchronously through the real upstream parser, with responsive partial pages and safe cancellation.

**Architecture:** New immutable-successor experiment over native-parser. GC-traced native parser sessions retain admission state across upstream resume tasks; parser scopes bind the correct session through nested work. Frontend EOF callbacks defer setup/readiness and keep loading/restoration pending; cancellation clears parser and queued script authority.

**Tech Stack:** pinned Ladybird C++23/Rust, seL4 Microkit ARM64, UTM QEMU/HVF, Python3.

**Spec:** docs/superpowers/specs/2026-11-30-ladybird-native-blocking-scripts-design.md

## Global Constraints

- Existing separate worktree, no staging/commit/push/branch changes, preserve predecessor source/evidence.
- No saved wallet/chats, regular VM, shared main or Pixel/Wi-Fi mutations; no manual tests/unlock questions.
- Actual HTMLParser/HTMLScriptElement/ClassicScript and native broker; no successful stubs, ignored undefined symbols or duplicate JS scheduler.
- Retain64KiB HTML,512 nodes,16 inline scripts,8 external scripts,16KiB script source and existing resource/origin/depth/attribute limits across resumes.
- Two complete normal diskless4vCPU/HVF boots, actual keyboard/tablet,1600x1000/2x scanouts and exact cleanup.

## Review Focus

- Old queued resumes/completions must neither access freed session state nor execute in a new Document.
- Source/node/admission counters must survive waits and forced GC, without retaining completed sessions.
- EOF/style/readiness callbacks can synchronously navigate; no old setup, layout or status writes may follow.
- Stop and failed scripts must terminate the wait and preserve usable partial content without executing the stopped script/tail.
- Real page JavaScript nesting and Promise checkpoints must retain correct realm, currentScript and defining records.

### Task 1: Native parser pause/resume lifecycle and frontend

**Files:** Create experiments/ladybird-native-blocking-scripts/{prepare.py,profile.py,bridge.cpp,parser_host.h,parser_bridge.h,build.py,compose.py,fixtures.py,gates.py,fixture_server.py,exercise.py,acceptance.py,acceptance_test.py,verify.py,record.py,runtime_utm.py,README.md}; generated source/evidence only in build/ladybird-native-blocking-scripts.

**Interfaces:** Consumes immutable native-parser manifests/loader and native NativeHTML/NativeScripts/NativeHTTPS APIs. Produces compatible parse entry points plus after_parse(Document&,Function<void(char const*)>), pending(Document const&), pending(), cancel(Document&) and scoped parser-session activation for real run/resume callbacks. NativeScripts retirement/stop integrate cancellation; no JS I/O authority added.

- [x] Add ordered ordinary-src fixture; observe immutable predecessor rejection/early tail natively.
- [x] Retain quota state in GC-owned parser sessions and activate it across actual run/resume/finish/cancel paths.
- [x] Enable ordinary external classics and stylesheet-blocked inline execution, with native EOF frontend and Stop integration.
- [x] Prove ordered scripts/Promise checkpoints, clickable partial DOM before fixture release, stylesheet waits and forced GC.
- [x] Test failure, Stop/navigation/reload/history, reentrant callback navigation, quota continuity and realm cleanup with native RED/GREEN cases. Focused cases and first full normal boot passed; the separate two-boot final gate remains pending.
- [x] Run inherited111 host checks plus new boundary tests and focused native gate.
- [x] One fresh whole-change review; resolve accepted Critical/Important findings in one RED/GREEN fix pass.
- [x] Run two complete normal cold boots; inspect frames; audit current sources/artifacts/runtime identity and exact cleanup.
- [x] Record verification/ledger and preserve uncommitted worktree, protected data and the broader active goal.
