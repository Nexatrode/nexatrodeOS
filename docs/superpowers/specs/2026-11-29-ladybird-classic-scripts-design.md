# Native Ladybird classic-script lifecycle

Status: proposed design. The user approved continuing with the classic-script
milestone; this document is the concrete design for review before implementation.

## Intent

Advance the native Ladybird experiment by replacing its external-script
post-parser executor with genuine upstream HTMLScriptElement and ClassicScript
objects. Preserve the working stylesheet, Window, forms, input and painting
fixtures. Continue using native seL4/Microkit services and the existing packaged
resource transport.

The preceding stylesheet milestone is published on main at
510ae40aa94d2fb0633db6271e8f4b1e25c88322. Its experiment and ignored verified
build stage are the immutable prerequisites for this work.

## Approaches

The proposed approach is real upstream script-element preparation, readiness and
execution with a bounded native package-fetch boundary. This follows the user's
choice to progress toward upstream Ladybird behavior and removes a second copy
of script lifecycle logic.

Extending the existing generic-element executor would be quicker, but would
leave ordering and lifecycle decisions outside the engine. Connecting full Fetch,
modules and HTTPS in the same milestone would expand transport, policy and graph
loading work beyond the agreed classic-script step. Those remain later stages.

## Goals and observable behavior

- Create genuine HTMLScriptElement cells with generated, deliberately limited
  WebIDL bindings. Use genuine upstream ClassicScript records for execution.
- Parser-created external classic scripts with defer execute after parsing, in
  document order, and retain the existing conservative stylesheet-load gate.
  This is not a claim to have ported all parser/style blocking algorithms.
  Deliberately reversed
  completion order must not reverse execution order.
- Dynamically inserted external classic scripts use upstream async defaults;
  setting async=false before insertion gives insertion-order execution.
- Respect already-started and preparation-document checks. Changing src on an
  already-started element must not turn it into a reloadable stylesheet.
  Detaching/reinserting a started element must not execute it twice. Removal alone
  must follow upstream script semantics, rather than inventing cancellation.
- Make missing assets, invalid URLs, wrong MIME, syntax errors and runtime
  exceptions observable while leaving the page and subsequent work usable.
  Derive load/error event expectations from the pinned upstream script algorithms:
  successful fetch and JavaScript execution errors are separate outcomes.
- On navigation, suppress old-document execution and callbacks, finish request
  bookkeeping, release load guards and collect retired elements/ClassicScripts/
  realms. Test synchronous load/error handlers which insert scripts or navigate.
- Retain the existing inline-parser baseline. Full parser-blocking external
  scripts and expansion of inline-script behavior are outside this milestone.

## Native boundaries and implementation direction

Pin Ladybird at 162412c81a44f37b9aa5686a431c1c5b0f9dd31c. Create a separate
experiments/ladybird-native-scripts directory and owned ignored build stage;
never rewrite the verified stylesheet stage.

The current Rust HTML parser bridge creates DOM nodes manually. It cannot pass
an HTMLParser Badge to upstream parser-only setters. Use an explicit, documented
native parser entry point in the source profile to mark parser-created deferred
scripts and coordinate end-of-parse draining. Keep genuine class fields, visitors
and execution records; do not fabricate an HTMLParser instance or a vtable.
Header/API adaptations and rebuilt consumers must be recorded honestly.

Reuse upstream preparation/readiness and execution algorithms where available.
Replace only unavailable transport/platform dependencies with explicit native
adapters or denials. Fetch packaged JavaScript asynchronously through the existing
ResourceLoader; keep DOM insertion, script queues, current-script identity and
execution associated with the correct document and realm. Add the native task/
exception reporting support needed by these actual algorithms. Do not keep the
old NativeResources external-script executor as a second execution path. Its PNG
consumer remains until the image-element milestone.

Implementation details left to the builder include the exact adapter signatures,
minimal WebIDL surface and source-profile extraction boundaries. Unsupported
services must be described and fail explicitly, without fabricated success.

## Lifecycle decisions proposed after the builder check

These are my proposed defaults, rather than additional user requirements:

- A fixture-only JavaScript hook may call the existing allowlisted native page
  replacement on the same stack as a load/error listener. Retire the old document
  before the hook returns; an already-running handler may finish, but subsequent
  old-document script completions, tasks and Promise jobs must not run. Its cleanup
  must not change the new document's guards. Do not add a production Location API.
- Implement observable loading -> interactive -> complete readiness for the native
  packaged-page host. Defer scripts run after parsing at interactive readiness;
  dispatch DOMContentLoaded after deferred work drains, then complete/Window load
  after the native host's admitted script, stylesheet and image work and guards
  have settled. Async scripts may postpone load but do not postpone DOMContentLoaded.
  Dispatch these using actual DOM/Window events. This is bounded native parser-host
  coordination, not a claim to implement the full upstream HTMLParserEndState.
- Deliver syntax/runtime exceptions through genuine cancelable Window ErrorEvent
  reporting and retain native diagnostics. Preserve the pinned engine's distinction
  between resource failure and script execution error, including element load after
  a successfully fetched classic script with an execution/parse error. Test throwing
  error listeners without unbounded recursive reporting or a guest abort.
- Admit parser-created external classic async scripts, including async+defer with
  async precedence, alongside parser-created defer scripts. External parser-blocking
  scripts remain explicitly unavailable; unsupported module/import-map behavior
  is reported rather than executed. Non-JavaScript data blocks remain inert.

## Bounds and exclusions

Proposed builder defaults: at most eight admitted external classic scripts per
document, sixteen outstanding script loads across current/retired documents, and
16 KiB per script response. Respect the existing aggregate ResourceLoader limit
of 32 requests shared with styles and images. Exhaustion must produce a bounded
failure without corrupting a queue, leaking a document or crashing the fixture.
Use the existing package MIME surface (text/javascript) and UTF-8 assets.

Only trusted, synthetic, allowlisted packaged pages are admitted. No modules,
import maps, worker scripts, arbitrary host files, HTTP(S), CSP/Trusted Types
policy claims or production-untrusted-code guarantees are added. Existing flat
CSS, limited media, fixed 2x CPU painting, software ticker, entropy and driver-trust
limitations remain. GC collection proves lifetime ended, not byte erasure.

## Verification and preservation

Use tests which fail for missing element identity, wrong execution order,
duplicate execution, lost replacement load guards and stale-document callbacks
before implementing their fixes. Include empty/missing src, a src edit while
loading, removal/reinsertion, reentrant handlers, quota edges, wrong MIME, syntax
and runtime errors, and navigation with work pending. The builder must specify
which upstream result each event test expects before changing a fixture.

Run the entire inherited stylesheet/forms/Window/navigation fixture alongside the
new script checks in two cold boots of a new disposable 4-vCPU accelerated UTM
VM. Verify real VirtIO input, visible DOM updates and scanout, queue/guard cleanup,
and retired-realm GC. Include readiness/event ordering, async+defer precedence,
currentScript identity and cancelable Window error reporting in the acceptance tests. Require strict links without unresolved strong imports,
fingerprinted source/generated inputs and artifacts, host contract checks and
UTM lifecycle-harness regression tests. Record expected source-profile exclusions
and test evidence in docs/ladybird-native-scripts-verification.json.

The disposable VM must have no data drives, network, shared directory, clipboard
or host USB sharing. Preserve the user's saved wallet, chats and regular VM.
Leave the Pixel Wi-Fi code, main checkout, hardware sessions and backup branches
alone. All work stays in this chat's existing worktree; integration to main uses
an isolated temporary checkout after verification and authorization.
