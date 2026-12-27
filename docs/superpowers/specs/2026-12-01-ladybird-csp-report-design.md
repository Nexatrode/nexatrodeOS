# Native Ladybird CSP Report Transport

## Intent

Allow the upstream `insertAdjacentHTML` implementation to retain its real
Trusted Types and CSP violation behavior without linking the entire upstream
Fetch stack into the Microkit browser profile. The platform adaptation sends
`report-uri` payloads through the browser's existing isolated HTTPS worker.

## Goals

- Preserve upstream CSP decision-making, violation event dispatch, and JSON
  serialization.
- Add a bounded HTTPS POST path restricted to internal CSP reports.
- Keep TLS certificate validation, destination address policy, cancellation,
  and worker isolation in force.
- Prove the method, content type, payload, redirect behavior, and bounds in a
  disposable UTM guest with a loopback-controlled TLS fixture.

## Non-goals

- Implement the full upstream Fetch API or `report-to`/Reporting API.
- Enable HTTP report endpoints, cookies, credentials, or redirect following.
- Change origin policy or grant Ladybird filesystem, process, or POSIX access.

## Approaches

1. Link upstream Fetch request, streams, cache, and reporting machinery. This
   retains the broadest upstream surface but the measured candidate expands
   from 7 unresolved symbols to 87 and pulls unrelated platform interfaces.
2. Suppress or stub CSP report delivery. This avoids the link dependency but
   loses requested observable behavior and risks hiding policy violations.
3. **Use a report-only native HTTPS POST adapter (chosen).** Keep upstream
   policy checks, event creation, and serialization; adapt only the final
   network send. The existing broker already owns TLS and destination policy.
   Restrict the new command to HTTPS CSP reports, fixed content type, bounded
   body, no credentials, no redirects, and bounded queue depth.

## Constraints and behavior

- Reuse the current isolated browser-to-worker channel and destination
  authorization; do not call host curl or host networking from the browser.
- Cap report bodies at 16 KiB and response bodies at the existing 64 KiB
  browser delivery bound. Oversize, invalid, non-HTTPS, denied, or redirected
  reports fail closed and do not affect DOM enforcement or event dispatch.
- Keep the API internal to the browser CSP implementation, not script-visible.
- Retain the existing native GET behavior unchanged.

## Verification

Rust HTTP framing tests prove a POST has the exact path, fixed
`application/csp-report` content type, exact content length, body bytes, and
no injected headers. Worker/IPC checks reject malformed command, oversized
body, and redirect responses. A disposable UTM fixture must observe a real
report POST and verify the serialized JSON, while confirming the original
policy violation still blocks the sink and dispatches
`securitypolicyviolation`. Existing Ladybird browser regressions and cold boot
checks remain required before enabling the candidate.
