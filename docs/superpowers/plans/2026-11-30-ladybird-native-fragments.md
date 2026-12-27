# Native Same-Page Navigation Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans inline; one fresh review at the end.

**Goal:** Native fragment links, real location.hash and same-document history scroll restoration.

**Architecture:** Immutable successor over native-completion. Real Location/HashChangeEvent/Document target algorithms connect to bounded native URL/history/viewport services. Document identity tags distinguish live same-document entries from cross-document reloads.

**Tech Stack:** Pinned Ladybird C++23/Rust/WebIDL, seL4 Microkit ARM64, Python3, UTM QEMU/HVF.

**Spec:** docs/superpowers/specs/2026-11-30-ladybird-native-fragments-design.md

## Global Constraints

- Existing isolated worktree; no protected data, shared main, Pixel/Wi-Fi, staging/commit/push changes.
- Immutable completion predecessor and all ancestors/source/build/evidence.
- Existing32entry history,2048byteURLs,64KiBHTML/DOM,512nodes and resource/script bounds; unchanged authority.
- Real upstream platform objects/bindings/target resolution; native adapters explicitly identified, no successful stand-ins.
- Retain136host checks,128native groups/167scanouts per boot; two full4vCPU/HVF2GiB1600x1000/2x diskless boots.

## Review Focus

- URL mutation during parsing or held resources must preserve document/request identities and late-resource validity.
- Reentrant hashchange callbacks must preserve queued order, suppress retired-document work and avoid stale status/scroll writes.
- Same-URL document reload must not allow older history entries to masquerade as the current live document.
- Missing/hidden/removed/percent-decoded targets and user scroll/focus must settle without an unwanted viewport jump.
- Invalid/oversized URLs and full history truncation must fail atomically without altering actual Document URL or network authority.

### Task 1: Native fragments, Location and history

**Files:** Create experiments/ladybird-native-fragments/{prepare.py,profile.py,bindings.py,location_profile.py,frontend_profile.py,fragment.h,history.h,history_test.cpp,history_test.py,build.py,compose.py,fixtures.py,fixture_server.py,driver.py,exercise.py,acceptance.py,acceptance_test.py,verify.py,runtime_utm.py,record.py,README.md,diagnose.py}. Generated outputs stay in build/ladybird-native-fragments.

**Interfaces:** Consume immutable completion manifests, NativeScripts::active, real Document/Window and UsedValues layout. Produce same-document native navigation/scroll callbacks for Location and Document, real queued HashChangeEvent and tagged bounded history. Preserve predecessor frontend entry points and all full regression cases.

- [x] Observe predecessor location/fragment failure natively; write failing tagged-history/acceptance tests.
- [x] Prepare successor-owned real Location/hash and HashChangeEvent bindings, Window getter, real Document target resolution; strict compile/link.
- [x] Connect same-document URL/history updates and target geometry; queue genuine events; distinguish reloads by identity and preserve reentrant safety.
- [x] Connect initial fragment settlement, delayed layout, explicit scroll/focus cancellation and cross-document/Reload behavior.
- [x] Native focused RED/GREEN gates for links/hash/events/history/bounds/lifecycle and every review-focus case.
- [x] Fresh inherited136host plus successor tests; one final read-only review and one accepted-findings RED/GREEN pass.
- [x] Two complete normal cold boots with all ancestor/new cases; inspect scanouts and audit exact source/runtime/authority/cleanup.
- [x] Record verification and task ledger; preserve worktree and broader active goal.
