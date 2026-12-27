# Mobile browser and unified phone profile (accelerated UTM)

The unified mobile UTM baseline (`platforms/utm-mobile.json`, `./dev mobile`)
builds and boots the 1080×2340 (3×) four-core CNode-18 phone profile with
SimpleX, NexaWal, the experimental bounded native Ladybird browser (with
vault-backed encrypted `localStorage` and persistent cookies), bounded offline
Maps, the trusted `Files` selected-file picker, and the passphrase-wrapped OS
session lock:

```sh
./dev mobile build --observe --resume --output build/mobile-browser/unified-mobile
./dev mobile install --guest build/mobile-browser/unified-mobile --background
./dev mobile check --guest build/mobile-browser/unified-mobile --background
```

Keep the existing `unified-mobile` UTM instance. `install` updates that
disposable instance in place; `run` creates another VM and is not part of the
current two-instance workflow.

Pass `--netsurf` to select the legacy NetSurf fallback instead of Ladybird.
Ladybird remains an experimental bounded native profile (not a general web
compatibility claim), Maps is a bounded offline viewer/router, and the UTM
software-wrapped lock is not Titan M / hardware security and not a personal-data
migration path.

## Legacy opt-in NetSurf integration

This opt-in UTM profile adds NetSurf to the existing phone launcher alongside
SimpleX and NexaWal. It uses the same native NetSurf engine and isolated HTTPS
worker as the desktop experiment, with a phone toolbar, touch scrolling and the
shell's on-screen keyboard. The page is rendered at 360 CSS pixels and 3× scale
inside the 1080×2340 phone display. Normal phone and desktop builds are unchanged.

## Native Ladybird phone candidate

The same phone shell can be built with the native Ladybird renderer. Ladybird
needs a four-core CNode-18 SDK, while the ordinary public phone input bundle
still has CNode-17. A CNode-17 composition probe succeeded, but the resulting
guest aborted during CapDL initialization with `OutOfSlots`; its report counted
75,561 root objects. The CNode-18 disposable phone image boots and passes the
focused browser runs. This is a boot-time capability-slot limit in the complete
phone image, rather than a Ladybird compile failure. The builder can assemble
and record the isolated CNode-18 overlay in the same command; it links to
public SDK, driver and network inputs and does not inspect a VM disk or
installed-data manifest.

The slot budget explains the failure: the current mobile CapDL report contains
72,246 `frame_elf_*` 4 KiB pages. Those are user-image frame caps already
resident in the initializer's root CNode, and the initializer copies each page
cap when it maps the image into its protection domain. Even one mapping per
page therefore needs at least 144,492 root-CNode slots before the other caps;
a 17-bit root CNode has 131,072 slots total. The extra mappings and regular
memory-region caps increase that requirement. This is a full-image CSpace
capacity issue; CNode-18 is needed for the current all-apps phone composition.

```sh
python3 experiments/mobile-browser/build.py \
  --ladybird-base-inputs /path/to/public/utm-accelerated \
  --ladybird-sdk-build build/mobile-browser/ladybird-sdk-cnode18-4 \
  --ladybird-sdk-overlay build/mobile-browser/ladybird-cnode18-env \
  --storage build/utm-vault-key-storage \
  --composer build/desktop-graphical/composer/target/release/microkit \
  --output build/mobile-browser/ladybird-phone --ladybird --observe
```

If the pinned CNode-18 SDK build is not present yet, add `--build-ladybird-sdk`.
Alternatively, pass an already prepared overlay with `--inputs` and omit
`--ladybird-base-inputs`. Both paths record the SDK configuration and composer
hash in `build.json`; the mobile UTM runner rejects missing or mismatched
provenance before it creates a blank-data fixture:

```sh
python3 tests/mobile_browser_utm.py \
  --guest build/mobile-browser/ladybird-phone \
  --template /path/to/public/utm-accelerated/template.plist --leave-running
```

This is a reproducible desktop-host UTM build path, not the public Pixel
profile. It has not been shown to boot on Pixel hardware or to run under the
ordinary CNode-17 SDK.

## Build and run with disposable data

Prerequisites are the prepared public accelerated-UTM SDK/code inputs, block
driver configuration, pinned `build/netsurf-native` dependencies and the ordinary
Microkit composer. Use the non-managed composer below, rather than the desktop
lock/lifecycle composer. The builder compiles a new development-key vault; it
does not read an installed vault ELF, installation manifest or personal disk.

```sh
python3 experiments/mobile-browser/build.py \
  --inputs /path/to/public/utm-accelerated \
  --storage build/utm-vault-key-storage \
  --composer build/desktop-graphical/composer/target/release/microkit \
  --output build/mobile-browser/phone-ready --observe
python3 tests/mobile_browser_utm.py \
  --guest build/mobile-browser/phone-ready \
  --template /path/to/public/template.plist --leave-running
```

Use `--resume` to rebuild a marked staging directory and `--reuse` on the test
runner to update only its recorded disposable VM. The runner verifies source
and loader hashes, VM identity and the blank development disk before replacing
the loader. It refuses personal-data sessions and linked disk images. Building
alone changes no VM. `--observe` enables test-only UI observation and must only
be used with disposable data; it does not enable native browser fault hooks.

The NetSurf Home tile opens the browser; its trusted HOME button returns to the
launcher. Tap the URL field or a page text field to show the keyboard. HIDE
restores the full page height; GO submits the address or form. Drag the page to
scroll. Contacts remains available from Tools in this opt-in profile.

## Verified November 26, 2026

The canonical disposable UTM run passed all nine scenario groups:

- Home launch, phone-sized toolbar and native page viewport.
- Local HTML/CSS and visible JavaScript DOM changes.
- URL entry, on-screen keys, deletion and touch GO with a resized viewport.
- Separate PNG and JPEG images with rendered colour landmarks.
- Touch-focused text input, checkbox and an exact native GET form submission.
- Drag scrolling to the document footer and returning to the top.
- The shared image decoder page at phone width.
- Real HTTPS fetching and rejection of a wrong-host TLS certificate, without
  delivering an HTTP response body from that host.
- Home/SimpleX/NexaWal navigation, browser reopening and no browser input while
  it is hidden.

The tested loader SHA-256 is
`51c8c32e0e79fbb899ce2035ee3efd7b4b924fc6598a80bfbf02124f853d9815`.
Generated `build.json`, `session.json`, serial trace and
`interaction/validation.json` record provenance and results. Screenshots and
OCR evidence are in the same `interaction` directory. These are QMP-driven
functional checks, not physical touch-to-display latency measurements. They do
not test live SimpleX messaging or wallet syncing in this phone assembly.

Six host contract tests reject unintended vault mappings, writable browser
surfaces/results, writable RTC access and overlapping UI mappings. The shared
desktop frontend also rebuilt byte-for-byte identically to its previously
tested ELF. These checks are regression coverage, not a security proof.

## Boundaries

The browser and HTTPS worker receive no wallet, chat or vault memory mappings.
The worker has its own TCP wire page and slot 4; wallet and agent wire pages are
separate. Backgrounding cancels browser activity and releases the shell's page
image, while retaining the native browser process and heap.

This is a development-key assembly, not the shared wrapped-key desktop lock
profile. The existing phone lock gates shell input and hides the browser, but
this experiment does not establish browser heap erasure or full-session key
eviction. It must not be used to claim encrypted browser storage or to migrate
personal data.

Page rendering remains on the CPU. NetSurf's web compatibility limits remain;
this does not add a modern Chromium-class engine. Text entry is ASCII, browser
history/settings are not persisted, and uploads/downloads are not integrated.
Pixel hardware, its Wi-Fi integration and saved-data VMs are outside this test.

## Ladybird timer service

The native Ladybird frontend drives upstream `Window` timers from software
ticks. Desktop uses its browser ticker; mobile has a dedicated, bounded ticker
protection domain (100 μs budget every 10 ms) so browser timers and worker
cancellation do not depend on the shared sDDF timer poller's schedule. The
mobile ticker has no memory mappings and only a notification capability to
Ladybird. The HTTPS client still requests bounded 16 ms wakeups while active
and stops rearming when the browser is backgrounded. A disposable mobile UTM
Fetch-candidate run verified that `setTimeout` aborts a slow HTTPS worker
request, returns `AbortError`, cancels worker ticket 4 before any completion
record for that ticket, and permits a follow-up same-origin request. The run
also completed requestAnimationFrame cancellation and MutationObserver checks
without invalid ticker-channel notifications. This is timer/event-loop
integration for the current experiment, not a general browser or scheduling
guarantee.

## Experimental Ladybird origin storage

The default Ladybird phone profile remains volatile. An explicit
`--browser-storage` profile is available for disposable UTM only. It links the
upstream `localStorage` and persistent-cookie hooks to a separate encrypted
browser vault transfer service; session storage and session cookies stay in
memory. The browser receives one 4 KiB transfer page and a protected call to
the vault. It receives no vault, wallet, chat, or Maps data mapping. Mobile uses
browser channel 6 to vault endpoint 16 because channels 4 and 5 are paired with
the HTTPS worker and vault channel 15 serves `files_picker`.

Build the candidate in its own generated directory so it does not replace a
different Ladybird candidate:

```sh
python3 experiments/ladybird-native-sites/storage_profile.py \
  --output build/ladybird-mobile-storage-candidate
python3 experiments/mobile-browser/build.py \
  --inputs /path/to/public/utm-accelerated \
  --storage build/utm-vault-key-storage \
  --composer build/desktop-graphical/composer/target/release/microkit \
  --output build/mobile-browser/ladybird-storage --ladybird --browser-storage \
  --browser-storage-stage build/ladybird-mobile-storage-candidate --observe
```

Run `tests/mobile_browser_utm.py` once against a new disposable disk. To verify
restart recovery, run it again with `--reuse` against the same marked test
stage. The runner requires stored/isolated/quota-safe markers on the first
boot and a recovered snapshot marker on the second. No existing VM or personal
disk is eligible. This standalone profile is a test-key build and does not
claim physical-device power-loss or lock-memory guarantees.

For the combined disposable phone profile, browser storage can share the
wrapped OS vault lifecycle already used by the Maps fixture. Build with
`--maps --map-storage --map-private --maps-os-unlock --gated-agent <public-test-agent.elf>`
in addition to `--ladybird --browser-storage --browser-storage-stage <stage>`.
The OS-lock manager suspends and scrubs the Ladybird process, HTTPS worker, and
their writable pages, stacks, queues, and browser-vault transfer page before
the vault root is evicted. After passphrase unlock the manager reconstructs the
processes; the browser profile must recover its stored origin value from the
wrapped vault. Maps remains part of this combined UTM fixture because the
current phone lock supervisor is wired through the Maps session assembly. This
does not mean browser storage uses the Maps key page or Maps file authority.

The same process eviction now applies to volatile browser sessions when
`--maps-os-unlock` is enabled, even if `--browser-storage` is off. That clears
in-memory page state and session cookies on OS lock. A normal mobile browser
image without the wrapped OS-lock profile does not claim this lifecycle.
`tests/mobile_maps_session_utm.py` checks physical-page erasure and browser
profile recovery on the generated disposable disk. The shell/UI and shared
network-service state are outside this process-erasure scope; this is still a
software-wrapped UTM exercise, not Titan M or a production phone guarantee.

## Optional offline Maps

Add `--maps --observe` when building a new disposable stage such as
`build/mobile-browser/phone-maps`. Use the existing large-page composer
`build/desktop-simplex/composer-large/target/release/microkit`; the expanded
phone assembly exceeds the smaller packager's object budget. The same runner
recognizes the Maps profile and uses `tests/mobile_maps_input.py`. Rebuild with
`--resume` and run with `--reuse` to update only that stage's recorded disposable
VM rather than create additional fixtures.

Home has SimpleX, NetSurf, NexaWal and Maps tiles, plus smaller Tools and Settings
cards. Maps uses the same bounded native Gibraltar reader and renderer as the
desktop. The private native surface is 1080 pixels wide at 3× scale; its height
matches the phone viewport. Drag to pan, tap +/− to zoom and Fit to restore the
overview. HOME belongs to the trusted shell. The on-screen keyboard is not
needed for these map controls; hardware arrows and zoom keys also work.

Labels use real glyph bounds, shadow/padding reservations and duplicate-name
suppression, with places preceding roads and at most 24 labels. The font-bounds
test covers both 2× and 3× rasterization. The disposable observation page exports
only public map camera/timing and bounded label rectangles; tests independently
check that the rectangles fit the viewport and do not intersect.

Maps receives only its private frame, heap, input queue and observation page.
It cannot read the vault, chat/wallet data, raw global input, the browser's
network slot or any other app heap. The shell maps the map pixels read-only,
forwards input only while Maps is active/unlocked and releases its image when
backgrounded. Queue backpressure reserves space for focus/reset controls.
This does not add full-session heap erasure or wrapped-key lock integration.
The normal phone profile is unchanged; this is an opt-in UTM assembly with a
fresh development-key disk. There is no GPS, offline place search, routing or
region downloading yet. Pixel hardware and Wi-Fi remain separate work.

For two regions loaded from a separate disposable disk, add `--map-storage` to
the above `--maps --observe` build and use a fresh stage such as
`build/mobile-browser/maps-storage`. Tap the region name to choose Gibraltar or
San Marino. The same runner adds only that fixture's public `maps.img` drive;
`--reuse` preserves its last successful selection. Use `--boot-only
--leave-running`, then run `tests/map_storage_utm.py --guest
build/mobile-browser/maps-storage --mobile --regression` for the guarded
switch/restart/corruption checks. See the [shared storage experiment](../comaps-native/README.md#two-storage-backed-regions-disposable-utm-only)
for the bounded map-pack format, recovery policy and authority limits.

### Maps verification — November 27, 2026

The disposable four-app phone passed real scanout colour landmarks, touch
pan/zoom/Fit, HOME navigation, hidden-map input/frame suppression, returning to
the same camera and access to SimpleX, NexaWal, NetSurf, Tools and Settings.
Five captured map states exported 10–24 label rectangles each; independent
checks found no intersections or viewport clipping. The same VM then passed
all nine existing mobile browser groups, including JavaScript, PNG/JPEG, forms,
keyboard/scrolling, HTTPS and wrong-host certificate rejection.

Twelve acknowledged map pans with four bounded host CPU workers measured
8.958 ms median / 14.179 ms maximum from guest map handler to frame publication.
This excludes shell image copy, host presentation and physical touch latency.
The tested phone loader is
`f58570eecbc29916713361ad02f9c4c84da7cb578640206c80211b007e7d65cd`.
Evidence, source/loader hashes and the browser regression result are under
`build/mobile-browser/phone-maps/interaction/`. An initial missing HOME position
was fixed; a subsequent full-page OCR miss was resolved with an independent
focused header check. Failed observations remain separately recorded.
Native mouse verification subsequently passed with the user's physical mouse
in the disposable UTM window. Mouse-only QEMU tracing recorded the + clicks,
a held diagonal drag and Fit; guest frame logs confirmed zoom levels 1 and 2,
camera movement in both axes, and exact recovery of the original camera and
zoom. The final real scanout showed the overview and cyan cursor over Fit.
No QMP input was injected during this native phase, and no fatal guest faults
were recorded. The separate report is
`interaction/native-input-observation.json`; temporary tracing was disabled
afterward. Native automation remained unavailable because the computer-use tool
reported a locked Mac despite macOS reporting it unlocked. This manual test
verifies UTM mouse input, not physical Pixel touch, wheel or pinch gestures.

### Keyboard unlocking in the wrapped-key Maps profile

On the lock-screen welcome page, press Enter to reveal the passphrase prompt;
type the passphrase and press Enter again to submit. Swiping up and using the
on-screen keyboard remains available. Holding Enter does not repeatedly submit
the passphrase or consume retries. The input service retains Enter releases so
the next deliberate press works even after a successful unlock.

The mobile builder now compiles the public VirtIO input driver from source in
its own staging directory. The driver uses 64 descriptors, with compile-time
checks that queue metadata and event buffers fit in each existing 4 KiB page.
The previous 32-descriptor queue could lose an entire QMP input report: revealing
the prompt, typing a 21-character dummy passphrase and submitting in one report
needs 47 descriptors including SYN. This is separate from credential verification;
the KDF, wrapped-key format and retry backoff are unchanged. Reports exceeding
64 events still need splitting; this does not limit passphrase length or claim
unbounded input buffering.

`tests/mobile_lock_keyboard_utm.py` targets only the guarded disposable
`build/mobile-browser/keyboard-unlock` fixture. It checks keyboard-only entry,
held Enter, wrong-passphrase rejection, encrypted Maps recovery and three cold
restarts with a single ordered keyboard burst each. It uses QMP keyboard events,
not physical host keyboard automation. The retained verification summary is
[keyboard unlock verification](../../docs/mobile-keyboard-unlock-verification.json).
These results do not cover Pixel input or change the desktop assembly's cached
input-driver selection.

## Opt-in native Ladybird phone profile

The same disposable phone builder accepts `--ladybird` to select the upstream
Ladybird renderer instead of NetSurf. For example:

```sh
python3 experiments/mobile-browser/build.py \
  --inputs /path/to/public/utm-accelerated \
  --storage build/utm-vault-key-storage \
  --composer build/desktop-graphical/composer/target/release/microkit \
  --output build/mobile-browser/ladybird-phone --ladybird --observe
python3 tests/mobile_browser_utm.py \
  --guest build/mobile-browser/ladybird-phone \
  --template /path/to/public/template.plist
```

This profile uses Ladybird's own mobile paint/input adapter, a 360 CSS-pixel
viewport at 3× scale, a separate internal paint frame and the existing isolated
HTTPS worker. It adds no access to wallet, chat or vault memory. Its first-page
fixture exercises upstream DOM forms and packaged styles; the runner's focused
Ladybird path checks launcher integration, local navigation, soft-keyboard form
editing/submission, Back, an allowlisted `example.com` HTTPS request, and
switching between Ladybird, SimpleX and NexaWal. The ordinary phone profile
still selects NetSurf.

The phone image needs a public SDK built with root CNode size bits of at least
18 and four CPU cores. The stock 17-bit table panics with `OutOfSlots` when the
Ladybird image and its frame-cap mappings are installed. Prepare the larger SDK
and a provenance-checked overlay from the public UTM inputs before building:

```sh
python3 experiments/mobile-browser/prepare_ladybird_sdk.py \
  --inputs /path/to/public/utm-accelerated --build-sdk
```

Then pass `build/mobile-browser/ladybird-cnode18-env/inputs` to the phone
builder. The helper reuses public PDS, `sel4-install`, and template inputs by
symlink, builds the pinned four-core CNode-18 SDK under this worktree's ignored
`build/` directory, and writes a hash-checked SDK provenance record. It never
reads an installation manifest, VM disk, wallet, or chat data. The phone image
copies that record and the UTM runner checks its hash and CPU/CNode settings
before booting.

The focused interaction path passed in a disposable accelerated UTM VM:
boot and scanout, launcher entry, form keyboard/edit/submit, local second-page
navigation and Back, allowlisted `example.com` HTTPS (DNS and TLS returned
HTTP 200), then switching through SimpleX and
NexaWal and reopening Ladybird. The dedicated mobile HTTPS worker is compiled
for channel 8 / slot 4 / page 0; using the NetSurf-style slot-2 worker caused
DNS requests to fail. The disposable run used a blank 64 MiB disk and no saved
wallet or chat data. The result does not claim general website compatibility,
full touch accessibility, GPU page rendering, persistent browser data,
lock-time heap erasure, Pixel hardware support or Wi-Fi integration.

### Mobile encrypted-storage and OS-lock candidate — disposable UTM verified

The opt-in `--browser-storage` profile can be composed together with
`--maps-os-unlock`. It uses the phone's existing wrapped-vault lifecycle to
start and stop the browser renderer and HTTPS worker, including when browser
storage is disabled. The supervisor includes their writable ELF pages, stacks,
shared queues and (when enabled) the browser-to-vault transfer page in the
private-memory wipe set. Browser storage remains a separate vault authority;
the browser does not gain Maps, wallet or chat file access. The dedicated
disposable UTM harness is
`tests/mobile_maps_session_utm.py`; after OS unlock it checks browser profile
recovery and independently reads the mapped writable pages for zeroing.

The combined profile passed `tests/mobile_maps_session_utm.py` in a fresh,
disposable UTM VM. The run covered locked cold boot, first enrollment,
wrong/correct passphrase handling, Maps saved-place save/rename, manual and
idle lock, zeroing of 2,620 mapped writable pages (about 196 MiB) per lock,
Ladybird origin-storage creation and recovery after unlock, map pan/zoom, and
recovery after a cold restart. The test confirmed the saved place and browser
origin value were absent from raw disk as plaintext. Browser-origin storage
uses its dedicated vault channel; this run also caught and fixed a mobile/desktop
endpoint mismatch that had denied the initial browser storage read.

This is a software wrapped-key test in QEMU/UTM. It is not Titan M integration,
a guarantee about registers, GPU buffers, caches, physical power loss, or a
Pixel hardware result.

### Current Ladybird phone verification

The current native-sites mobile binary passed a fresh disposable UTM run at
1080×2340 (360 CSS pixels, 3×): shell launch, upstream form editing/submission
with keyboard viewport resize/restore, local navigation and Back, allowlisted
HTTPS with a verified 200 response, and switching to SimpleX/NexaWal and back.
The run also confirmed that top-level document replacement reused the same
upstream tab context four times. It used a blank disposable disk and did not
touch Pixel Wi-Fi; the stopped disposable VM was deleted after the run. Exact
checks, run ID and artifact hashes are recorded in
`docs/ladybird-native-mobile-verification.json`. Back still uses the bounded
host history loader, and this is not Pixel hardware verification or a general
browser compatibility/security claim.
