# Unified desktop and mobile baseline (accelerated UTM)

Use `./dev desktop` (`platforms/utm-desktop.json`) and `./dev mobile`
(`platforms/utm-mobile.json`) for the unified ARM64 accelerated-UTM profiles.
Both default to the four-app + `Files` + passphrase-wrapped OS session lock
profile running the experimental bounded native Ladybird browser (with
vault-backed encrypted `localStorage` and persistent cookies), SimpleX, NexaWal,
bounded offline Maps, and the trusted `Files` selected-file picker on a 4-core
CNode-18 Microkit configuration. Pass `--netsurf` on either tool to select the
legacy NetSurf fallback so older regression tests continue to work.

Scope and non-claims:
- Ladybird is an experimental bounded native profile, not a general Chromium- or
  Safari-class web compatibility claim.
- The engine is built from a pinned upstream Ladybird snapshot; upstream changes
  enter NexatrodeOS only through a deliberate pin update, rebuild, platform
  adaptation, and desktop/mobile verification. The port reuses upstream engine
  code and implements NexatrodeOS service adapters; it does not automatically
  track upstream or provide a general POSIX compatibility layer.
- The opt-in Ladybird worker profile runs two isolated dedicated workers on
  both UTM guests. See [worker support and recovery checks](ladybird-native-worker-agent.md)
  for setup and current limits.
- Ladybird uses upstream ownership and invalidation for shadow-root
  stylesheets. Full shadow-tree styling and imports inside shadow roots
  still need coverage. Both disposable profiles recover from an oversized
  HTML tree and scroll a controlled 1,351-paragraph page with 25 controls.
  Geometry reads reuse the clean layout and reflect subsequent CSS changes.
- Embedded HTML stylesheets have a 64 KiB aggregate parser budget. The HTML
  node budget is 4,096, and each browser renderer uses its mapped 64 MiB
  garbage-collection pool. Both reusable UTM VMs passed inline and linked
  table geometry and upstream :is() and :where() selector checks. Both
  rendered the MDN Worker article and then navigated to Example.com in the
  same session.
- The page HTTPS broker admits 64 resource requests across its active
  transfer and queue, with a reserved slot for the next document request.
  Stop and replacement navigation cancel active and waiting page transfers.
  Linked stylesheets use the shared 64 KiB per-resource limit and allow up
  to 32 sheets per document or shadow root. The upstream selector engine
  handles pseudo-element transitions, including generated `::before`
  content. The controlled queue test mixes 18 stylesheets, four JavaScript
  modules and 40 Fetch requests. Both reusable UTM VMs canceled the held
  response and all 63 queued requests on Stop and on replacement, then
  opened the next page. In those runs, the next request reached the server
  0.2–4.5 seconds after submission on desktop and 26.6–27.8 seconds on
  mobile. Those measurements include guest scheduling and HTTPS setup.
  The page HTTPS lane still transfers requests serially.
- External scripts and module dependencies can each use up to 256 KiB of
  source, with 4 MiB of external source admitted per document. The browser
  charges the budget before decoding and parsing source, including failed
  parses. Both reusable UTM VMs executed a 96 KiB classic script, a 128 KiB
  module and a 256 KiB dependency, rejected a dependency one byte over the
  limit, and imported another module afterward. The native browser admits
  up to 32 executable script elements per document and counts each eligible
  element once. Imported module dependencies still count toward the external
  source byte budget. Some SVGs still fail to decode.
- Both reusable UTM VMs passed upstream `Document.createTreeWalker` and
  `Document.createNodeIterator` checks in the encrypted-storage browser
  profile. The fixture covers node-type masks, callback functions and
  objects, filtering and pruning, and traversal in both directions.
- Windowed LibJS reads UTC from the browser's protected clock channel and
  uses the guest image's configured IANA timezone for local dates. The
  image embeds the configured zone and UTC, with offset transitions for
  the range of the UTM real-time clock (1970–2106). Local dates outside
  this range use the nearest endpoint offset. `Date` uses the IANA name
  in its display string. Full `Intl` locale and timezone formatting is
  still pending. Both reusable UTM guests passed winter and summer
  offsets, local `Date` construction and parsing, and `Date.now()`.
- Both reusable UTM guests passed the upstream Window `Navigator` checks
  for object identity, the `clientInformation` alias, browser identity,
  and preferred languages. HTTPS requests send the same User-Agent as
  `navigator.userAgent`. `navigator.onLine` uses Ladybird's current default
  and does not monitor reachability. Beacon, geolocation, and other
  platform APIs need separate native support.
- The browser exposes upstream `HTMLDialogElement` with modal placement,
  cancelable `requestClose()`, and focus restoration. Its user-agent styles
  are installed before page scripts run. Both disposable UTM guests
  verified that Tab skips controls outside the modal. Escape closed it on
  desktop, and Enter activated the focused Close button on mobile.
  Mobile reserves Escape for system Back. The desktop MDN Worker article
  ran past the previously missing dialog binding, reached idle, and
  navigated to Example.com afterward.
  These checks reused the existing VMs through UTM's headless QEMU runtime.
- The browser exposes upstream `Element` and `Window` scrolling, scroll
  dimensions and offsets, and `Document.scrollingElement`. Programmatic
  scrolling dispatches upstream scroll events and refreshes the displayed
  page using the committed layout. Both reusable UTM guests passed nested
  element scrolling, viewport scrolling, and frame presentation checks.
  The MDN Worker article ran past the previously missing `scrollTo()`
  method.
- The native browser exposes upstream `CSSStyleSheet`, `CSSRuleList` and
  `adoptedStyleSheets` for the document and declarative shadow roots.
  JavaScript can replace and edit rules, and the native style refresh keeps
  ordinary shadow roots separate from document author styles. Cross-origin
  linked CSS can apply while CSSOM rule reads and writes raise `SecurityError`.
  Constructed CSS mutation uses the native 64 KiB text limit. Each adoption
  list holds at most 32 entries.
  Both reusable UTM guests passed creation, adoption, replacement, rule
  edits, removal, and cross-origin CSSOM checks.
- Both reusable guests passed upstream anchor URL reflection, open and closed
  `attachShadow()` roots, declarative-root reuse, and `matchMedia()`. On mobile,
  opening the keyboard also delivered a media query change event. The native
  input host uses upstream type and value handling. Its HTTPS regression
  checks search editing, hidden form fields, type changes, form reset and
  submission. File and date pickers still need platform integration.
- The MDN Worker article has two inline classic scripts and five external
  module elements. The old shared admission check charged each inline
  classic twice, so seven elements could exceed the eight-element budget.
  Both reusable UTM guests accepted 32 inline scripts, rejected the 33rd,
  and ran classic scripts and ordered modules on a fresh page. Both guests
  then admitted all seven MDN scripts and navigated successfully to Example.com.
- HTTPS link clicks use Ladybird's committed paint tree. Both disposable UTM
  profiles opened the last link on a controlled page with 162 links after
  scrolling and honored a canceled click without sending a request. The GNU
  homepage reached browser idle on desktop after the link limit was removed.
- Maps is a bounded offline viewer/router over curated/selected map packs.
- The UTM passphrase-wrapped session lock is software key wrapping and managed
  PD/page scrubbing inside QEMU/HVF — it is **not** Titan M / hardware security
  and **not** a personal-data migration path.

### MDN load profile

The worker-enabled builds were tested in the existing disposable desktop and
mobile UTM VMs. Wall time starts at address submission. Commit means the guest
accepted and installed the document. Idle means the browser reported that its
initial resource queues were clear.

| MDN Worker article | Desktop | Mobile |
| --- | ---: | ---: |
| Document commit | 2.8 s | 3.0 s |
| Browser idle | 32.4 s | 50.2 s |
| Browser HTTPS lane occupied, 47 jobs | 19.3 s | 26.4 s |
| HTTPS worker time, paired successful records | 12.5 s (43) | 11.7 s (44) |
| Longest wait before dispatch | 16.6 s | 24.2 s |
| Style, layout, capture and paint-tree commit | 9.0 s | 18.2 s |
| Frame rendering and publication | 5.1 s | 11.0 s |
| Synchronous script execution | 5.2 s | 5.0 s |

These guest measurements overlap. On mobile, the 44 HTTPS records that could
be matched by request ID account for 24.3 seconds of lane occupancy, including
11.7 seconds in the HTTPS worker. Some results waited while the browser rebuilt
layout or ran a script. The page queues requests through one HTTPS lane, and
its responses repeatedly trigger full passes through the document and viewport.
One module accounts for nearly all measured synchronous script time on both
profiles. Style timing covers rebuilds, and frame timing ends at guest
publication. The probes exclude independent Promise callbacks and host screen
presentation. Totals use intact serial records because guest writers can
interleave their output.

An earlier run reached idle in 60.8 seconds on desktop and 99.7 seconds on
mobile. CDN response times and Mac load varied across runs, so those wall times
do not establish a speedup from the script fix. In the instrumented run, mobile
spent about twice as long on layout and painting despite comparable HTTPS
worker time.

### Input and rendering during a load

The browser now drains input before the frame tick. Normal form edits, scroll
events, address changes, and resource completions share a pending redraw. During
loading, the frame scheduler waits briefly to combine layout invalidations and
gives recent input priority. The first document layout and explicit geometry
queries still run synchronously. The scheduler allows layout again after at
most 850 ms of pending dirty frames, subject to an available frame tick. It
settles pending layout as soon as the resource queues empty.

Both reusable UTM VMs exercised a controlled page while an HTTPS response was
held for 12 seconds. The fixture verified three typed characters, followed by
a Page Down, and checked that each reached a published guest frame before
the response completed. The times include QEMU input injection and host
observation of the guest frame, with background work running on the Mac.

| Input during held HTTPS response | Desktop | Mobile |
| --- | ---: | ---: |
| Type three characters and publish a frame | 0.75 s | 0.93 s |
| Page Down and publish a scrolled frame | 0.46 s | 0.86 s |

MDN and Example.com completed in both VMs. Between the MDN loading and idle
markers, the trace showed 25 desktop layout passes and 19 frames, down from 27
passes and 28 frames. Mobile showed 23 captures and 19 frames, down from 24
captures and 27 frames. Both runs issued 47 HTTPS requests per page. MDN reached
idle in 66.7 seconds on desktop and 80.7 seconds on mobile in the later run.
The Mac was under heavier load, so the wall-clock comparison does not establish
an end-to-end speedup.

```sh
# Unified desktop (2x VirGL + dynamic resize, 17-domain CNode-18 composer)
./dev desktop build \
  --inputs build/mobile-browser/ladybird-cnode18-env-e/inputs \
  --storage build/utm-vault-key-storage \
  --shell-base build/desktop-shell/retina-ready-2x \
  --composer build/desktop-apps/composer-unified/target/release/microkit \
  --ladybird-storage-stage build/ladybird-native-storage-profile \
  --diagnostic --resume --output build/desktop-apps/unified-desktop
./dev desktop inspect --guest build/desktop-apps/unified-desktop
./dev desktop install --guest build/desktop-apps/unified-desktop --background
./dev desktop check --guest build/desktop-apps/unified-desktop \
  --label unified --live --lock-cycle --background

# Unified mobile (1080x2340 at 3x, 10-domain lock group on 4-core CNode-18 SDK overlay)
./dev mobile build --observe --resume --output build/mobile-browser/unified-mobile
./dev mobile inspect --guest build/mobile-browser/unified-mobile
./dev mobile install --guest build/mobile-browser/unified-mobile --background
./dev mobile check --guest build/mobile-browser/unified-mobile --background
```

Keep only these canonical unified desktop and mobile UTM instances for current
work. Use `install` to update an existing disposable instance in place; do not
use `run` or standalone experiment runners, which create fresh VM UUIDs.

Rebuild cached mobile composers that lack `arm64_initialiser_copy_slot` in
`provenance.json`. At certain image sizes the boot-info mapping crosses a
2 MiB boundary and occupies the temporary slot CapDL needs to initialize large
frames. The rebuilt composer places the program-header table so the slot stays
free. Rebuild with `--pool-bits 26 --mobile-maps-session --mobile-browser-storage
--files-picker` and, for the worker profile, `--mobile-ladybird-workers`. Use a
fresh output directory and pass the printed binary to `./dev mobile build
--composer`.

## Legacy three-app desktop notes

Earlier three-app notes are retained below for historical context.

`run` creates a new blank test disk and VM, and refuses to overwrite tracking
for an existing session. `install` updates only an existing
verified disposable session in that build directory, preserving its disposable
disk. It checks the VM UUID, drive name, bundle boundary, image/source digests
and development-key provenance before stopping that UUID. It rejects saved-data
sessions and linked disk images. It does not discover a regular VM by name or
offer a saved-data migration option. Use `--resume` on `build` only to rebuild
an existing marked staging directory. No VM is changed by building.

`check` runs twelve app-focus switches, held moves, minimize/restore, cursor
damage checks and six bounded host CPU workers. Normal builds additionally
measure 15 seconds of held dragging and three seconds idle. For independent
rendered-pixel and live application checks, build with `--diagnostic`, then:

```sh
./dev desktop install --guest build/desktop-apps/your-build
./dev desktop check --guest build/desktop-apps/your-build \
  --label live --live
```

The live check creates a fresh upstream SimpleX peer and an unfunded disposable
wallet. It checks relay messages/photos, wallet scanning and browser HTTPS
together. It needs a sufficiently large 2× viewport with 520-logical-pixel app
height, an unlocked Mac and Internet access. Diagnostic GPU readback is much
slower; its timings must not be compared with normal dragging measurements.
Peer identities, test recovery words, trace data and disks remain ignored build
artifacts. Personal wallets, chats and Pixel bring-up work are not inputs.

## Runtime inventory and baseline profile

Each three-app build now generates `runtime.json` from its actual system
description. It lists frontends, backend workers, private shared regions and
trusted peers that also map those regions. It rejects missing/unclassified
domains and cross-app private memory. The public clock/display-mode pages may
be shared read-only. The read-only PL031 RTC register mapping is also recorded
as a public readout, outside private memory ownership or future erasure ranges.
The inventory and system description are hashed alongside
the source and loader. This is a build consistency check, not a security proof.

That check exposed a legacy shared TCP page between the agent and wallet.
The three-app network profile now gives the agent, wallet/scan worker and
browser separate physical wire pages. Wallet page offsets and wider receive
buffer semantics stay the same. Endpoint identity fixes wallet/worker/browser
slots; the agent may select only its own slots 0/1. These changes are confined
to the desktop feature flags; the phone/Wi-Fi build and existing SimpleX lock
fixture retain their current network layouts.

The default development-key profile is a **static, unlocked service assembly**. Closing
windows retains services and memory. The generated inventory explicitly reports
that wrapped-key locking, private-memory cleanup on close and dynamic package
installation are absent. The stronger passphrase/lifecycle/Notes/SimpleX fixtures
remain regression tests and do not confer their guarantees on this image.

The wrapped-session profile below adds the integrated lock boundary, covering all three frontends, all eleven
listed backend workers, private shared pages and writable process state. It
also handles network cancellation, trusted-provider caches, retained display
textures, scheduling-context donation and interrupted work. The live checks below
exercise enrollment, wrong-password denial, manual/idle lock, locked reboot and
durable recovery in the combined image. A retained-byte failure control separately
tests the lifecycle engine on the host; no guest fault-injection result is claimed.
General dynamic installation remains a subsequent integration, outside the
fixed service restart group.

An opt-in [phone NetSurf profile](../experiments/mobile-browser/README.md) now
shares the native engine and HTTPS worker with the desktop and has passed
disposable UTM checks for touch, forms, images, JavaScript, HTTPS and app routing.
It remains a development-key assembly, outside the shared wrapped-session lock
profile; Pixel hardware integration is still pending. x86 virtual-machine
support and Mac mini hardware drivers remain later work. The common app/service
code remains shared; layouts, hardware transports and platform build descriptions
are adapters.

The [CoMaps-data experiment](../experiments/comaps-native/README.md) reads a pinned
Gibraltar `.mwm` in a native ARM64 protection domain and renders roads, areas and
labels with pan/zoom at 2×. In addition to its diskless standalone fixture,
`./dev desktop build --maps` now adds an optional fourth dock/window to the GPU
desktop. Maps receives a private input queue through the trusted manager; it has
no network endpoint, vault access, other app's memory, or raw global input.
The renderer remains a bounded CPU viewer, not the full CoMaps/Drape application.
The four-app profile deliberately rejects the three-app wrapped-session option:
Maps has not been added to that lock/cleanup group. The regular three-app profile
and saved-data VMs are unchanged. Storage-backed map management, search, routing
and GPS remain later milestones.

The same map reader, rasterizer and glyph-bounds label placement now have an
opt-in [phone adapter](../experiments/mobile-browser/README.md#optional-offline-maps).
The disposable phone builder's `--maps` flag adds a Home tile beside the browser,
wallet and chat apps, with a 3× surface, touch pan/zoom and a trusted HOME row.
Its private input queue and read-only shell surface follow the desktop boundary;
it has no vault or network endpoint. This remains outside the wrapped-session
group and does not change the Pixel hardware image or the normal phone profile.

## November 25–26, 2026 verification

The diagnostic image passed all nine live three-app checks at 2624×1644, 2×.
SimpleX sent and received through a fresh upstream relay peer; two inline photos
completed the real receive/transcript/reader/decoder path and appeared in GPU
readback pixels. NexaWal restored an unfunded test identity at height 3,809,410
and fully synced against `rpc.nexawal.com` (tip at test start: 3,814,633).
NetSurf's packaged JavaScript and real HTTPS About page rendered, including
HTTPS while the wallet scanned. Minimize/restore, focus ownership and sending
after restoring the window passed. The diagnostic loader hash is
`54d8bdf19444ad9e14230de679770f2d8786a409f2a86e50a57fe9956b6af1d6`.

The normal build passed the shared loaded-interaction command: twelve focus
switches, six held moves, minimize/restore, cursor damage, then 15 seconds of
120 Hz input with six bounded CPU workers. At 2624×1644 it completed 50.62 guest
frames/sec; interval median/p95/max were 17.52/36.09/165.24 ms. Damage covered
29.82% of a full-frame equivalent during dragging. There were zero blocking GPU
waits and zero watchdog recoveries, followed by zero frames, IRQs or timer wakes
over three idle seconds. These are guest completion timings, not physical
display FPS, and host-load differences preclude a controlled speedup comparison.
Native UTM inspection showed the normal desktop with all three dock items and
the disposable wallet synced.

The canonical fresh-launch path also booted a separate blank-disk fixture,
verified both frontends and completed GPU frames, and unregistered that VM.
Its temporary directory was removed. The existing disposable 13014BA0 fixture
remains on the normal image, with only generated test data. Saved-data VMs and
the Pixel worktree were not installed, stopped, migrated or edited.

Fourteen Python checks cover the command's disposable-data/provenance guards
and the runtime inventory, including deliberately wrong VM IDs, saved-data
flags, linked disks, stale loaders/sources, missing workers, cross-app private
pages and writable public clock/RTC views. Actual TCP receive tests pass under
ASan/UBSan for legacy, wide and receive-ahead paths, the existing SimpleX lock
epoch logic and the new private-page routing/wide-buffer control. Rust wallet
wire compatibility checks pass too. Those baseline results do not test a combined desktop lock.

Local evidence is under ignored `build/desktop-apps/resize-verify/`: generated
`runtime.json`, the preserved `unified-diagnostic-*` artifacts,
`live-unified-live/validation.json`, `motion-unified-normal.json`,
`damage-unified-normal.json`, `damage-load-unified-normal.json` and
`unified-fresh-launch.json`. Build/install/test logs are `build/desktop-unified-*`.

## Wrapped three-app session experiment

The opt-in `--locked` profile connects the existing passphrase-wrapped vault to
all three frontends and eleven backend workers. It requires a fresh disposable
VM/disk, the managed 14-service composer, VirGL and desktop resizing. It cannot
be installed over the development-key profile's disk. Enrollment creates a
random vault key; no installation key or saved user data is imported.

```sh
python3 experiments/desktop-integrated/build_composer.py \
  --source /path/to/prepared/microkit-source \
  --output build/desktop-lock-trio/composer \
  --pool-bits 26 --desktop-session
# Use that command's printed composer path with the build command above, plus:
#   --locked --diagnostic --idle-ms 30000
./dev desktop check --guest build/desktop-apps/your-locked-build \
  --label lock-cycle --lock-cycle
```

The manager starts the curated app group suspended. Only the authenticator has
the enrollment/key-transfer endpoint; a separate unprivileged test process checks
that foreign unlock and prepare calls are denied. Authentication arms a bounded
current-epoch lease, prepares the wrapped key, then commits through the manager
before reconstructing the services. F9 and the trusted idle deadline trigger the
same lock boundary. Closing/minimizing a window still retains the live service.

A full lock stops all group threads, closes all five private TCP slots, evicts
the provider key and plaintext staging buffers, detaches donated scheduling
contexts, and erases/verifies writable ELF, stacks, IPC buffers, heaps, queues,
frontend observations and surfaces. Only initial image/stack/IPC boot pages are
snapshotted; shared queues and heaps are never restored from a boot snapshot.
The compositor independently covers both scanout targets and overwrites retained
app/decor textures before acknowledging the current lock epoch and display mode.
The manager reports completed lock only after those acknowledgements. Unlock
restarts processes with original entrypoints/stacks, empty input and notifications,
and original curated capabilities; committed data is reopened from the vault.

This remains a fixed-role software lifecycle experiment. It does not revoke a
general installed application's capability graph, guarantee delivery of an
in-flight save, erase every copy in kernel/network/authenticator stacks or SIMD
registers, wipe physical host GPU memory, resist disk rollback, or provide
hardware-backed retry enforcement. The debug kernel and host QMP interface are
trusted test tools, not production physical-access protections. GPU overwrite
acknowledgement describes logical resources, not forensic hardware erasure.

The November 26 wrapped image composes successfully. Host checks pass: 26 Python
readiness/provenance/inventory checks; ASan/UBSan restart tests for the existing
six-service and new fourteen-service groups, including a retained-byte negative
control; and the actual five-slot network-gate test. Assembled-system validation
checks every owned shared region is included once, the boot snapshot excludes
those regions, all child scheduling capabilities are present, and lifecycle PPC
priorities are valid. Private process/shared erasure ranges total 904,052,736
bytes. Three focused Rust tests cover RPC polling-alarm coalescing, preservation
of bulk/backoff timer ownership and elapsed-time connection deadlines.

The combined disposable UTM run passed on November 26. The diagnostic image
`e701e7267f33d7710d8c9e553ac1629d3e5169046b6ae69c83705055662cc903`
ran at 2624×1564, 2× scale, with four accelerated vCPUs. The checked workflow:

- Enrolled a fresh generated passphrase and random wrapped vault key. All
  fourteen services remained suspended until authenticated key commit;
  unprivileged unlock/prepare attempts were denied.
- Sent and received through a real SMP relay with a fresh upstream peer and
  displayed two incoming photos through the receive/transcript/thumbnail workers.
- Locked during an advancing scan, verified private-memory clearing and both
  GPU-cover acknowledgements, and rejected an incorrect passphrase. Unlock
  discarded an unsaved draft, restored committed chat/photo data, delivered a
  message queued during lock and resumed the saved scan checkpoint.
- Loaded browser HTML/JavaScript and HTTPS during scanning. NetSurf restarted
  at Home after lock; ordinary window close/minimize retained its loaded page.
- Fully synced the unfunded generated wallet from height 3,809,410 against
  `rpc.nexawal.com` (tip at test start: 3,815,324), crossing the legacy-output
  regression range. Trusted idle auto-lock and locked reboot then recovered
  chat, photos, live delivery and a fully synced wallet again.
- Finished locked with the vault key evicted, both frontend observations zero,
  private-service erasure verified and current-mode GPU cover acknowledged.
  The test passphrase and selected plaintext canaries were absent from the disk
  image; passphrase/draft canaries were also absent from serial output. This
  canary check is additional evidence, not a proof that every plaintext copy is
  erased.

The observed manual lock was 647 ms from host QMP input to completed cleanup and
GPU acknowledgements. Diagnostic wallet-tab checks measured 167 ms median and
320 ms p95; these include readback/reference verification and sampled polling,
and exclude physical host display latency. They are not normal-image frame-rate
or touch-latency measurements.

Two delays found during recovery were fixed in this opt-in profile. Cold
AgentStore initialization now runs below frontend priority. The wallet RPC state
machine uses an outstanding 2 ms polling alarm instead of thousands of CPU
yields that consumed its managed scheduling budget. Bulk 74-block batching,
M1 tuning, 100 ms healthy bulk pacing and rate-limit backoff are retained. A
focused checkpoint retest validated its anchor in about 111 ms after connection
and advanced in 23.6 seconds overall; approximately 21 seconds remained in the
older DNS path. The normal phone and Pixel build flags are unchanged.

Evidence is under `build/desktop-apps/trio-lock-final/live-full-lock/`:
`validation.json`, `lock-validation.json`, browser OCR/pixel captures and lock
screenshots. `build/desktop-trio-final-live.log` records the completed run. The
normal image `eaffedd03de68405e3e5e6ef7f66a51a749b9150c73f8103b111d9e6f2cc56ba`
also passed a QMP smoke test using only the earlier disposable test disk:
wrapped-key recovery, both frontend surfaces after unlock, manual cleanup,
incorrect-password rejection, correct unlock after the retry delay, idle
auto-lock and locked reboot/unlock. This checks the GPU path without diagnostic
readback; it is not an additional visible-drag or physical-input measurement.
The result is `build/desktop-apps/trio-lock/normal-lock-smoke.json` and the log is
`build/desktop-trio-normal-smoke.log`. The extra normal-image VM is stopped; the
final diagnostic fixture remains locked. No saved-data VM or Pixel checkout was
changed. Source, tests and this verification record are versioned; per-run VM
disks, credentials and build evidence remain ignored local artifacts.
