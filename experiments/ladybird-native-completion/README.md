# Native Ladybird document completion

This successor to `ladybird-native-blocking-scripts` uses the pinned upstream
`HTMLParser::the_end` and `HTMLParserEndState` for the supported top-level HTML
profile. Native transport and script admission retain their existing bounds;
they no longer implement a second readiness/event scheduler.

The upstream state machine owns deferred and ASAP script waits, load-event
delayers, readiness, queued DOMContentLoaded and load, real PageTransitionEvent
pageshow, timing and completely-loaded state. The parser stays attached until
completion. Headless parsing keeps its separate EOF lifetime.

Callbacks can synchronously Stop or navigate. The native boundary retains a
cancellation handle through the final queued task, checks for replacement after
callbacks, cancels timers/parser work and removes discarded-document tasks.
Queued load completion rechecks work created by DOMContentLoaded and its jobs.
Stop advances an existing completion instead of starting it again. No BFCache
is claimed: discarded settings are permanent in the current history model.

The existing PL031 RTC has one additional **read-only** mapping to the browser
domain. The C adapter provides genuine Unix seconds for complete-loading time
and Date.now; high-resolution timers remain monotonic. It grants no clock-write
or storage authority. This is disposable VM clock support, not authenticated time
or a claim about physical-phone security.

## Building and verifying

Run from the repository root:

```sh
python3 experiments/ladybird-native-completion/prepare.py
python3 experiments/ladybird-native-completion/build.py
python3 experiments/ladybird-native-completion/compose.py
python3 experiments/ladybird-native-completion/verify.py
python3 experiments/ladybird-native-completion/runtime_utm.py
python3 experiments/ladybird-native-completion/record.py
```

The build compiles fourteen owned units and links without unresolved strong
imports. Verification retains all inherited host checks and adds fail-closed
completion evidence and exact RTC-authority checks. Normal runtime verification
retains every ancestor native case and adds actual TLS barriers, responsive
input and forced GC while waiting, completion timing/identity, installed-page history through Stop, ordered-classic queue recovery, Stop and
navigation from each phase, held history restoration, repeated Reload and real
retired-realm collection. The recorder requires two complete normal cold boots,
exact source/artifact identities, raw scanout hashes/dimensions and cleanup.
Focused/development runs cannot publish canonical milestone evidence.

For a development-only run, set `LADYBIRD_COMPLETION_FOCUSED` to `core`, `waits`,
`stop`, `navigation`, `review` or `reentrant-stop`, with `--boots 1`. Native synchronous
fixture actions and state snapshots exist only on the exact controlled TLS
origin under `/completion-`; an ordinary-page case verifies their absence.

The runtime launches UTM's installed QEMU/HVF engine with four vCPUs, 2 GiB and
1600×1000 output at 2× scale. Each UUID is fresh and unregistered. There is no
disk, share, clipboard, audio or USB. The controller terminates its own guest,
preserves logs/scanouts and removes only its exact disposable runtime bundle.
Saved wallet/chats, regular VMs, shared main and Pixel/Wi-Fi work are not inputs.

Canonical evidence is written to
`docs/ladybird-native-completion-verification.json` only after the full gates.
Native RED observations and focused GREEN evidence remain separately archived
under `build/ladybird-native-completion`.

## Limits

The existing HTML/DOM/script/resource/origin/layout bounds remain in force.
Nested browsing contexts, document.write, fragment navigation, modules, complete
Fetch/CORS/CSP, arbitrary Internet compatibility, a full display-list painter
and production security are future work. Real GC collection does not prove
secure byte erasure. Controlled input timings do not establish general latency.
This is a native engine port experiment, without a Linux guest or general
POSIX runtime.
