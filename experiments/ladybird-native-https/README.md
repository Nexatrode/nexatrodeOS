# Native Ladybird controlled HTTPS

This diskless experiment extends the immutable native image milestone with a
bounded asynchronous ResourceLoader bridge. It is a native seL4/Microkit image,
not Linux, a POSIX browser port, or a browser running inside another OS.

The UI PD has only its existing heap/GC/frame mappings plus a writable request
page and read-only reply pages. A separate Rust HTTPS worker uses the existing
native TCP service, entropy driver and mapped PL031 RTC. The worker independently
permits only `10.0.2.2` and the two ports recorded in the ignored build stage.
It verifies TLS certificates; its short-lived fixture CA is an explicit test
build input. No CA is installed into macOS trust/keychain. The bad-certificate
server uses a different CA.

Top-level and subresource loading share a single-flight bounded queue (16 jobs,
2047-byte URL, 16KiB response headers, 64KiB maximum response copied into the UI,
16KiB of shared-page body staging per UI poll). CSS and classic scripts retain their 16KiB limits;
images retain the previous 64KiB encoded / 512-pixel side / 65536-pixel bounds.
Redirects permit at most four same-origin HTTPS hops. The existing page remains
visible until a verified HTML response succeeds. Home/back, Reload and Stop
retain a usable page after errors. Old navigation generations cannot commit a
page after replacement. Engine cells and completion callbacks remain GC-rooted.

The inherited trusted display/input drivers retain their broad VirtIO MMIO
window. Its four pages are shared explicitly with NIC/RNG, with no overlapping
physical memory-region declarations. This is a fixture driver-trust boundary,
not production per-device driver isolation. The browser never gets MMIO.

## Build and test

The verified `build/ladybird-native-images` prerequisite must exist and match its
manifest. Preparation copies it into an owned stage and leaves it unchanged.

```
python3 experiments/ladybird-native-https/prepare.py
python3 experiments/ladybird-native-https/verify.py
python3 experiments/ladybird-native-https/build.py
python3 experiments/ladybird-native-https/compose.py
caffeinate -dimsu python3 experiments/ladybird-native-https/utm.py \
  --template /Volumes/untitled/sel4-personal-os/.cache/utm-accelerated/template.plist
```

F12 opens the controlled HTTPS fixture. Ctrl+L edits the address, Ctrl+R reloads,
Alt+Left returns to the packaged page, and Escape outside the address field stops
pending work. The harness starts/stops loopback TLS servers within its lifetime.
A retained VM can display its loaded page afterwards, but reloading requires the
fixture server context. `LADYBIRD_HTTPS_ONLY=1` is a development shortcut and never
qualifies as complete regression evidence.

No saved wallet/chats, regular VM, disk image, host folder sharing, clipboard,
host USB or Pixel hardware is used. Network is QEMU user networking with an
independent worker authority check; this is not an arbitrary Internet browser.
Full Fetch/CORS/CSP, credential storage, module scripts, streaming pages,
responsive/animated images, production codec isolation and the full Ladybird
painter remain outside this milestone. No claim is made of production browser
security.

Port code is BSD-2-Clause unless its existing file states otherwise. The Rust
worker derives from the BSD native NetSurf worker, not the GPL NetSurf C fetcher.
The pinned Ladybird source and exact dependency notices remain in the generated
build manifest/licenses, including rustls/ring and the inherited image codecs.

The inherited image-source regression is observed after its second actual load
event, then waits for its original guard/count/complete condition under the
existing harness deadline. A fixed600ms timer was observed running before the
queued second load event under host load (repeat35); later observation confirmed
two loads, complete=true, guards=false. No image guard assertion is removed.
Header parsing and the final bounded engine copies are not sliced into16KiB
turns. General cache/304 redirect semantics remain a follow-up.

Run the reproducible image-source/GC stress test before full acceptance:

```
caffeinate -dimsu python3 experiments/ladybird-native-https/stress_utm.py \
  --template /Volumes/untitled/sel4-personal-os/.cache/utm-accelerated/template.plist --boots 1
```

It records40 actual load-event/count/guard and realm-GC cycles with the exact
loader and harness fingerprints. The normal two-boot suite then exercises the
controlled native HTTPS resources and all inherited browser checks. Serial
baseline checks remain strict: the worker emits no asynchronous startup banner
that can split those diagnostic markers.
