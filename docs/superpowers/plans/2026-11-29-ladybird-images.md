# Native Ladybird Images Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox syntax for tracking.

**Goal:** Real upstream image elements load bounded PNG/JPEG resources and survive source changes and navigation in disposable UTM.

**Architecture:** A new experiment derives immutably from classic scripts. Real upstream image/request cells retain lifecycle and GC ownership; bounded package transport and static bitmap decoding implement the native platform boundary.

**Tech Stack:** pinned Ladybird C++/Rust, freestanding stb_image C, Python harness, Microkit aarch64, UTM.

**Spec:** docs/superpowers/specs/2026-11-29-ladybird-images-design.md

## Global Constraints

- Package-only, diskless 4-vCPU accelerated UTM at 1600×1000 and 2×.
- No saved data, regular VM or Pixel/Wi-Fi changes.
- 64 KiB encoded, 512/side, 65,536 pixels/image, 16 outstanding loads, 2 MiB decoded storage.
- Retain genuine upstream class fields and GC visitors; document native profiles.

## Review Focus

- Source changes and cache hits must not dispatch obsolete callbacks.
- Navigation from a callback must not use retired document state or invalidate an executing callback.
- Corrupt/oversized images and exhausted budgets must fail without aborting the guest.
- Shared images and retired documents must release guards and decoded memory.
- Image changes must repaint and reflow using genuine intrinsic dimensions.

### Task 1: bounded native image integration

**Files:** new experiments/ladybird-native-images/{prepare.py,images_profile.py,images.cpp,images.h,image.c,build.py,assets.py,resources.cpp,verify.py}; inherited fixture files copied into the new owned directory.

**Interfaces:** NativeImages exposes image fetch/decode/retire/pending/paint services to genuine image cells and NativeResources; upstream element state remains authoritative.

- [x] Add host decoder behavior tests and guest assertions for genuine image element identity, PNG/JPEG dimensions, alpha and malformed inputs; observe RED.
- [x] Derive immutable source stage, generate limited image WebIDL, connect genuine cells and bounded platform decoder/transport.
- [x] Strict-link, run decoder and authority/cell contracts, inspect logs.

### Task 2: lifecycle and navigation recovery

**Files:** images_profile.py, images.cpp, image_checks.inc, painter.cpp, exercise.py.

**Interfaces:** lifecycle uses the current NativeScripts document identity; resource readiness counts outstanding image work; painting reads the current ImageRequest.

- [x] Add RED guest tests for dynamic src/shared loads, stale completions, quota failure/recovery, navigation during fetch and from load/error listeners.
- [x] Implement bounded admission/cache, callback retirement and generation checks; preserve intrinsic sizing and existing baseline behavior.
- [x] Run targeted disposable UTM checks and inspect actual input/scanout and GC diagnostics.

### Task 3: full acceptance and review

**Files:** utm.py, harness_test.py, record.py, README.md, docs/ladybird-native-images-verification.json.

**Interfaces:** recorder accepts only full rebuild and two normal cold boots with matching fingerprints and all required guest markers.

- [x] Full rebuild, strict-link and host contracts/harness tests.
- [x] Two full normal cold boots with inherited scripts/styles/forms plus image tests and screenshot evidence.
- [x] Fresh independent final code review, fix important findings with RED→GREEN regression tests.
- [x] Record verification and honest limitations; preserve one passing disposable fixture. No push requested.
