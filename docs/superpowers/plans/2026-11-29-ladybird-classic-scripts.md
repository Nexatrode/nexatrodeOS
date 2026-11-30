# Native Ladybird classic scripts Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [x]`) syntax for tracking.

**Goal:** Run external classic scripts through genuine upstream HTMLScriptElement and ClassicScript in disposable native UTM.

**Architecture:** Derive a separate experiment from the verified stylesheet fixture. Keep actual upstream cells, Document script queues and script records, replacing unavailable fetching with a bounded package adapter. The native parser host coordinates readiness and navigation retirement.

**Tech Stack:** pinned Ladybird C++, Rust HTML parser, generated WebIDL, native seL4/Microkit, Python build and UTM/QMP harness.

**Spec:** docs/superpowers/specs/2026-11-29-ladybird-classic-scripts-design.md

## Global Constraints

- Pin Ladybird at 162412c81a44f37b9aa5686a431c1c5b0f9dd31c.
- Work only in this existing linked worktree; preserve the stylesheet experiment and build stage.
- No saved wallet, chats, regular VM, Pixel Wi-Fi code, main checkout or hardware sessions are modified.
- New disposable 4-vCPU accelerated UTM only; no drives, network, shares, clipboard or host USB.
- At most 8 admitted external scripts/document, 16 outstanding loads, 16 KiB/script; retain aggregate 32-request ResourceLoader bound.
- Genuine classes and visitors; no fake parser, objects, vtables, masked unresolved imports or second external-script executor.
- Native parser API additions are explicit source-profile adaptations, with all consumers rebuilt and fingerprinted.
- Package UTF-8 text/javascript only; parser defer/async and dynamic async/ordered classics only. Modules/importmaps and external parser blocking are explicit denials; data blocks inert.
- Preserve inline baseline and all inherited 22 stylesheet checks, 18 interaction groups and baseline assertions.
- No full Fetch/CSP/Trusted Types, networking, POSIX, production-untrusted-code or secure-erasure claims.

## Review Focus

1. A load/error handler navigates synchronously while an ordered queue drains: old cleanup must not touch the replacement document (Task 1 reentrant-navigation test).
2. A loading element changes src, detaches and reinserts: original script runs at most once and removal alone does not cancel it (Task 1 started-element tests).
3. Script admission/response limits and shared transport exhaustion: bounded error and subsequent page usability (Task 1 boundary tests).
4. An exception listener itself throws: cancelable real ErrorEvent without unbounded recursion (Task 1 exception tests).
5. Retired script/realm roots and pending jobs survive collection: no stale execution or leaked document (Task 2 navigation/GC tests).

### Task 1: Upstream classic-script lifecycle and native parser coordination

**Files:** Create experiments/ladybird-native-scripts/ from stylesheet source, excluding caches; add scripts.cpp, scripts.h, scripts.inc and script fixtures. Adapt prepare.py, build.py, resources.cpp, painter.cpp, assets.py and generated profiles in owned build/ladybird-native-scripts/.

**Interfaces:**
- Consume NativeLinks::initialize(Document&), NativeLinks::fetch(Document&, URL, GC::Ref<Completion>), NativeResources::pending() (add native image-work count).
- Produce NativeScripts::begin(Document&), parser_created(HTMLScriptElement&), parser_finished(Document&), pump(), retire(), pending(), audit(); these use actual Document queues and genuine script cells.
- Explicit nonvirtual HTMLScriptElement native parser/retirement entry points retain upstream field layout. Document readiness/currentScript bindings expose actual members.
- Produce script lifecycle trace assertions consumed by exercise.py/utm.py; preserve inherited trace contracts.

- [x] Write guest assertions for HTMLScriptElement identity, currentScript, reverse-completion defer order, async+defer precedence, dynamic async default and async=false ordering. Run against unchanged cloned baseline and retain the failing guest trace.
- [x] Profile real HTMLScriptElement preparation/readiness/execution, actual ClassicScript/Script, generated bindings and parser entry points. Remove NativeResources external-script execution; retain images/probes. Use native fetch adapter with asynchronous errors and exact bounds.
- [x] Implement native loading→interactive→complete coordination, real DOMContentLoaded/Window load, native cancelable ErrorEvent reporting and exception recursion guard. Add native source-profile queue retirement and same-stack fixture navigation hook.
- [x] Add and run guest tests for missing/empty/invalid src, wrong MIME, 16 KiB boundaries, ninth admission, detached/reinserted/changed src, inert data, rejected modules, syntax/runtime exceptions with element load, reentrant insertion/navigation and throwing error listener. Watch missing behaviors fail before fixes.
- [x] Build strict native ELF and run disposable one-boot development fixture: python3 experiments/ladybird-native-scripts/prepare.py; python3 experiments/ladybird-native-scripts/build.py; python3 experiments/ladybird-native-scripts/compose.py; python3 experiments/ladybird-native-scripts/utm.py --template build/ladybird-native-web/config-positive.plist --boots 1. Expected: inherited and script assertions pass, no unresolved strong imports.
- [x] Commit scoped native experiment only after passing development fixture. Task completion command: python3 experiments/ladybird-native-scripts/verify.py.

### Task 2: Full disposable acceptance, provenance and lifetime recovery

**Files:** experiments/ladybird-native-scripts/{verify.py,exercise.py,utm.py,harness_test.py,record.py,README.md}; docs/ladybird-native-scripts-verification.json.

**Interfaces:** Consume Task 1 NativeScripts trace assertions and full inherited fixtures; output two-boot fingerprinted verification JSON and bounded authority/cleanup contracts.

- [x] Add contract tests for actual script source/header/binding inputs, strict links, quotas and complete provenance. Add script queue/guard/realm GC and navigation cleanup assertions to real input harness; retain failure tests for registration/start/stop timeouts.
- [x] Run python3 experiments/ladybird-native-scripts/harness_test.py and verify.py. Expected: all inherited and new host contracts pass. New behavior tests must fail before their corresponding harness/contract fixes.
- [x] Run full prepare/build/compose (no --only) then caffeinate -di python3 experiments/ladybird-native-scripts/utm.py --template build/ladybird-native-web/config-positive.plist --boots 2 --keep-running. Expected: two cold boots, inherited 22 stylesheet checks/18 interaction groups and new script checks, real input/visible scanout, no pending guards/queues, retired cells/realms collected.
- [x] Record exact sources, adapted headers, generated bindings, objects, artifacts, licenses and runtime results using record.py; document limits and retained disposable VM. Validate JSON and verify.py, inspect git diff --check/status, commit scoped evidence.
- [x] Request one fresh-context whole-branch review under executing-plans; fix Important/Critical findings with RED→GREEN plus full affected suite. No shared main push without subsequent user authorization.

## Self-review

Both tasks cover the approved spec. Task 1 owns lifecycle, bounded transport and errors; Task 2 owns full regression/lifetime/provenance evidence. Task 2 consumes the exact trace/API contract from Task 1. No additional design approval is needed: the user explicitly approved this concrete design and inline implementation.

## Final review and verification

The fresh-context review found four Important issues. Real guest regressions reproduced each: parser-created data/type/empty/EOF handling, navigation from successful/failed PNG callbacks, independent script/stylesheet capacity, and navigation during readiness events. The fixes passed the expanded full suite in two normal 4-vCPU accelerated cold boots: 41 interaction groups, 22 inherited stylesheet checks, real input/scanout, and retired-realm collection per boot. Eleven host contracts and six lifecycle harness checks passed.

The expanded fixture needed an owned finite 64 KiB host-entropy pool; its generated seed stays ignored, is reused for fixture rebuilds/cold boots, and is not a production service. The immutable prerequisite was preserved. RED traces remain in the owned ignored build stage.

One Minor wording issue is deferred: the F9 result description calls its missing-asset probe a stale external script; later script trials separately verify stale scripts.

Execution stayed inline on the approved design and reused the same two full cold boots for the feature and acceptance gates. The independent reviewer inspected code and this session supplied the actual VM evidence. Trusted packaged pages, unavailable advanced script/network/policy features, bounded parser capacity, inherited rendering/timer/driver/entropy limits and lack of secure erasure remain explicit boundaries. No integration or push to main was performed.
