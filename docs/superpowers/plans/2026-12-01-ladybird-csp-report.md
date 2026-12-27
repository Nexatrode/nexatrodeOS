# Native Ladybird CSP Report Transport Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox syntax for tracking.

**Goal:** Route upstream CSP `report-uri` serialization through a restricted native HTTPS POST adapter so upstream `insertAdjacentHTML` security dependencies can link without the full Fetch stack.

**Architecture:** Keep upstream policy enforcement, violation event creation, and JSON serialization. Add a bounded report-only command and upload buffer to the existing isolated HTTPS worker; disallow credentials and redirects. Replace only the report network send in the staged upstream `Violation.cpp` candidate.

**Tech Stack:** Ladybird C++23/WebIDL, Rust no_std Microkit HTTPS worker, Python candidate builder and UTM fixture.

**Spec:** `docs/superpowers/specs/2026-12-01-ladybird-csp-report-design.md`

## Global Constraints

- Work only in this isolated worktree; do not touch saved wallet/chats, regular UTM VM, shared main, or Pixel/Wi-Fi work.
- Preserve existing GET behavior, TLS certificate verification, destination address policy, and CSP enforcement.
- No host networking, curl, filesystem, credentials, or redirect following in the report adapter.
- Bound report request body to 16 KiB, report response body to 64 KiB, and retain existing worker queue limit.

## Review Focus

- A hostile report body cannot exceed or overwrite its shared upload buffer.
- A 3xx response does not replay the CSP report to a new endpoint.
- Invalid/non-HTTPS/denied endpoints fail closed without relaxing the sink policy.
- Shared IPC layout remains identical in the C++ broker and Rust worker.
- Retiring a document cancels pending report delivery without stale callbacks.

### Task 1: Report-only HTTP request builder

**Files:** Modify `experiments/ladybird-native-network-next/https-worker/src/http.rs` and its tests.

**Interfaces:** `Url::csp_report_request(body: &[u8]) -> Result<Vec<u8>, Error>` produces a POST request with fixed content type and exact length; reject bodies over 16 KiB.

- [x] Add tests for POST target, fixed headers, exact length, body bytes, and body bounds.
- [x] Implement the bounded request builder.
- [x] Run Rust unit tests; GET framing regressions pass unchanged.

### Task 2: Isolated IPC upload and worker command

**Files:** Modify `experiments/ladybird-native-network-next/network.py`, `broker.cpp`, `broker.h`, `https-worker/src/main.rs`, and `https-worker/src/http.rs` tests.

**Interfaces:** Add a read-only-to-worker 16 KiB `https_upload` region; request metadata carries upload length and command 3 is reserved for CSP report POST. The worker accepts only command 1 GET, command 2 cancellation, or bounded command 3 report POST.

- [x] Add IPC/layout validation tests for shared region permissions, request layout, and size bounds.
- [x] Implement matching C++/Rust request metadata, read-only worker upload mapping, command validation, and report request construction.
- [x] Verify malformed commands and empty/oversized payload lengths fail closed in the same pure validator used by the worker; GET remains accepted.
- [x] Rebuild the isolated worker and browser candidate after changing the validation path.

### Task 3: Upstream CSP integration

**Files:** Modify `experiments/ladybird-native-network-next/cookie_js_prepare.py`; add focused tests under `experiments/ladybird-native-network-next/`.

**Interfaces:** The staged upstream `Violation.cpp` keeps upstream violation/event/JSON code and calls internal `NativeHTTPS::post_csp_report(endpoint, serialized_body, callback)`. Redirect responses fail and do not resubmit.

- [x] Add transformation/link-scope tests proving upstream report serialization and event code remain while full `Fetch::Fetching::fetch` is removed from the staged candidate.
- [x] Implement the candidate-only report-send transformation and compile/link the CSP/Trusted Types candidate.
- [x] Route the native classic-script adapter through upstream's inline CSP algorithm before compiling or running inline JavaScript.
- [x] Apply upstream request CSP checks before dispatching native external classic-script requests.
- [x] Verify the composed candidate links and boots without pulling the full Fetch closure into its final image.

### Task 4: Disposable UTM end-to-end verification

**Files:** Modify `experiments/ladybird-native-network-next/fixture_server.py`, `exercise.py`/runtime harness as needed, and its verification record.

- [x] Add a controlled page for a `require-trusted-types-for 'script'` sink violation with `report-uri`.
- [x] Compose and run only a disposable UTM image.
- [x] Verify a bounded HTTPS POST with serialized JSON arrives, the violation event fires, the sink stays blocked, report redirects are not followed, and same-origin GETs still work.
- [x] Verify a disallowed external classic script is denied before network dispatch and emits an upstream `script-src-elem` report.
- [x] Verify disallowed external stylesheet and image requests are denied before native transport dispatch, fire element error handlers, and emit `style-src-elem` / `img-src` reports.
- [x] Instantiate upstream `HTMLMetaElement` with a CSP-only candidate adapter and verify the upstream insertion algorithm blocks stylesheet/image fetches; confirm meta `report-uri` is removed.
- [x] Insert a CSP meta element through the DOM and verify its policy blocks a later image request before native transport dispatch.
- [x] Record exact test results and disposable fixture cleanup in the ignored build output.

The malformed/oversized IPC checks run as host tests against the worker's actual
validation function; the guest fixture does not forge raw shared-memory IPC.
The candidate implements only the upstream meta-CSP insertion path; other meta
pragmas and broader browser integration remain out of scope. This is targeted
behavior coverage, not full CSP/Trusted Types conformance.
