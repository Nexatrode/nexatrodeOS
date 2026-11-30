# Native upstream document completion

Continue Ladybird by replacing the NativeScripts readiness coordinator with the
real pinned HTMLParserEndState. Preserve actual parser pause/resume, DOM, script
records, resource loading, bounded layout and UI. No POSIX/Linux runtime or
compatibility guest; no successful substitute events or parallel scheduler.

## Behavior

After actual EOF and frontend stylesheet/setup work, upstream `the_end` and
HTMLParserEndState own interactive readiness, deferred/ASAP script phases,
load-event delayers, queued DOMContentLoaded/load, real PageTransitionEvent
pageshow and complete-loading/timing state. Preserve the parser until successful
completion detaches it. Headless parsing remains supported without Window events.

Installed HTTPS documents commit their final URL/history identity before parser
or readiness JavaScript can run. Stop cancels subsequent work on the displayed
document without discarding its history entry; Reload replaces it, and Back/
Forward traverse from the correct entry. Ordered dynamic classics retain the
executing element and preparation document, and validate queue identity after
body/load/error callbacks before removing any entry.

The interface remains usable while resource and completion tasks wait. Loading
and restored scrolling settle only after native completion and admitted work
quiesce. Stop cancels pending resource/parser work while retaining a usable
partial page; if EOF completion has already begun, advance its existing phases
without repeating readiness, DCL or load. Navigation, Reload and Back/Forward
retire old end states, timers and queued events, including navigation inside
readiness/deferred-script/DCL/load/pageshow callbacks. No stale setup/status,
duplicate events, old script execution or retained old document authority.

GC ownership must cover paused parser/end-state tasks. Native settings discard
is permanent for the current no-BFCache history model; queued tasks for discarded
documents must be removed rather than retained forever as non-runnable roots.
Retain the 32-active-document loop bound and all existing admission limits.

## Architecture and decisions

Use actual upstream EndState, PageTransitionEvent and bindings. Keep native
transport/admission accounting in NativeScripts; remove its manual event/phase
driver. A small completion boundary exposes start/cancel/pending backed by real
Document/EndState state, not a second completion state machine. Retain the
Document's end-state cancellation handle through the queued final task. Stop
continues an existing completion when possible; retirement explicitly aborts it.

Native adaptation guards are required after JavaScript/event callbacks because
they can synchronously replace the page or clear script queues. Native settings
discard, task retirement and timer cancellation are explicit OS boundaries.
The real complete-loading timestamp requires Unix time. The disposable profile
adds only a read-only mapping of its existing PL031 RTC to the browser domain;
monotonic high-resolution timing stays separate. Test Date.now against host UTC
and reject mapping/permission drift. This is VM clock support, not authenticated
time or a physical-phone security guarantee.

Nested browsing contexts, document.write, fragments, modules, full Fetch/CORS/CSP,
arbitrary sites, performance/production-security guarantees remain later work.

## Evidence

Observe the immutable blocking-scripts loader missing pageshow using a genuine
HTML/JS fixture. Test actual readiness and queued DCL/load/pageshow order and
event identity, delays from styles/deferred/async/images, Promise scheduling,
Stop, held Back/Forward/Reload, event-triggered navigation, forced GC and timing.
All123 inherited host checks and every inherited native case remain required.
Two complete normal diskless4vCPU/HVF/2GiB cold boots with genuine VirtIO input
and1600x1000/2x scanouts, exact source/artifact/runtime hashes and cleanup.
One fresh final whole-change review, one verified RED/GREEN fix pass.

Keep the existing separate worktree and all predecessor source/build/evidence
immutable. No staging/commit/push, saved wallet/chat data, regular VMs, shared
main or Pixel/Wi-Fi writes. Continue inline under standing delegation without
manual-test/unlock/design questions. Preserve the uncommitted ledger/workspace.
