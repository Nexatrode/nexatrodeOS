# Native Ladybird HTTPS Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans for inline implementation and one final fresh review.

**Goal:** Load a controlled native HTTPS page and its CSS/JS/PNG/JPEG resources in disposable UTM with cancellation and verified TLS.

**Architecture:** Immutable image prerequisite; separate native Rust HTTPS worker; bounded C++ ResourceLoader adapter and document navigation; loopback TLS fixture.

**Tech Stack:** pinned Ladybird, freestanding C++/Rust, rustls, Microkit, QEMU VirtIO networking, Python TLS server/UTM harness.

**Spec:** docs/superpowers/specs/2026-11-29-ladybird-https-design.md

## Global Constraints

- Separate owned HTTPS experiment/build; no saved data, regular VM, main checkout, Pixel/Wi-Fi edits or hardware operations.
- Two explicit loopback authorities; verified fixture CA; same-origin HTTPS subresources/redirects; four redirect hops.
- At most16 queued jobs; URL2047 bytes; headers16KiB; HTML64KiB; existing CSS/JS16KiB, image64KiB, worker2MiB limits;16KiB/UI-turn shared-page body staging.
- Retain genuine upstream engine cells and existing codec bounds; no new POSIX service or browser network MMIO.

## Review Focus

- Reentrant navigation/GC during response delivery must not release an executing callback or commit an old page.
- Cancellation/new request races must not deliver stale shared-page responses or block following work.
- Origin/redirect/MIME/status checks must happen before processing active content.
- Transport, certificate and limit failures must preserve a usable page and allow recovery.
- Fixture CAs, keys, listeners, worker capabilities and source provenance remain isolated and explicit.

### Task1: fixture, transport and authority

**Files:** new experiments/ladybird-native-https/{prepare.py,network.py,contract.py,fixture_server.py,https-worker,broker.cpp,broker.h,policy_test.cpp,verify.py}.

**Interfaces:** native bounded asynchronous GET/cancel/poll with rooted completion; ResourceLoader receives actual HTTP metadata/body. Worker wire protocol matches existing Rust transport.

- [x] Read prerequisite fingerprints and run baseline contracts.
- [x] Add failing host policy/wire/fixture contracts and verify RED.
- [x] Build owned worker with independent loopback authority enforcement and ephemeral CA.
- [x] Compose isolated network/entropy PDs and the TLS worker RTC mapping and browser request-RW/response-RO maps; verify authority and strict link.

### Task2: Ladybird loader and navigation

**Files:** resource_loader_profile.py, broker.cpp/h, painter.cpp, window_host.cpp, build.py, fixture_server.py, fixture assets and guest checks.

**Interfaces:** ResourceLoader HTTPS callback bridge; top-level fetch installs verified HTML with final origin/base URL; cancellation retires old-document jobs.

- [x] Write guest checks for controlled CSS/JS/PNG/JPEG and early errors; observe RED.
- [x] Implement loader bridge, bounded redirects, origin rules and cancellable top-level loading/status.
- [x] Exercise delayed input/navigation, bad certificates, blocked schemes/origins, missing/oversized resources, stale replies and recovery in disposable UTM.

### Task3: full acceptance and handoff

**Files:** utm.py, exercise.py, verify.py, harness_test.py, record.py, README.md, docs/ladybird-native-https-verification.json.

- [x] Full build and complete host contracts.
- [x] Two normal cold boots, inherited61 groups plus HTTPS checks, genuine input and scanout.
- [x] One fresh final code review; important fixes use RED→GREEN and rerun full acceptance.
- [x] Record source/artifact/license fingerprints and honest limitations; retain at most one passing owned fixture. No push requested.
