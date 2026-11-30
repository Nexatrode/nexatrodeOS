# Native inline styles Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans task-by-task.

**Goal:** Real upstream inline CSS and JavaScript CSSOM changes rendered natively and proven in disposable UTM.
**Architecture:** Checked generated overlays for Element/CSSStyleProperties, generated reduced IDL, and bounded upstream declaration parsing over immutable native-history engine. No duplicate cascade or custom parser.
**Tech Stack:** Freestanding C++, upstream LibWeb/LibJS/WebIDL, Rust TLS, Microkit/VirtIO, Python/QMP.
**Spec:** docs/superpowers/specs/2026-11-29-ladybird-native-inline-style-design.md

## Global Constraints
- Own native-inline-style source/stage; immutable history and sites prerequisites.
- No saved wallet/chats/regular VM/Pixel/shared main mutation, no commit/push requested.
- Keep existing authority and property whitelist. 4096-byte inline/value/serialized text,256-byte names,64 stored declarations.
- Two complete normal cold boots, all owned units recompiled/fingerprinted, reused engine accurately identified.

## Review Focus
- Generic CSSOM parser must not bypass property whitelist and introduce unported services/resource fetching.
- SameObject declaration identity survives attribute removal/replacement and detached-element retention.
- Inline priority must use existing cascade once and invalidate after CSSOM updates.
- Limits must reject safely before expensive parse and recover without trapping; setters cannot accumulate unbounded state.
- Generated IDL/headers, provenance and diskless UTM configuration must match tested artifacts.

### Task 1: Bounded real style overlay and bindings
Files: experiments/ladybird-native-inline-style/{inline_limits.h,inline_limits_test.cpp,inline_profile.py,profile_test.py,prepare.py,build.py,compose.py,verify.py}.
Interfaces: inline_limits admits text/name/declaration sizes; profile.prepare(stage) emits checked Element.cpp/CSSStyleProperties.cpp and three bindings in stage; compile seal covers generated/header/link inputs.
- [x] Write tests rejecting text/value4097,mutator name257,count65 and accepting exact bounds; whitelist equality with active native parser; checked overlays restore real parsing/setters and retain original source unchanged.
- [x] Run host RED (missing APIs), then implement policy and checked overlay using pinned functions; run GREEN under ASan/UBSan.
- [x] Generate reduced HTMLElement.style, CSSStyleDeclaration generic APIs and36 named property bindings (27 longhands and9 supported shorthands, per ledger ruling), maintaining interface enum ABI.
- [x] Compile UI/configured broker/Element/CSSStyleProperties/3bindings and guarded active parser; rebuild configured TLS worker; strict link/compose. Expected PASS without undefined native services. Source imports and generated sources must be in compile fingerprint, not only compose-time inventory.

### Task 2: Guest style and lifecycle tests
Files: fixture_server.py,exercise.py,utm.py in owned source.
Interfaces: real VirtIO/QMP interactions and scanout extend history suite; result.inline_style has all checks true; development reproducer cannot publish.
- [x] Add static inline attribute fixture; run against old Element object to observe native safe page-error RED. Fixture removed by exact UUID.
- [x] Add CSSOM object/PutForwards/serialization, named and generic setters, priorities/invalid CSS, inheritance, removeAttribute/removeProperty, detached-object, resource rejection, limits and safe-error/reload recovery checks.
- [x] Pixel/geometry evidence for size/color/display changes through real input; run GREEN. Continue inherited history/focus and retired resource/realm GC checks.

### Task 3: Two cold boots, review and record
Files: record.py,README.md; docs/ladybird-native-inline-style-verification.json.
Interfaces: recorder requires all final checks, two normal boots, actual config/compiled/generated inputs and confirmed cleanup; current manifests immutable.
- [x] Run full normal two-boot suite with fresh disposable UUID; actual scanout and JavaScript reports.
- [x] Fresh whole-milestone review; one Important/Critical fix pass with RED→GREEN and green suites; no redundant reviewer.
- [x] Run recorder and confirm UUID unregistered/bundle removed. Expected PASS all host tests/current hashes/two boots. Leave reviewable changes uncommitted; wider porting goal remains active.
