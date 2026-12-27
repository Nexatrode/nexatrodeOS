# Offline CoMaps-data experiment

This is a native ARM64/seL4 viewer for pinned CoMaps map data. The embedded
profile uses Gibraltar (1,272,536 bytes); storage profiles add two more regions. It reads the pinned `.mwm` directly in the guest,
including points, inner/outer polylines and triangle geometry. Geometry is decoded
once at startup, then retained for viewport culling and CPU rendering at
2560×1600, 2×. It is **not the full CoMaps app or its Drape renderer**.

Drag to pan; use + / − or the mouse wheel to zoom. Arrow keys pan, H/Home
restores the initial peninsula view, and Fit does the same. Zoom has six bounded
steps and panning is constrained to the region bounds. The simple style shows
coastline water, green areas, buildings, roads, railways and selected labels.
It does not reproduce CoMaps' full cartographic rules or label placement.

## Reproduce

Prepared public UTM SDK/driver inputs, the existing 2× display assembly and the
ordinary Microkit composer are prerequisites. No installed vault ELF, VM disk,
installation manifest, wallet or chat files are inputs. The pinned CoMaps source
and downloaded map stay in ignored `build/comaps/`; nothing is installed into a
saved-data VM or the Pixel checkout.

```sh
python3 experiments/comaps-native/prepare.py
python3 tests/comaps_native_host.py
python3 -m unittest discover -s tests -p 'comaps_native_*test.py'
python3 experiments/comaps-native/build.py \
  --inputs /path/to/public/utm-accelerated \
  --display build/desktop-shell/retina-ready-2x \
  --composer build/desktop-graphical/composer/target/release/microkit \
  --output build/comaps/guest
caffeinate -di python3 tests/comaps_native_utm.py \
  --guest build/comaps/guest \
  --template /path/to/public/template.plist --leave-running
```

The builder reuses the existing public display/input drivers and standalone
picolibc/stb dependencies prepared by the NetSurf experiment; no browser engine
or browser renderer is linked. Use `--resume` to rebuild a marked output, then
stop **only this experiment's disposable UUID** and use `--reuse` on the runner.
The runner checks source/system/loader hashes and its recorded diskless VM
identity before replacing the loader. It creates no disk and configures no
network adapter, shared folder or clipboard. Building alone changes no VM.

The map reader runs in its own protection domain with only its frame, heap,
input ring, pointer and focus pages. Raw input access is confined to this single-app test
VM; the desktop adapter below instead uses the trusted shell's private
input routing. This standalone image has no wallet, SimpleX, vault, GPS or network services.
It is not a lock-screen or private-storage test.

## Verification

On November 26, 2026 the native reader decoded 8,957 records and 140,685 points.
The host reference test compared 6,674 geometry blocks point for point with the
pinned, unmodified CoMaps C++ decoder. It compiles upstream geometry/point coding
and exception support solely as an independent host oracle; the guest is the
bounded C adapter. Address/undefined-behavior sanitizers cover both, including
truncations, invalid table/version/record/varint/geometry input and 300 deterministic
mutations. Capacity or unsupported-format failures reject the whole region;
partial map loads are not reported as success.

The disposable UTM test verifies actual scanout colours for water, greenery,
buildings and streets; visible zoom changes; held pointer dragging on both axes;
keyboard and wheel controls; zoom limits; identical map pixels after Fit; and no
map frame publication during two idle seconds. Timing results in
`build/comaps/guest/interaction/validation.json` measure guest drawing, including
scheduling delays, rather than physical display FPS or touch latency. The current proof path reuses
the earlier CPU display assembly; some loaded-host runs included multi-second
drawing/publication intervals. A functional pass does not establish smooth
60 Hz panning, and integration with the current shell/display path still needs
performance work.
Screenshots/OCR and the serial trace remain alongside that result. `build.json`
records source, map, dependency, system and loader hashes; `host-validation.json`
records the sanitizer/reference checks. These tests do not establish a complete
untrusted-map security audit.

## Scope and next steps

The reader deliberately supports a bounded subset of MWM DAT versions 0/1,
choosing the best available geometry. Metadata, search/routing indices, live
positioning, bookmarks, downloading/updating regions, multiple maps and general
filesystem access are not implemented. The initial camera is a fixed public
Gibraltar view, not an inferred user location. The prototype is tested against
one pinned map; other region/version combinations remain unverified.

The opt-in storage-backed experiment below adds two pinned regions. A full CoMaps port
would additionally need its C++ runtime/platform services, Drape graphics backend,
task/thread lifecycle, map management, search and routing. Existing VirGL blit
composition does not supply the full graphics API that Drape expects.

## Two storage-backed regions (disposable UTM only)

The magnifying-glass button opens offline **name search in the selected region**.
Desktop also accepts S, / or Ctrl+F. Type a place/road name, use arrows and Enter
or tap a result to center it and open its details. Matching folds ASCII case and
repeated spaces; exact and prefix matches precede other substrings. Repeated
named road segments share a result. The first eight matches are shown in a
scrollable list; dragging that list does not pan the map. Escape or × cancels.
On mobile, the existing on-screen keyboard edits the query; SHOW RESULTS hides
it, and OPEN FIRST opens the first result. Tap the query field to show it again.

Search uses a fixed-capacity list of eligible names and anchors, with a
48-byte UTF-8 query and eight result slots. It adds no network or vault access.
Only two read-only keyboard/search visibility flags are shared with the phone
shell. Hidden Maps receives no typing; its keyboard is dismissed on focus loss.
Changing regions rebuilds the index and clears query/results. Queries are not
written to disk. This is not CoMaps' full search engine: address/POI metadata,
search across unloaded regions and Unicode case/diacritic folding are absent.
Non-ASCII name bytes remain visible and match literally when entered.

### Whole-region names with bounded geometry

For chunked Liechtenstein, the build exports every supported named place and
road segment from the complete pinned MWM, independently of the rendering LOD.
The 3,275 records occupy 353,716 bytes at the fixed public-pack offset 48 MiB.
Each record contains a name, kind and original geometry midpoint. The catalogue
is hash-pinned in the guest, read asynchronously by `map_store`, structurally
validated, then retained in a fixed 8,192-record array (884,736 bytes). Oversize
builds fail explicitly. Gibraltar and San Marino continue using their fully
decoded region indexes. Queries, selection and private saved places do not enter
the public catalogue.

Selecting a catalogue result centers its anchor and asynchronously loads only
the required detail pages; the resulting original feature supplies the details
card. The catalogue survives pan/zoom without rebuilding or re-reading it.
Switching regions clears the query/results and selects the appropriate index.
A damaged catalogue fails the region load while retaining the prior map; it
never silently substitutes incomplete viewport-only results. Existing selection
journals, private ciphertext banks and map geometry offsets are unchanged.
Existing disposable packs need their new public catalogue extent installed
while stopped; this experiment is not a production disk-format migration.

`tests/comaps_region_search_host.py` checks full-source coverage and exact
anchors, SHA-256 pins, absence of a minor-road result from the overview LOD,
and sanitized malformed/truncated index rejection. The shared UTM search test
also selects Altneugut from overview, then Ruggell outside the loaded southern view,
with the fixture network disconnected. It checks camera/detail recovery on both
layouts. Address parsing, fuzzy/Unicode folding, routing and cross-region search
remain separate work.

`tests/comaps_search_test.c` checks the bounded engine under sanitizers.
`tests/comaps_search_utm.py --guest <stage> [--mobile]` disconnects only that
disposable VM's `net0` link, exercises place/road search, the real on-screen or
hardware keyboard, clear/backspace, list scrolling, result selection, capacity,
focus isolation and both region indexes, and restores the link afterward.
Results and composed screenshots are stored under `search-verification/`.

Named place labels and visible road labels can be tapped to open a details card.
The card shows the offline name, feature kind and the map geometry's anchor
coordinates (not a GPS fix or a guaranteed entrance/address). A cyan marker
identifies the selected map point. Use × to close, tap empty map space to clear,
or drag to pan. Movement of up to six logical pixels is treated as tap jitter;
crossing that threshold starts a pan with the full initial displacement. Card
touches do not pan the map underneath. Changing regions or using Fit clears the
selection, and stale label hit rectangles are invalidated after camera/viewport
changes. Details survive ordinary app switching but are not saved on disk.

`tests/comaps_interaction_test.c` checks the gesture threshold and cancellation
under sanitizers. `tests/comaps_details_utm.py --guest <stage> [--mobile]` checks
real place/road cards, jitter versus dragging, card input consumption, private
focus, both regions and stale-selection cleanup in a disposable fixture. The
second page of the public observation region exposes bounded selection/hit
metadata for those checks; no other app gets that mapping.

Add `--map-storage` to either the desktop or mobile `--maps` builder. This keeps
the existing embedded-region mode available, and creates a new 32 MiB public-map
pack with Gibraltar (1,272,536 bytes) and San Marino (1,980,495 bytes), pinned in
[regions.json](regions.json). Region bytes are absent from the storage-profile
app ELF. The runner copies the pack into a separate `maps.img` disk in its own
generated disposable VM; the fresh app-service `blank.img` remains separate.
No regular VM disk, wallet, chats, installation key or Pixel checkout is read.

Tap the region name at the upper left, then choose either region. Both layouts
share the loader and decoder. The current map remains usable while an isolated
`map_store` protection domain reads bounded 64 KiB chunks through an
interrupt-driven VirtIO block queue. The public file buffer is read-only in the
renderer; the shell, wallet, chat and browser receive no mappings or channels to
the storage service. Map parsing and checksum work run below the interactive
frontends' priorities. A candidate decoded map replaces the current one only
after the whole pinned SHA-256 and bounded decoder checks pass.

This is a small map-pack format with two fixed public-file extents, **not a
general filesystem**. Each file is limited to 8 MiB; the existing 32,768-feature,
524,288-point and 32,768-per-geometry limits remain. San Marino decodes 32,619
records and 383,542 points. Both regions were compared point for point with the
unmodified pinned CoMaps geometry decoder (6,674 / 18,389 blocks), and tested
under address/undefined-behavior sanitizers. Other regions/formats and larger
files are not automatically supported. There are no runtime map downloads.

After a successful load, the service writes the last selected region to the
older of two checksummed 4 KiB selection records, then requires a VirtIO FLUSH
before acknowledging the save. Cold boot chooses the newest intact record and
revalidates the selected region; it does not rewrite an unchanged selection.
A torn newest record falls back to the older record. A corrupt region displays
an error and never replaces a valid current map. If the selected region is
damaged at boot, another region can be chosen. A truncated pack is rejected by
capacity validation. Restoring valid public payloads allows recovery after a
restart. These checksums protect against damage, not malicious rollback of a
public region preference. There are no private bookmarks or camera-history
records, and this profile is still outside the wrapped-key lock lifecycle.

Run the dedicated checks after creating a boot-only, keep-running fixture:

```sh
python3 -m unittest discover -s tests -p 'map_storage_*test.py'
python3 tests/map_storage_utm.py --guest build/desktop-apps/maps-storage --regression
python3 tests/map_storage_utm.py --guest build/mobile-browser/maps-storage --mobile --regression
```

The guarded test modifies only that fixture's `maps.img` while its recorded UUID
is stopped. It exercises repeated switching, both real scanouts, cold restart,
an artificially torn selection, corrupted selected/unselected files, an
incomplete payload, a physically truncated pack and restoration. Optional
regressions exercise the existing four-app checks, phone browser groups and
loaded-host pan/switch checks. Evidence is under each stage's
`storage-verification/`; screenshots distinguish renderer state from actual
scanout. The first San Marino UTM trial exposed an unaligned libc tail read from
the uncached DMA mapping; explicit volatile byte copies fixed it. This remains
a QEMU experiment: device hot-unplug, missing completion interrupts, arbitrary
filesystem access and physical Pixel storage are outside its verification.

## Optional GPU desktop integration

The existing desktop builder now accepts `--maps` alongside
`--browser --virgl --desktop-resize`; `./dev desktop build --maps` supplies those
base flags. See the [desktop instructions](../desktop-apps/README.md) for the
large-page composer prerequisite and disposable build/run/check commands.
This adds a fourth dock item and retained 1120-pixel-wide RGB8 surface. Its height
tracks the bounded desktop mode at 2×. Map drawing remains CPU based; the trusted
VirGL compositor uploads and positions the retained texture and decorations.
Moving a window does not ask Maps to draw its contents again.

The Maps PD gets only its frame, 16 MiB heap, private input ring, timing page and
read-only display mode. The manager owns global pointer/focus and translates
events to local coordinates. Maps has no vault/network endpoint or other app
memory. Hidden Maps does not process other apps' keys or publish frames. Unlike
the diskless fixture, the four-app desktop has a fresh development-key disk for
the existing app services. It rejects the three-app wrapped-session lock option
until Maps is included in that lifecycle; do not use it with personal data.

`tests/desktop_maps_input.py` checks actual diagnostic GPU pixels, all four dock
actions, focus isolation, pan/zoom, retained minimize/restore and held window
movement. The normal build measures handler-to-publication phases and completed
GPU texture generations without expensive readback. Both use four bounded host
CPU workers. Phase times include preemption; QMP injection-to-observed completion
also includes polling and host scheduling, not physical display latency.

Profiling identified opaque area/triangle fills and reservation replenishment
as useful targets. Solid RGB rectangles now rasterize one clipped row and reuse
it, while text retains alpha blending. `tests/comaps_raster_test.c` compares
10,000 rectangles against the old pixel oracle under sanitizers. Maps keeps a
bounded 8/10 ms CPU reservation below the interactive frontends' priorities,
allowing typical frames to complete without the former 4/10 ms mid-frame wait.
This is a local experiment, not a consistent 60 Hz or full CoMaps performance
claim. Region parsing, attribution and the default three-app profile are shared
with the earlier experiment and unchanged in scope.

In the November 26, 2026 four-vCPU normal-compositor runs, the same 16 alternating
keyboard pans at 2560×1564 (1120×1040 map surface) with four bounded host CPU
workers recorded these handler-to-publication times:

| Configuration | Median | p95 / maximum (16 samples) |
| --- | ---: | ---: |
| Original fills, 4/10 ms reservation | 13.142 ms | 20.368 ms |
| Reusable RGB rows, 8/10 ms reservation | 6.728 ms | 26.344 ms |

The median improved, but the tail did not; host/guest preemption remains visible.
This was not a controlled idle-host experiment. Intervening runs with other
viewport heights are retained as separate observations and excluded from this
comparison. The final diagnostic run also passed map colours, pan/zoom, focus
isolation, minimize/restore, held-window pixels and 12 four-app switches under
load. It is kept separate from normal-compositor timings.

Evidence is in `build/desktop-apps/maps/maps-normal-before/`,
`maps-normal-budget/` and `maps-final-diagnostic/`, including the recorded build
manifests and traces. `resize-observations.json` records independent layout,
four-app dock, held-drag and typing checks after native UTM/SPICE windowed,
2624×1644 full-screen and restored-window changes. Native full-screen dock/zoom
input was also observed separately through UTM; automated measurements use QMP.

Upstream revision and the map's URL, version, size and SHA-256 are pinned in
[sources.json](sources.json). See [NOTICE](NOTICE) and [licenses](licenses) for
CoMaps Apache-2.0 provenance; font and stb notices are also exported with builds.
Map data is © OpenStreetMap contributors under ODbL. Attribution remains visible
in the viewer; source and map distributor links are in the notice.

## Private saved places (opt-in disposable experiment)

Add `--map-private` to a `--maps --map-storage` mobile or desktop build, using a
fresh stage and disposable disks. Search for a place or road, open its details,
and choose **SAVE**. **SAVED** in the footer opens the list. First use enrolls a
**separate Maps passphrase**, with confirmation; it is not the device passphrase.
Save up to 16 named coordinates across the two regions, rename or delete them,
and reopen one to switch regions and center the map. Dragging the list, its
arrows/Enter and the mouse wheel navigate longer lists. **LOCK**, leaving Maps, input overflow and
60 seconds of inactivity close the private vault. Mobile device lock also removes
Maps focus. An unlock never happens merely because an app regains focus.

Maps reuses the existing allocation-free AES-256-GCM-SIV record helpers and
PBKDF2-HMAC-SHA256 (600,000 rounds) wrapped-key prototype. A fresh random 256-bit
key and independent envelope salt/nonce come from the guest's VirtIO RNG. The
passphrase wraps that key; it does not appear on disk. Bookmark counts, names,
regions and coordinates occupy a fixed 2 KiB encrypted payload. AAD covers the
record magic, generation, nonce and key envelope. The entire record must
authenticate before any bookmark is installed. Maps owns the key and plaintext;
its disk service sees only opaque ciphertext in a dedicated shared 8 KiB page.
Neither Maps component receives another app's vault namespace or key.

Two 4 KiB banks at 1 MiB in the otherwise public map pack are reserved for this
namespace. Saves write the other bank and require VirtIO FLUSH before reporting
success. Enrollment persists both banks before acknowledgement. Restart begins
locked, tries newest valid authenticated data first and can recover the older
bank after a torn newer write. Damaged nonempty banks never silently enroll a
new key. This region is separate from both the public selection journal and the
pinned map payload extents. Public map corruption/recovery tests must not reset
these private banks in a personal-data deployment; all current tests are disposable.

Lock zeroizes the live key/envelope, passphrase and confirmation buffers, pending
save, structured bookmarks and shared map surface (including unused rows). The
map returns to its public overview. The mobile shell and desktop compositor can
retain freed pixel copies; this is **not** a whole-RAM, GPU-cache, stack/register
or full-session erasure guarantee. The rest of the four-app profile still uses
its public development storage key. This is an app-scoped prototype, not the
shared three-app wrapped-key restart group, Titan M, secure boot or a production
security boundary. Retry delays are monotonic-session software delays and can
be reset by reboot; disk snapshots can be rolled back and attacked offline.

`tests/comaps_private_utm.py` validates saving, rename/delete, authentication,
focus loss, cold restart and damaged/torn banks with only the recorded disposable
UUID and public-map disk. It checks real composed pixels and verifies that a
private test name/passphrase do not appear in the raw disk. Crypto unit tests
cover envelope and record authentication, fallback and live-key zeroization;
`tests/comaps_private_contract_test.py` rejects cross-app authority additions.

## Optional desktop OS-unlock profile

The disposable desktop can combine `--maps --map-storage --map-private` with
`--wrapped-session` and a composer built with `--desktop-session --desktop-maps`.
Maps and its disk service join the 16-service restart group. The vault releases
only HMAC-SHA256(root key, `NexatrodeOS/app/maps/saved-places/v1`) to Maps' fixed
capability endpoint after authenticated activation. A dedicated transfer page
is cleared after use and on lock; map_store and sibling apps cannot read it.
Opening Saved places requires no second passphrase in this profile.

Full OS lock stops both Maps services, resets the dedicated VirtIO device before
scrubbing its DMA/control pages, evicts the vault root key, and verifies erasure
of the managed writable ELF, stack, IPC, heaps, surfaces and shared pages. MMIO
registers are explicitly excluded from byte scrubbing. Unlock reconstructs both
services and derives the same Maps key; the disk IRQ is re-armed after restart.
The GPU cleanup covers all four app textures and decorations.

Saved places use authenticated `NXMPS002` banks in this profile. The separate
passphrase `NXMPS001` format remains available for existing desktop/mobile
fixtures. The new profile refuses legacy private banks; it does not silently
overwrite or migrate them. Use a fresh disposable stage and disks. Regular
wallet/chat VMs and physical Pixel builds are not inputs to this experiment.
`tests/maps_session_utm.py` exercises enrollment, automatic private-store access,
wrong/correct OS unlock, manual/idle locking, lock during disk I/O and cold boot.
It independently checks physical Maps private frames against the generated ELF
and memory inventory. This is scoped software isolation and cleanup testing,
not a whole-RAM/SIMD, host GPU-memory, hardware retry or rollback guarantee.

## Larger region and bounded spatial loading

The three-region storage profile adds **Liechtenstein**, from the same pinned
CoMaps series/version: 4,511,920 source bytes, 58,130 features and 906,581 points.
The former whole-map reader hits its point capacity at record 19,863. Increasing
all map arrays would scale memory with region size. Instead, a build-time
streaming visitor uses the existing decoder's fixed workspace to export the
supported rendering subset into an overview and 64 spatial detail pages. The
source MWM stays in the public build cache, with its pinned SHA-256. Geometry
retained in detail pages is unchanged; the overview intentionally omits buildings,
minor roads and non-place points. This remains a CoMaps-data experiment, not the
complete CoMaps renderer, search index or an arbitrary-size region importer.

In the guest, the file buffer remains **8 MiB**, each candidate stays capped at
**32,768 features / 524,288 points**, and there are still two reusable decoded
candidates. Only the pages intersecting the viewport plus a 50% margin are read
at detail zoom (level 3 and above). Pages are checked individually against hashes
compiled from the pinned source, structurally validated and filtered into the
candidate. Each disk request remains at most 64 KiB; completions drive the next
request/page. The current map remains visible until the entire candidate is
valid. A failed chunk retains it. Dense views exceeding a fixed cap fail rather
than silently dropping features or allocating more memory. Search on this region
covers the whole selected region through the separate name catalogue described
below; it is not full-region address search.

Tap the current region name to open the shared **region manager**. It lists the
three installed regions, their runtime sizes, current selection and the chunked
format. Choose one, retry a failed region, or cancel an in-progress candidate.
Cancellation waits for the outstanding bounded disk operation, discards the
candidate and leaves the last successful selection journal unchanged. Progress is
reported per page. These are provisioned offline regions: runtime downloads,
remove/install and updates are not implemented by this manager.

The new disposable pack is **64 MiB**. Gibraltar and San Marino retain their
original offsets (8 and 16 MiB), while Liechtenstein's derived pages start at
24 MiB. Selection records remain at 0/4096; private saved-place ciphertext banks
remain at 1 MiB. Region IDs 0=Gibraltar and 1=San Marino are unchanged, and
2=Liechtenstein is appended. Builders require fresh disposable stages/disks for
this layout; they do not expand or migrate an installed personal-data disk.
Saved places use these stable IDs and absolute coordinates, independently of
which detail pages are loaded. A missing/corrupt region never deletes a bookmark.

`tests/comaps_spatial_host.py` profiles the source and checks page parsing under
ASan/UBSan, including truncations, viewport filtering, capacity exhaustion and
mutations. `tests/comaps_regions_utm.py --guest <stage> [--mobile] [--regression]`
checks manager pixels, overview/detail loading, repeated loaded-host panning,
cancel with a throttled disposable map disk, cold restart, corrupted overview
and detail pages, and recovery. Timings separate disk/DMA, hashing, page parsing
and end-to-end selection. They include scheduling/preemption; they do not measure
physical touch-to-display latency. Full private saved-place regressions remain
in `tests/comaps_private_utm.py`.

## I/O latency tracing

`tests/comaps_io_utm.py --guest <desktop stage> --output build/maps-io/run`
repeats the same Liechtenstein overview/detail viewport, samples the guest timing
page and the dedicated map disk's QEMU block statistics, and optionally adds
four bounded host CPU workers with `--load`. It does not edit a disk, reboot,
enroll a passphrase or import personal data. The recorded script and loader
hash distinguish each experiment.

The guest records doorbell-to-completion-handler waits, request setup/doorbell
calls, interrupt MMIO acknowledgements, DMA copying, service dispatch, and the
handoff back to the renderer, with a bounded wait histogram and worst-request
record. These are elapsed times and include preemption. A stalled doorbell call
is counted in both issue and wait time; **do not sum them**. QEMU's block times
cover its backend completion, not delivery of the guest IRQ. This comparison
locates delays around virtual I/O without claiming to distinguish every host
scheduler wait from a seL4 kernel wait.

Public reads now use up to **124 KiB** of the existing 128 KiB DMA allocation
(the first 4 KiB contains descriptors/control). This reduces MMIO round trips
without adding memory, outstanding requests or raw-disk authority. Empty
spatial cells are skipped. The portable SHA-256 rounds are unrolled in groups
of eight, retain the same pinned hashes and require no optional CPU crypto
instructions. The volatile byte-copy path remains for safe uncached DMA tails.

The public-map service runs below Maps rendering (priority 94 versus 95), with
an 8/10 ms reservation. The former 3/10 ms reservation stretched software
hashing across replenishments even when the UI was idle. The larger reservation
uses available CPU while the lower priority lets map drawing and interactive
frontends preempt it. This trades background throughput during active panning
for immediate drawing, rather than raising a hashing service above the UI.

`tests/comaps_loading_input.py --guest <desktop stage> --output
build/maps-io/drag-loading --load` checks twelve held-drag frames while the
fixture's map disk is throttled to 2 MiB/s and four host workers run. It restores
the disk rate and releases the pointer in cleanup. Both guest publication times
and injection-to-observed-frame times are recorded separately, alongside a
composed screenshot; neither is a physical touch-to-display measurement.

## Optional mobile OS-unlock profile

`experiments/mobile-browser/build.py --maps --map-storage --map-private
--maps-os-unlock --gated-agent /path/to/public-gated-agent.elf` selects a fresh
phone fixture with the same `NXMPS002` saved-place format and domain-separated
Maps key as the desktop OS-unlock profile. The default mobile fixture keeps its
existing format. The builder and runner refuse to reuse a stage or disk across
these formats; this does not migrate existing saved places or personal data.

Build its private composer with
`experiments/desktop-integrated/build_composer.py --mobile-maps-session`.
The required public SimpleX test ELF can be produced with
`tests/build_simplex_vault_gate.py`; it waits for the wrapped vault before
starting its database. No installation vault ELF or VM disk is an input.

On a blank disk the phone requires OS passphrase enrollment. The trusted phone
UI activates the wrapped vault, then asks a small guardian to reconstruct Maps
and its disk service. The guardian accepts opening only with a newly activated
vault epoch. Maps can request only its own derived app key over its dedicated
endpoint; the UI and disk service do not map that key-transfer page. Saved places
opens without another passphrase. The page is cleared immediately after use.

Manual and idle OS locking first suspend both Maps processes, reset their
VirtIO disk, erase and verify all writable image, stack, IPC, heap, shared
queue/surface and key-transfer pages, and clear registers/TLS. The UI then evicts
the vault root. Unlock reconstructs boot state and reads the authenticated
saved-place banks. Queue producers reset their counters on lifecycle changes.
The storage driver retains the interrupted-I/O restart acknowledgement fix used
by the desktop profile.

This is a Maps lifecycle boundary, not a whole-phone RAM-erasure guarantee.
Slint releases/hides its copied map image, but freed UI renderer pixel buffers,
other phone app/worker memory, host graphics memory and debug/physical access
are outside this test's erasure claim. Software passphrase wrapping provides no
hardware anti-rollback or Titan M protection.

`tests/mobile_maps_session_utm.py --guest build/mobile-browser/maps-os-lock`
uses only the marked disposable fixture. It exercises enrollment, wrong/correct
OS unlock, encrypted save/rename, manual and idle lock, repeated recovery,
pan/zoom/Fit, region selection and locked cold restart. It independently reads
physical pages from the composer's report while Maps is stopped, checks the
private name on the recovered scanout, and checks that neither the test name nor
passphrase appears in disk plaintext or serial logs.

Verified on 2026-11-27 in the fresh four-vCPU phone fixture
`build/mobile-browser/maps-os-lock` (UUID
`582D3912-D909-421B-810E-0965A150CCB4`). Enrollment, wrong/correct OS unlock,
private save/rename, manual and 60-second idle lock, pan/zoom/Fit, repeated
recovery and locked cold restart passed. All **869 physical frames / 53,792,768
bytes** were zero at each of seven locked checkpoints. The decrypted private
name recovered on the phone scanout after unlocking; neither the test name nor
passphrase appeared in plaintext on the two disks or in serial output. Evidence:
`session-verification/validation.json` and screenshots in that marked stage.
The fixture was left locked. No personal wallet/chat disk or Pixel worktree was
used.

## Local region import and safe updates (disposable profiles)

`--map-import` on the desktop/mobile builders adds a local import inbox and
copy-on-write region catalogue to a **fresh 192 MiB public map disk**. Use the
wrapped OS-unlock profile (`--wrapped-session` on desktop, `--maps-os-unlock`
with a public gated SimpleX test ELF on mobile). The existing 64 MiB fixtures
are a different format and must not be reused. Private saved-place banks remain
at 1 MiB and are never rewritten by an import/update operation.

This first format accepts prepared, bounded raw MWM packs up to **8 MiB**, using
the native reader's existing feature/point limits. Slots 0 and 1 update Gibraltar
and San Marino; slot 2 retains the pinned spatial Liechtenstein data; slot 3
accepts one additional local region. It is an experiment with a supported subset
of MWM, not a general CoMaps importer, arbitrary region downloader, or Files
picker in this legacy inbox profile. The generated test pack installs public Gibraltar geometry under the
separate `Local Gibraltar` identity. The update fixture adds harmless trailing
container padding, giving a different payload hash and length while preserving
coordinates and the region identity.

Create a pack with `experiments/comaps-native/local_pack.py create --source
/path/to/region.mwm --name 'Local region' --region 3 --version 1 --output
/path/to/region.nxregion`. The fixed-size `NXMRPK01` header binds a stable identity,
name, monotonic version, payload length and SHA-256. Header/body checksums detect
damage; they do **not** authenticate a publisher. The preview states this before
installation. Updating an installed slot requires the same identity/name and a
newer version. Unsupported sizes, spatial-slot replacements and duplicate
identities are rejected.

Stop only the marked disposable fixture, then use
`experiments/comaps-native/local_pack.py stage --guest build/.../fixture
--package /path/to/region.nxregion`. This guarded helper checks the fixture UUID,
manifest, drive layout, stopped state and disk size. It writes only the fixed
local inbox. After starting/unlocking the fixture, open Maps → region name →
**Import local pack**, review its name/version/size, then choose **Import region**
or **Install update**. The guest performs installation; the host does not select
an active version or overwrite an installed map. Runtime hot-plug and downloads remain future work. The optional Files-backed
profile below replaces this stopped-VM inbox workflow.

The guest reads and hashes the candidate in bounded chunks, then the renderer
structurally decodes it into its spare map workspace before granting commit.
The storage worker writes an inactive 8 MiB extent, reads it back and checks its
hash, flushes the payload, writes the inactive catalogue sector and flushes that
sector. Only then does the running map switch. Two independently checked
`NXMRCT01` catalogue sectors recover the latest complete generation. Interrupted
payload/metadata writes retain a complete old or new version; malformed content
and stale versions leave the current map intact. Both corrupt catalogue sectors
require recovery rather than silently initializing an empty catalogue.

Saved places retain their encrypted format and stable region/absolute-coordinate
references across map versions. The OS-lock guardian stops the installer with
Maps, resets the disk and scrubs its writable state; unlock reconstructs services
and reads the durable catalogue. This retains the documented Maps-only RAM
boundary rather than claiming whole-phone/UI memory erasure.

`tests/maps_import_format_test.py` runs header/layout checks and the actual guest
transaction state machine under address/undefined-behavior sanitizers. It cuts
new imports and updates at every I/O completion, corrupts every byte position in
the newest catalogue sector, tests destination readback damage, alternating
updates, downgrade/identity rejection and untouched private ciphertext banks.
`tests/maps_import_utm.py --guest ... [--mobile]` adds real QMP input and scanout,
a throttled interrupted payload write, cold restart, torn-catalogue fallback,
invalid geometry/stale-pack rejection and encrypted saved-place recovery. Its
fresh desktop fixture requires `--gpu-verify` for composed image readback.


### Files-backed selection and background import

`--map-files` adds a trusted Files picker to the existing `--map-import` wrapped
OS-unlock profiles on desktop and mobile. The private composer must also include
`--files-picker` in the corresponding managed service group. Use a fresh marked
disposable stage. `--map-files-fixture` additionally seeds two **public** sample
`.nxregion` files into that fixture's encrypted Files library; the seed code and
Vault write API are compiled out without that separate option. No personal
wallet/chat disks or installed vault keys are inputs.

Open Maps → region manager → **Choose from Files**. The picker filters for
`.nxregion`, pages through the encrypted library with a bounded twelve-entry
buffer, and supports touch, mouse and Up/Down/Enter/Escape. The selected pack's
name, version and size are previewed before installation. No publisher signature
is implied by its hash or file extension. The accepted format and geometry
limits remain those documented above.

The trusted `files_picker` domain has a private Vault endpoint and transfer page.
Its directory, original file IDs, input queue, heap and surface are not mapped
by Maps. The OS input adapter copies actual events into a separate trusted queue;
it displays the picker's read-only surface while the chooser is open. Maps can
request a chooser but cannot select a row through its own writable input queue.
The storage worker receives only a randomly generated 128-bit selected-file
grant, bounded file length and a read-only chunk page. Its provider endpoint has
no list, arbitrary-file-open, write or wallet/chat namespace operation. Vault
also checks the selected source's Files-library ownership on every chunk read.
The existing Files library is currently the encrypted attachment-backed store,
not a general POSIX filesystem.

The worker reads at most 3 KiB per source IPC, yielding between chunks. Progress
is drawn at most ten times a second with read, install, readback-check and
finishing phases. The UI accepts cancellation during reads or writes. An
in-flight disk operation completes before cancellation; no catalogue publication
starts after cancellation is observed. Once publication has started, the worker
finishes and reports the committed result rather than a false cancellation.
Grants are revoked on preview dismissal, read completion, cancellation or failure.

The OS-lock supervisors suspend and scrub the picker along with Maps and its
storage worker. This includes grants, directory metadata, queues, chunk buffers,
frame, heap, writable ELF, stack and IPC state. Mobile uses a two-phase close: suspend new work, let the passive Vault finish
its outstanding call and evict the root, then detach donated scheduling contexts
and scrub. The intermediate state gates input but is not reported as a completed
lock. The Vault clears its dedicated transfer page when evicting the wrapped root. Unlock starts without a selection
or grant and recovers the durable catalogue and encrypted saved places. Phone
Slint/UI and other application RAM retain their previously documented limits;
this is not a new whole-phone memory-erasure guarantee.

`python3 tests/maps_files_test.py` exercises the actual selected reader and
transaction code under address/undefined-behavior sanitizers. The desktop/mobile
`tests/maps_files_utm.py --guest ... [--mobile]` fixture checks selection, provider
denials, progress, safe cancellation, lock during the chooser/read/write phases,
installation, updates, cold restart and saved-place recovery. Live provider probes
are enabled only in the explicitly disposable seed profile.

### Larger paged imports through Files

`--map-large-import` extends `--map-files` on a **fresh disposable** desktop or
mobile build. It uses a 384 MiB public map disk with two 32 MiB banks per region;
it must not be installed over the older 192 MiB import layout. The existing
small-pack profile and its disk offsets are unchanged. No regular installation,
saved wallet/chat disk, or Pixel image is migrated by this experiment.

`NXMRPK02` wraps a fixed 8 KiB directory, an overview, 64 detail pages and the
whole-region name index. `paged_pack.py` packages the existing prepared spatial
data; it does not import arbitrary upstream `.mwm` files directly. The directory
binds each page's length, offset, bounds and SHA-256. Header and directory identities
and versions must agree. Extents are contiguous and aligned, and nonfinite bounds,
reserved bytes, oversized pages, invalid geometry and invalid search records are
rejected. These checks detect malformed data; they do not authenticate a publisher.
The present package-body limit is 32 MiB and each page is limited to 8 MiB.

Files represents a larger logical file using authenticated `NXFILE3` metadata and
1 MiB encrypted attachment segments. Only the trusted Vault/picker path sees the
segment IDs. Reserved segment ownership is denied to normal photo-preview reads
and chat purge/commit calls. The trusted fixture writer appends after the durable
allocation high-water mark, avoiding repeated scans of prior attachment slots.
It has no segment reclamation API yet; interrupted fixture provisioning can leave
unreferenced encrypted parts. Provisioning is enabled only by the separate
`--map-files-fixture` test option. A general external-drive/host file-ingress UI
is still future work.

Maps keeps its existing 8 MiB workspace and reuses it for one source page,
structural validation, inactive-bank write and readback. Source IPC remains at
most 3 KiB. Fixed parsed directory metadata, the existing decoded viewport
candidates and the bounded name catalogue do not grow with the container size.
The renderer loads the installed directory and reads only the pages it needs,
while search uses the whole-region index. Cancellation is accepted between source
chunks and disk completions. The region catalogue is published only after every
page and the search index verify and the inactive bank is flushed. OS lock erases
the managed picker/store/viewer state and unlock recovers the durable catalogue.
The broader phone memory-erasure limitations described above still apply.

The test package is 13,816,320 bytes (prepared Liechtenstein), exceeding the former
8 MiB whole-file limit. Its largest segment is 3,065,244 bytes. The disposable
fixture embeds two public source versions as **read-only test assets**; those
27.6 MB of fixture assets are additional guest memory, not part of the mutable
import workspace. Production builds without the seed option omit those blobs.

`tests/maps_large_test.py` runs the actual streaming transaction under ASan/UBSan,
including directory mutations, recomputed-hash structural corruption, cancellation
in read/write/readback phases and interrupted catalogue commits. Run
`rustc --test tests/maps_files_ownership.rs` for reserved photo-owner checks.
`tests/maps_large_utm.py --guest ... [--mobile]` exercises the real encrypted Files
source, UI progress/cancellation, interrupted install restart, OS lock/unlock,
versioned updates, saved places, place/road search and pan/zoom. Verification
records are in `docs/maps-large-files-verification.json` when live tests complete.

### Import I/O profiling and bounded ciphertext read-ahead

The import timing handoff now separates source RPC elapsed time, time between
source chunks, page validation, destination writes, readback, readback hashing
and catalogue commit. Source RPCs also return nested Vault storage-request counts
and elapsed storage/other-handler time. The Vault storage figures are a subset
of source time; do not add them to it. Guest elapsed times include scheduling.
No file data, passphrase, grant token or backing-record ID is logged.

An instrumented 13.8 MB import issued 14,686 single-sector encrypted-storage reads
for 4,555 selected-file reads. Each old attachment read reloaded its authenticated
header and requested record; logical-file segment boundaries can split a request
as well. Storage waits dominated. Geometry validation, hashing and the public-map
destination were comparatively small.

The large-Files Vault now retains two ten-sector **ciphertext** windows (81,960
bytes including bookkeeping). Repeated header accesses keep one window hot while
the other follows sequential data. Misses read at most ten 4 KiB sectors using the
existing fixed block-transfer buffer, clipped to the device and buffer bounds.
Returned chunks still pass the original namespace, generation, owner, total-length
and authenticated-record checks. No decrypted payload or authorization decision
is cached. Every write/flush and wrapped-key eviction invalidates the windows.
The provider still grants only the selected file and returns at most 3 KiB per
IPC; the import workspace remains 8 MiB.

`rustc --edition=2024 --test rust/src/files_read_cache.rs` checks header/sequential
access, bounded fills, tail ranges, replacement, invalidation and zeroing.
`tests/maps_large_utm.py --guest ... [--mobile] --profile-label NAME` records one
same-package import in `import-profile/NAME.json`; it requires a fresh public map
disk with no installed local region. Source provisioning and preview precede the
timed interval. The ordinary harness without `--profile-label` still runs the
complete cancellation, lock, update, restart, saved-place and map-interaction
matrix. `--resume` uses only an already-enrolled disposable fixture.

For comparisons with an intentionally archived older desktop binary,
`tests/desktop_apps_run.py --boot-only --profile-frozen-runtime` accepts only a
marked `maps-import-profile` stage, checks the archived loader and every ELF, and
requires an archived source snapshot. Its normal source checks remain the default.
This diagnostic option does not reuse an installed user's disk. The measurements
and runtime hashes for this change are recorded separately in
`docs/maps-import-performance-verification.json`. Host load was not controlled;
optimized samples were cold guest restarts of the same prepared package.

### Paged offline addresses and POIs

`NXADDR01` is an optional public search segment in version-2 `NXMPGD01`
containers. A checksummed container directory pins the SHA-256 of the 32 KiB
search directory; that directory pins each 16 KiB page and its trigram filter.
Import validates all page hashes, record bounds and filters before publication.
Runtime reads only the directory and candidate pages, checking each page again.
There is no whole-region address catalogue allocation. Capacities are explicit:
480 pages, 64 records per page, 256 bytes per record, 30,720 records per region,
eight retained ranked results and a 48-byte query. Oversized input is rejected;
it must be split into regions. Legacy name-only containers remain readable.

The storage PD performs asynchronous matching, yielding between disk completions.
New query revisions supersede older work at the next completion. Closing search
cancels its query; navigation waits for the current read before reusing the shared
handoff. Private saved-place reads and query reads serialize over that handoff.
The UI shows loading, empty, damaged-index and top-eight/refine states. Address
and POI details show the category and available address. A selected result is
an independent representative map point, never a guessed association to a nearby
MWM feature; it can be saved using the existing private saved-place store.

The reproducible fixture uses the pinned Geofabrik extract in `address-source.json`
and the existing Liechtenstein geometry. It covers Vaduz/Schaan and surrounding
Liechtenstein (~160 km²): 12,372 explicit addresses, 968 named POIs, 3,610 road
records and 114 places, 17,064 total, in 267 pages (4,407,296 bytes). These are
real records, not repeated synthetic data. Road segments are not merged. Source
and geometry snapshots differ, and coverage depends on explicit OSM tags. No
relation-only POIs, inferred street assignments, routable graph, online geocoder
or full Unicode language search is supplied. ASCII plus common Latin-1 accents
are folded; other Unicode matches byte-exactly. The database remains ODbL-1.0,
© OpenStreetMap contributors; see NOTICE.

Build-time extraction uses a host-only pyosmium environment; no POSIX or Python
runtime is added to the guest:

```
python3 -m venv build/maps-city-data/venv
build/maps-city-data/venv/bin/pip install osmium
build/maps-city-data/venv/bin/python experiments/comaps-native/address_index.py \
  --source build/maps-city-data/liechtenstein-261101.osm.pbf \
  --sha256 a2b39f601f22f8f9fb76a1f6d134ac64a97a919036767ac30e1e14a0e144df2e \
  --profile build/comaps/search-tests/spatial/Liechtenstein-profile.json \
  --output build/maps-city-data/city.nxsearch
```

Pass `--map-address-index build/maps-city-data/city.nxsearch` alongside
`--map-large-import --map-files --map-files-fixture` to either disposable builder.
This replaces only the public source fixture's search segment. It adds no data
to a regular VM. `tests/maps_address_test.c` compares filtered results with a
full scan and checks damaged pages. `tests/maps_address_utm.py --guest ...
[--mobile]` exercises encrypted Files import, addresses/categories, details,
search replacement/cancellation, pan/zoom, private saves, OS lock and cold restart.

### Native offline walking preview

`--map-walk-graph build/maps-walk-data/vaduz.nxwalk` adds a bounded walking graph
alongside the address index in version-3 paged import containers. Geometry and
address-only v1/v2 containers remain supported. The additional graph descriptor
is hashed and structurally checked before import publication and again when read
for routing. Its runtime cache is invalidated on a new region directory. The
worker links only native C/newlib math, not a POSIX layer or the CoMaps framework.
The upstream audit covered `routing/index_graph.hpp`, the routing CMake target,
and `routing_common/pedestrian_model.cpp`: their geometry/index/classificator and
country-model dependencies exceed this first preview's scope. The exporter and
solver here are original code with an explicitly narrower walking policy.

The pinned OSM graph covers Vaduz/Schaan (9.48–9.56 E, 47.10–47.20 N). Original
OSM node IDs determine connectivity, so roads crossing in XY do not join unless
OSM joins them. Explicit foot access overrides general access; private/no access,
locked or unsupported barriers, conditional access, unsupported foot-direction
access, indoor/construction areas, impassable surfaces and difficult alpine paths
are excluded. Car-only one-way tags do not constrain pedestrians;
`oneway:foot=yes/-1` does. Explicit pedestrian turn-restriction relations exclude
their member ways conservatively rather than silently ignoring the restriction.
This policy is not the full CoMaps country-specific routing model.

The graph is 1,432,880 bytes: 43,315 nodes and 92,464 directed arcs. Limits are
65,536 nodes, 196,608 arcs, 64 outgoing arcs per vertex, a 3 MiB graph cache and
4,096 output points. Dijkstra uses fixed distance/parent/heap arrays, with at most
128 settled vertices per continuation. Those continuations run in the storage PD,
below the UI/input priority. Graph I/O uses existing IRQ-driven bounded DMA.
Import validation directories live in fixed storage, not on the 16 KiB stack;
the shared builder retains its compiler stack-frame check.

Open WALK in the map footer. Pick start/end by tapping the map, or select a
search result/map feature first and use Start here/End here. Plan walk draws the
actual graph path and fits it into view. Distance excludes the endpoint snap gaps;
those distances are shown separately. Time is an approximate 5 km/h walking
estimate with no elevation model. Endpoints snap only to existing nodes within
100 m; the preview does not assert that the gap to the chosen point is walkable.
No path, outside-area, damaged-data and capacity errors are explicit. Cancel/Clear
invalidates the current revision; late results cannot restore a canceled route.
Routes/endpoints/history are not persisted, and leaving Maps or OS lock clears
them. The managed store/viewer cache and work arrays are included in OS erasure.

Prepare the graph using the host-only pyosmium environment described above:

```
build/maps-city-data/venv/bin/python experiments/comaps-native/walk_index.py \
  --source build/maps-city-data/liechtenstein-261101.osm.pbf \
  --profile build/comaps/search-tests/spatial/Liechtenstein-profile.json \
  --output build/maps-walk-data/vaduz.nxwalk --legacy
```

Both disposable builders accept the new flag together with `--map-address-index`
and the existing large Files import flags. `tests/maps_walk_test.py --graph ...`
compares the native solver with an independent Python heapq oracle and tests
access policy, distinct-node crossings, direction, disconnection, identical/far
endpoints, cancellation and malformed graphs under ASan/UBSan. The live test uses
fresh desktop/mobile fixtures with public data; no installed personal VM is used.

`docs/maps-walking-verification.json` records the exact live UTM-tested snapshot.
A subsequent host-only package fix keeps the region update generation independent
of the walking graph format version. `tests/maps_walk_pack_test.py` checks this
regression; `docs/maps-walking-package-verification.json` records regenerated v1/v2
packages passing the native sanitizer import/crash checks. The v1 package is
byte-identical to the live-tested input, and guest sources/ELFs are unchanged by
this packaging fix. The exact-build auditor intentionally requires matching
staged source fingerprints; it must run against the tested snapshot or a newly
built and tested stage, rather than accepting changed build tools silently.

### Offline walking directions and route controls

The optional v2 `NXWALK01` graph appends an arc-to-name table and at most 4,096
fixed 64-byte UTF-8 road names. V1 graphs remain readable with an explicit
"Unnamed path" fallback. `walk-directions-source.json` pins the named Vaduz/Schaan
graph: 1,837,936 bytes, the same 43,315 vertices/92,464 arcs, and 550 names.
Use the extraction command above without `--legacy`, with output
`build/maps-walk-data/vaduz-directions.nxwalk`, to reproduce the named graph.
The exporter preserves connectivity and conservative walking access rules;
coordinates that happen to cross do not create junctions.

Directions use the exact computed route, with distance totals from its graph
arcs. Road changes and significant turns at junctions start instructions;
short bearing baselines suppress tiny geometry bends. At most 128 directions
(including arrival) and 4,096 route points are returned. Overflow is an explicit
capacity error. The fixed graph cache plus routing job is 4,843,584 bytes;
this excludes existing storage workspace, frame/geometry buffers and the UI copy.
No GPS, heading tracking, voice, roundabout exit counting, crossing safety,
elevation model or full CoMaps country routing model is provided. Endpoint snap
gaps remain separate from the walking distance; manually check the real paths.

Use **Swap** to exchange endpoints and calculate the reverse walk, **Fit route**
to restore the overview, or **Steps** to page through directions. Selecting a
step fits and highlights that section in orange while retaining the full blue
route. Start and destination labels appear in the route controls. Closing the
panel and browsing places/search keeps a ready route; Clear, endpoint changes,
region changes, leaving Maps or OS lock invalidate it. Route history and labels
are not persisted. Directions, endpoint labels and worker state are erased with
the managed Maps group at lock.

`tests/maps_directions_test.py --graph build/maps-walk-data/vaduz-directions.nxwalk`
checks named turns and distances under ASan/UBSan, rejects malformed names and
capacity overflow, and independently verifies every route arc and instruction.
`tests/maps_directions_utm.py --guest ... [--mobile]` exercises the actual shared
UI, Files import, controls, place browsing, cancellation, lock and restart using
only marked disposable fixtures.

### Full imported-region walking graph

`walk_index.py --full-region` exports the complete supported walking subset of
the pinned PBF within the imported profile bounds, rather than the earlier
Vaduz/Schaan crop. `walk-region-source.json` pins 100,068 nodes, 210,694 arcs and
1,032 names in a 5,079,040-byte `NXWPG001` file. Coverage is the imported
Liechtenstein extent; it does not promise a path at every point, infer missing
OSM links, or route across an unimported border. Access/barrier exclusions remain
the conservative preview policy described above.

The graph contains a 16 KiB header and 309 independently hashed 16 KiB data
pages, ordered spatially. Container directory v4 pins the header digest as well
as the full segment digest. Import verifies all pages and canonical adjacency
before durable publication, using the existing fixed 8 MiB segment workspace.
At runtime the worker reads the header and requests missing node, edge and name
pages through IRQ-driven disk I/O. A fixed 64-slot LRU holds at most 1 MiB of page
payload, independent of graph/file size. Older graph/container versions remain
readable. The fixed node-state capacity is 131,072; graph limits are 262,144 arcs,
4,096 names and 504 data pages. Oversized/malformed data is rejected explicitly.

The worker cooperatively scans endpoints and initializes state, settles at most
128 vertices per activation and yields during reconstruction/directions. It
retains no pointers into evictable cache slots. Revisions cancel delayed reads
and calculations; each supplied page is hashed and structurally checked before
use. The routing job and page cache use 4,451,416 bytes, excluding the 3 MiB
legacy compatibility cache, the separate header, existing import workspace,
renderer geometry/frame and UI result copy. Total fixed routing allocations are
reported by the worker separately from the 1 MiB active paged cache.

The shared UI labels **Full-region walking** and outlines the imported coverage.
It distinguishes **Outside imported walking coverage**, **More than 100 m from
supported paths**, **No connected walking route**, capacity limits and damaged
data. These are manually planned offline directions, with no GPS/live guidance.
Clear/hide/lock still invalidates route state; full OS lock erases the managed
worker including its page cache and graph work arrays.

`tests/maps_walk_paged_test.py` compares real full-region routes with independent
Dijkstra results and tests cache bounds, yielding, direction totals, cancellation,
coverage errors, corrupt pages and interrupted import recovery under sanitizers.
`tests/maps_region_routing_utm.py --guest ... [--mobile]` tests the same graph in
fresh desktop/mobile fixtures without personal wallet or chat data.

Full-region fixtures need room for two encrypted 22.95 MB sample packs and
record overhead. Use `--vault-mib 128` with `tests/desktop_apps_run.py` or
`tests/mobile_browser_utm.py`; the default remains 64 MiB. This option creates
a fresh disk. Never grow a populated vault in place: its history records are
anchored at the partition end. The earlier memory figures above describe their
original 65,536-node snapshots; the current larger node-state cap is accounted
for in the full-region job figures and runtime verification report.

### Searchable walking endpoints and private saved walks

From either endpoint control, use offline address/POI search, an unlocked saved
place in the current region, or a manual map point. A currently selected public
place can still be accepted directly. The search result sets the named endpoint
without loading a separate details page. Closing search cancels that endpoint
selection; Clear, hiding Maps and OS lock discard transient planning state.

The route panel's **Save** explicitly stores a named endpoint plan. **Walks**
(or the Walks link in Saved places) opens up to six private saved walks. Each
stores the two absolute coordinates and labels, the region identity/version and
graph digest. Directions and route geometry are never persisted. Opening always
recalculates against the installed graph; a changed version/digest is reported
as fresh directions after a map update. A missing/replaced region cannot silently
reuse another region's graph. Existing coverage/path/capacity errors still apply.
Saved walks can be deleted from their list. Names are limited to 63 UTF-8 bytes.

Saved walks use the same Maps-only derived OS-unlock key and two flushed,
authenticated 4 KiB ciphertext banks as saved places. The private payload grows
from 2,048 to 3,840 bytes, preserving all 16 saved-place slots and adding six
walk slots. New bank identifiers are `NXMPS003` (separate passphrase) and
`NXMPS004` (OS session key). Existing `NXMPS001`/`NXMPS002` banks remain readable:
the old place payload is retained, with an empty zero-extended walks section.
The next save writes the other bank in the new format; authentication failure
or an interrupted newest write can recover the older complete bank. This is
forward migration; an old binary cannot read the new format. It does not add
hardware anti-rollback or change the existing OS-lock security scope.

Cleartext records, pending names/endpoints and route state remain in the managed
Maps renderer and are erased on OS lock. Persistence transfers only ciphertext;
calculating a walk separately gives the managed routing worker its active
coordinates, which are also erased with that worker on lock. The public graph
cache and Files-selected-file authority
remain unchanged. Tests use fresh `maps-saved-walks` disposable desktop/mobile
fixtures, public map packs and dummy names/passphrases only.
