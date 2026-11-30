# Native Ladybird history Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Back/Forward history with restored scroll, and correct offscreen Tab reveal, proven in disposable UTM.
**Architecture:** A bounded URL/scroll model and UI navigation coordinator over unchanged native TLS/DOM/layout services. Only the owned UI and configured broker compile anew; engine artifacts remain verified prerequisites.
**Tech Stack:** Freestanding C++, LibWeb/LibJS, Rust TLS, Microkit/VirtIO, Python UTM/QMP.
**Spec:** docs/superpowers/specs/2026-11-29-ladybird-native-history-design.md

## Global Constraints
- Existing isolated worktree. No saved data/regular VM/shared main checkout/Pixel Wi-Fi mutations.
- Own native-history source/stage; immutable native-sites prerequisite and unchanged authority.
- 32 entries, 2047-byte serialized URLs, no document/form cache or disk persistence.
- Two complete cold boots, real VirtIO keyboard/tablet, matching fingerprints and confirmed exact-UUID deletion.
- No commit/push requested.

## Review Focus
- Stop/failure/supersession must leave the displayed entry and forward branch correct.
- Restored scroll must survive delayed layout without fighting later user scroll/focus.
- Error replacement and redirects must not create extra entries.
- Duplicate/absent IDs and same-control focus wrap must reveal the actual current control.
- Reused object provenance and helper modules must be fingerprinted; partial tests or retained VMs cannot publish success.

### Task 1: Bounded history and scroll policy
Files: experiments/ladybird-native-history/{history.h,history_test.cpp,verify.py}.
Interfaces: fixed-capacity History entries URL+scroll; push/replace/traverse return success without mutating on rejection. ScrollRestore keeps desired offset until settled or user override. Focus reveal helper clamps geometry.
- [x] Write behavioral tests for three-entry traversal, independent offsets, Reload preservation, forward truncation, capacity eviction, invalid URL/index/NaN scroll, delayed height and user override.
- [x] Run RED, implement model, run GREEN with compiler warnings and sanitizers where available.

### Task 2: Navigation and focus integration
Files: owned painter.cpp/forms.inc, prepare.py/build.py/compose.py and small prerequisite import helpers.
Interfaces: navigation kind Push/Replace/Traverse; commit only on installed document, generation/ticket cancellation; capture applies ScrollRestore; focus reveal uses ControlHit.target.
- [x] Add guest regression fixtures for tall A/B/C, delayed CSS, failures and offscreen absent/duplicate controls; observe the original wrong behavior where practical.
- [x] Integrate common packaged/HTTPS history, visible Forward + shortcuts, transactional navigation and restoration.
- [x] Fix focus geometry by target identity after focus handlers.
- [x] Compile owned units and configured TLS worker, strict link, compose normal/poll loaders with exact inherited and owned source/artifact hashes.

### Task 3: Disposable acceptance and handoff
Files: own fixture_server.py, exercise.py, utm.py, record.py, README.md; docs/ladybird-native-history-verification.json.
Interfaces: validation.json has passed only after all defined checks and cleanup; record requires two full runs and current hashes.
- [x] Run focused guest regressions, including keyboard/visible buttons, failed/stopped/replaced loads, delayed restoration and actual offscreen control visibility/edit/click.
- [x] Run two complete cold boots with representative engine/resource/input/error/GC regression coverage; save scanout evidence.
- [x] Fresh final review, one fix pass with RED→GREEN and green suites.
- [x] Revalidate/publish exact evidence, confirm cleanup and scoped Git status; leave reviewable changes uncommitted.
