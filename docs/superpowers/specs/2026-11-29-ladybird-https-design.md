# Native Ladybird controlled HTTPS

The approved next milestone connects the verified image fixture to native HTTPS and proves a controlled HTML page with external CSS, classic JavaScript, PNG and JPEG. Derive a new owned `experiments/ladybird-native-https` and ignored `build/ladybird-native-https` stage; keep earlier experiments immutable. Stay in this separate worktree. Saved wallet/chats, the regular VM, main checkout and all Pixel/Wi-Fi code/hardware remain outside scope.

## Approach

Reuse the existing BSD Rust HTTPS worker/HTTP/TCP implementation and guest HTTPS library behind an owned worker entry point. Keep the TLS worker separate from native TCP and physical entropy protection domains. The isolated TLS worker reads the trusted PL031 RTC mapping directly. An owned C++ adapter implements Ladybird ResourceLoader callbacks; top-level fetch feeds verified UTF-8 HTML into the real Document/parser and retains existing upstream CSS, script and image cells. This preserves native seL4/Microkit operation without adding a POSIX layer or network MMIO to the browser. Copying NetSurf's GPL frontend fetcher is unnecessary; implement a new BSD adapter against the documented wire protocol.

Use generated, short-lived fixture certificates trusted only by the explicit disposable worker build. Host servers bind loopback; the guest reaches them through QEMU user networking at 10.0.2.2. Select and record two available ports before compilation: valid fixture and bad-certificate fixture. The worker independently enforces the two loopback authorities. Frontend subresources are same-origin only; navigation may target the allowed fixture origins but bad TLS must fail. Redirects remain same-origin HTTPS and have a four-hop bound. No certificate bypass or OS keychain trust changes.

## Behavior and bounds

- Asynchronous single-flight worker with at most16 frontend queued jobs; request IDs prevent stale reply delivery. Stage shared-page body data at most16KiB per UI turn; header parsing and final bounded engine delivery remain synchronous. URLs at most2047 bytes, headers16KiB, HTML64KiB; preserve CSS/JS16KiB and image64KiB limits. Worker HTTP body cap remains2MiB. Real image codec limits/workspace remain unchanged.
- Preserve HTTP status and MIME headers; reject malformed metadata, unsupported schemes/methods/origins, over-limit or failed responses. Do not execute or parse an error body as the requested resource.
- Keep the current page until top-level fetch succeeds. Verified response final URL establishes the new Document/settings origin and relative URL base. Recheck navigation generation before committing it.
- Cancel queued/active document work when navigating away. Clear callback/owner roots, suppress late replies, and allow the next request to proceed. Invoke callbacks through stable roots so reentrant navigation/GC cannot destroy a batch.
- Loading/status, Home, Reload, Stop and address navigation use the controlled host routes. Native input and frame updates continue during delayed responses.

## Acceptance

Host contracts cover authority, origin/redirect policy, wire metadata/queue bounds and ephemeral TLS setup. Test actual guest TCP/TLS/RTC/entropy with the controlled host server, certificate rejection, same-origin redirect, HTTP downgrade/cross-origin rejection, missing/oversized resources, Stop, delayed old navigation and recovery. Confirm real stylesheet ownership, ClassicScript execution, PNG/JPEG natural dimensions and screenshot colors; exercise a real input while loading. Check old Window/image/script lifetimes after cancellation. Retain inherited local regressions (61 groups) in the full run and require two normal cold boots with exact source/artifact fingerprints and licenses. No saved data/disks/shares/clipboard/host USB. Network authority is deliberate and fixture-restricted.

This remains a restricted experimental browser: not arbitrary Internet browsing, full Fetch/CORS/CSP, production codec isolation, modules, responsive images or full LibGfx rendering. The native fixture CA is not a production trust root. The existing finite LibJS fixture entropy is not used for TLS.
