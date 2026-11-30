# Native Ladybird public sites Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Native public HTTPS pages with recoverable bounded-profile failures and verified input/navigation/cleanup.
**Architecture:** Derive an owned experiment from the immutable HTTPS stage; add independent host authority, token-boundary admission and recoverable frontend state.
**Tech Stack:** C++ LibWeb/LibJS, Rust parser/TLS, seL4 Microkit, VirtIO, Python UTM acceptance.
**Spec:** docs/superpowers/specs/2026-11-29-ladybird-native-sites-design.md

## Global Constraints
- Only disposable diskless UTM. No saved wallet/chats/regular VM/Pixel Wi-Fi/shared main checkout mutations.
- Public allowlist exactly example.com, www.iana.org, www.w3.org on 443; guest DNS/TCP/TLS and ordinary public roots.
- Same-origin subresources/redirects; only 301/302/303/307/308, four hops; no downgrade.
- HTTPS body 65536 bytes, headers 16384, URL 2047 ASCII bytes; existing resource limits retained.
- Own experiment/stage; no prerequisite edits. No commit/push in this task.

## Review Focus
- Malformed deep/adoption-agency HTML: quota failure returns to browser without invalid node handles.
- Foreign/template/custom elements: reject before Rust requests unavailable DOM behavior.
- CSS/paint/control limits: page failures must not terminate guest or leave invalid hit targets.
- Interrupted/failed replacement: discard old Window before callbacks and do not commit stale response.
- DNS/certificate/redirect failures: worker independently denies authority and navigation recovers.

### Task 1: Owned experiment and public authority
Files: experiments/ladybird-native-sites/{prepare.py,build.py,compose.py,network.py,policy.h,policy_test.cpp,verify.py,https-worker/**}.
Interfaces: retain NativeHTTPS API/wire ABI; exact worker allowed(host,port).
- [x] Add host tests accepting three public origins and rejecting lookalikes, ports, userinfo, malformed URLs and nonredirect 3xx.
- [x] Run against predecessor and observe policy failures.
- [x] Derive owned build, implement both authorities, DNS-length guard and redirect status predicate.
- [x] Run host tests and strict target build.

### Task 2: Recoverable bounded page construction
Files: owned parser profile/generator, native_css.cpp, painter.cpp, error state helper.
Interfaces: NativeHTML::try_parse(Document&,StringView,bool) returns error string/null; legacy parse wrapper retains baseline ABI. Rust token-boundary guard rejects expected content limits without unwinding.
- [x] Add deterministic fixture cases for unsupported SVG/template/custom, oversized attributes/nodes/text, CSS and painter limits, script errors, malformed HTML.
- [x] Observe failing baseline guest/host contracts.
- [x] Implement admission, safe parse cleanup, ordinary HTML support, bounded inline styles and page error UI with Reload retry address.
- [x] Run behavioral host tests and target build; preserve old checks.

### Task 3: Disposable UTM acceptance and evidence
Files: owned exercise.py, utm.py, record.py, README.md; docs/ladybird-native-sites-verification.json.
Interfaces: validation.json passed only when all requested checks complete, source/artifact/config hashes exact.
- [x] Test controlled errors then recovery to working form, pending navigation cancellation, Stop/Reload/Back/address input and GC cleanup.
- [x] Load three explicit real URLs using guest DNS/public TLS; record status/final URLs and scanout; interact and navigate away.
- [x] Run two full cold boots, inherited regression groups, host suite and strict link.
- [x] Fresh final review; fix important findings with RED→GREEN evidence. Record results/limitations and confirm disposable cleanup. Leave diff uncommitted.
