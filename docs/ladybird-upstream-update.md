# Ladybird upstream update path

The NexatrodeOS Ladybird port is built from a pinned upstream snapshot. Changes
in Ladybird do not flow into this worktree automatically. The source pin lives
in `experiments/ladybird-native-dom/prepare.py`; that stage archives the pinned
commit, and later browser stages inherit its source and build manifest. This
keeps desktop and mobile builds reproducible and makes API drift visible at a
single boundary.

## Current revisions

- Port baseline: `162412c81a44f37b9aa5686a431c1c5b0f9dd31c` (2026-05-30).
- Local upstream checkout observed during this review: `708db256c2e248d2bab224cb889fe726ac5ee22c` (2026-12-09).

The local checkout is evidence of available upstream history, not a declaration
that this is the latest remote revision. Check the remote before choosing a new
pin.

Use `python3 experiments/ladybird-native-dom/upstream_delta.py --source
~/github/ladybird --target origin/master` to compare the pin with a local ref.
The report groups changed files and recent commits by parser, DOM, layout,
painting, JavaScript, and runtime. It is read-only and does not fetch or alter
the upstream checkout.

## Changes that touch the port boundary

Since the current pin, upstream moved more HTML parser work into Rust, including
incremental parsing, parser state and script steps, tree reads and insertions,
and parser end-state handling. The port currently compiles upstream C++
`HTMLParser` and `HTMLTokenizer` and wraps incremental network delivery in its
native `ParserBoundary`; these interfaces must be re-audited before moving the
pin.

The change is visible in the API: the pinned parser owns an `HTMLTokenizer` and
the native bridge calls `rust_html_parser_create()` followed by
`rust_html_parser_run_document(parser, tokenizer, ...)`. The newer parser owns
its Rust parser object and exposes operations such as
`rust_html_parser_create(HTMLParser*, input, ...)` and
`rust_html_parser_run(...)`. That means the first migration task is to replace
the old parser bridge's creation/run lifecycle while preserving NexatrodeOS's
bounded token admission, incremental HTTPS delivery, parser-blocking script
resume, abort, and EOF behavior.

Upstream also moved DOM tree links/state and display-list/compositor planning
further into Rust. The current NexatrodeOS layout and painter adapters depend on
those ownership and presentation boundaries, so the update review must include
DOM lifetime, layout invalidation, display-list delivery, and frame presentation,
not only whether the C++ files compile.

## Rust parser migration probe

The isolated compile probe built the newer
`Libraries/LibWeb/HTML/Parser/Rust` crate. That crate contains both tokenization
and the upstream `TreeConstruction` HTML tree-building algorithm, so this is
compile evidence for those core algorithms on the NexatrodeOS target. It does
not cover the newer `Libraries/LibWeb/Rust` parser controller, its Rust DOM
integration, or a linked browser run.

The parser crate uses a small AK surface (`Utf16View`, UTF-16 fly strings,
Unicode helpers, and raw slices), while the default `ak` crate also compiles
unrelated modules that assume host services such as `std::fs`, `std::io`,
mutexes/condition variables, thread-local storage, and process IDs. In the
isolated build tree, selecting the needed AK modules and using the current
single-mutator cache assumption allowed the tokenizer and tree-construction
crate to compile. The candidate is under ignored `build/` output, does not
change the working browser pin, and is not linked into the browser.

The separate upstream `Libraries/LibWeb/Rust` crate owns the surrounding parser
lifecycle and increasingly more DOM work. Its manifest depends on AK, GC,
compositing, compression, graphics, IPC, text codec, URL and XML Rust crates
plus Rayon. Its parser entry points move input ownership, resume/abort state,
and DOM callbacks behind that crate. The remaining migration probe must address
that controller and callback boundary, then reconcile it with NexatrodeOS's
bounded admission, streaming, script-resume, and cancellation contracts.

## Full upstream Rust crate host build

At upstream commit `7922dddbba0a3a8f0a4a18b3f8e4ca8ab6593fb3`, I staged the
complete tracked `AK`, `Libraries`, `Meta`, and `Services` inputs in ignored
`build/ladybird-fullweb-review/` and built the actual `libweb_rust` crate for the
host with the pinned nightly toolchain. The build completed successfully. This
is stronger than the HTML tokenizer/tree-builder rlib check: the current full
Rust LibWeb source and its local Cargo dependency graph are internally coherent
at this revision on a supported host.

I also carried the existing Microkit `no_std` compatibility profile into this
same revision's isolated stage. With the bounded `AK::Region` adapter, explicit
AK feature selection, and Ladybird's existing cross-language heap allocator
mode, both the current AK crate and current upstream HTML tokenizer/tree-builder
crate compile to AArch64 Nexatrode rlibs. The artifacts are in
`build/ladybird-fullweb-review/target-nexatrode/aarch64-nexatrode/release/`.
This shows the port can reuse and compile the latest upstream HTML algorithm
crate against Nexatrode's target profile; it is still compile-only, because the
region and shared heap symbols have not been connected to the running Microkit
component in this stage.

It does not establish that the crate builds or runs on NexatrodeOS. The target
is `aarch64-unknown-none` and has no Rust `std`; current LibWeb also directly
uses Rayon pools and parallel iterators, thread-local state, `Instant` and
`SystemTime`, environment switches, and abort paths. AK's region backend only
selects Unix, Windows, or Miri today, so Microkit still needs an explicit,
bounded implementation. Those APIs need real Nexatrode services or deliberate
single-threaded/feature-profile changes; a compile-only fake would not be a
valid port. The full upstream source pin remains unchanged until those target
interfaces and desktop/mobile runtime behavior are reconciled.

## Update procedure

1. Record the candidate upstream commit and compare its changed files and
   relevant commit history against the pinned revision.
2. Build the candidate in a separate generated stage. Keep the current pinned
   desktop/mobile artifacts intact until the candidate links.
3. Reconcile the parser, DOM, layout, and display-list adapters with the new
   upstream interfaces; keep web-facing behavior in upstream Ladybird wherever
   possible and confine OS services to NexatrodeOS adapters.
4. Run host checks and controlled desktop/mobile runtime checks on disposable
   data. A successful link alone does not prove page behavior or input,
   networking, storage, or lock recovery.
5. Update the pin only after the desktop and mobile manifests, verification
   evidence, and documented limitations all name the same upstream revision.

The browser is a port, not a separate reimplementation: upstream engine and
web-platform changes can be adopted, but each pin change is an integration task
because the OS service and compositor boundaries are NexatrodeOS-specific.

## Full LibWeb target dependency audit

The next target build was attempted against the same isolated upstream revision
using `-Zbuild-std=core,alloc,compiler_builtins` and the Nexatrode target JSON.
It stops before compiling `libweb_rust`: current upstream dependency features
select host-standard-library paths. The reverse dependency graph identifies
`simd-adler32` through `fdeflate` and `png`; `fdeflate` enables that crate's
default `std` feature even though its decoder does not require it. A local
staging-only patch disabling those defaults gets past that first failure.

The next failures expose the larger feature-profile mismatch: `png` enables
default `flate2`, `crc32fast`, and `miniz_oxide` features; `flate2` enables
runtime detection and `std` for its zlib backend; `LibRegex` and `chardetng`
select `memchr/std`; `serde_json` is also built with its `std` feature. Some
upstream code additionally uses `std::io` for stream compression, while LibWeb
itself depends on Rayon and thread-oriented APIs. This is not one missing Rust
crate that can safely be stubbed. It is a target profile spanning the Cargo
feature graph plus concrete services for scheduling, time, randomness, and
bounded I/O.

The second isolated target attempt patched only staged registry copies of
`png` and `fdeflate` to remove unnecessary codec defaults and select flate2's
allocation-backed Rust backend. Cargo's graph confirms this removes the PNG
path's `crc32fast/std` activation. Compilation then reaches a separate
upstream `LibCompress` path: its manifest explicitly enables Brotli's `std`
feature and flate2's `zlib-rs` backend, and Brotli's std adapter pulls in
`alloc-stdlib`. The custom `std` shim is currently wired only to selected AK,
Unicode, regex, and HTML tokenizer packages; it is not a target-wide Rust
sysroot and cannot transparently give third-party crates the standard prelude.
So those codec defaults must be addressed at their own package boundaries,
likely by adding a target-specific no-std adapter in LibCompress and enabling
supported allocation-only codec APIs, rather than by pretending a full `std`
exists. The broader full-target dependency build remains failing at this
boundary.

The bounded AK region/heap C ABI candidate covers region allocation only; it
does not solve those higher-level APIs. The next implementation should define a
Nexatrode Cargo profile that turns off host-only defaults and selects
`no_std` codec/search implementations where upstream supports them, then build
that dependency slice independently. APIs with no `no_std` mode need explicit
Nexatrode implementations or a target-only upstream seam. The host build and
parser rlibs remain valid evidence, but the attempted full target build is
currently a failure and there is still no linked target LibWeb artifact.

## Codec no-std adapter probe

I added a `nexatrode` feature in the isolated full-upstream LibCompress copy.
Under that feature it builds as `no_std`, uses Brotli's
`CompressorWriterCustomIo` and low-level decompressor APIs with a `Vec`-backed
Brotli allocator, and uses flate2's allocation-backed I/O mode (`alloc::io`)
with its nightly `flate2_unstable_nightly_alloc_io` cfg. The pinned Brotli
9.1.3 crate itself also builds with default features disabled. The currently
resolved zlib-rs release builds with this target profile; older resolved
releases may need an allocator adaptation because their Rust allocator path
assumes `std`.

Evidence: `libcompress_rust` compiled as an AArch64 Nexatrode `no_std` rlib at
`build/ladybird-fullweb-review/libcompress-nostd-target/aarch64-nexatrode/release/liblibcompress_rust.rlib`,
and the same staged crate compiled for the host with its default `host` feature.
The reusable source change is [7922-libcompress-nostd.patch](../experiments/ladybird-native-dom/patches/7922-libcompress-nostd.patch),
which applies cleanly to a fresh archive of the same upstream commit. This was
a compile probe, not a codec round-trip test or a linked VM component. Its
`Vec` allocator uses the component's eventual Rust global allocator; that
allocator is not yet wired to the bounded Microkit heap here. The full
`libweb_rust` target build still has other default-`std` dependencies and
Rayon, thread, time, and environment APIs to adapt.

## Current full target attempt

The latest staged build adds a `libweb_rust` Nexatrode feature to select the
codec and AK parser profile, then builds the upstream `libweb_rust` dependency
graph for the custom AArch64 target. It gets beyond the earlier compression
feature selection and reaches `LibCore`, `LibHTTP`, `LibAllocator`, and
third-party crates. It still does not produce a `libweb_rust` artifact.

The first failures show distinct integration work: `LibCore` imports
`ak::time`, `std::ptr`, `std::sync`, and `std::thread::ThreadId`, but the
parser-only AK feature intentionally disables time and the existing
`nexatrode-libjs-std` facade has no OS thread/event-loop implementation.
`getrandom` has no built-in backend for this target, but selecting its
documented `custom` backend lets compilation proceed; the eventual embedding
component still must provide `__getrandom_v03_custom` by calling the existing
protected entropy service. `LibAllocator` initially fell
through to `std::alloc::System` because its target link mode was not configured
with `LADYBIRD_LINKS_AK`; setting that variable clears those `System` errors
and selects Ladybird's cross-language heap ABI (the unresolved ABI still needs
to be supplied by the Nexatrode component at final link). PNG's vendored
`fdeflate` dependency also uses
`std::io` directly, so disabling its default Cargo features cannot make it
`no_std` by itself. A broad `--no-default-features` experiment is invalid for
the workspace because it removes required crate-local compatibility features
and causes unrelated prelude/type errors.

A fresh rebuild of this staged profile now reaches the `fdeflate` compile and
fails there with `can't find crate for std`; `fdeflate` has no `no_std` crate
attribute and its compressor directly imports `std::io::{Read, Write, Seek}`.
The dependency is pulled into `libweb_rust` through `LibGfx/Rust`'s `png`
dependency. In that crate, the direct use is `png_encoder.rs`, called by the
C++ `Gfx::PNGWriter` bridge; this is PNG output, not the browser's page image
display path. The separate `LibImageDecoders/Rust` also depends on `png`, but
it is not in this `libweb_rust` Cargo dependency graph. This gives two
behavior-preserving options to investigate: add a real allocation-only PNG
profile, or move PNG output behind a native Nexatrode encoder while keeping
the upstream host implementation unchanged. It is not a reason to remove PNG
image display from the browser.

This narrows the next engineering step: add a real target profile for the
shared Rust runtime boundary (allocator selection, clock, entropy, event loop,
and thread identity), then choose or adapt the PNG/DEFLATE path. Do not widen
the parser-only facade into a pretend general-purpose `std`; it has no
threading, clock, filesystem, or randomness semantics and must not imply those
services exist. Evidence remains compile-only; a successful target link and
runtime page tests are still required before the upstream pin can move.

The entropy sub-boundary now has a separate target-compiling adapter at
[`runtime-adapter`](../experiments/ladybird-native-dom/runtime-adapter/README.md).
It implements getrandom 0.4's `__getrandom_v03_custom` callback by requesting
16-byte samples through the browser's protected HTTPS-worker endpoint 5
(request `0x402`, success `0x400`); the worker owns the direct entropy-service
call on its endpoint 2. The adapter compiles as an AArch64 Microkit rlib and
its archive exports the expected symbol. This verifies neither protected-call
delivery nor a running browser entropy request.

## LibCore target profile follow-up

The runtime adapter now also exports monotonic time from the ARM generic
counter and a realtime clock request hook. The AArch64 adapter build succeeds,
and `nm` confirms all three symbols (`__getrandom_v03_custom`, monotonic time,
and realtime time). Realtime requests the HTTPS worker's existing endpoint 4;
the mobile browser reaches it through browser endpoint 4, while desktop reaches
it through browser endpoint 6 because desktop endpoint 4 is reserved for
encrypted browser storage. The desktop composition now declares that mapping.
These are compile and manifest-level checks, not runtime clock or entropy
delivery evidence.

The protected-call channel numbers are profile-specific because the current
systems already reserve channels for storage and timers. Browser endpoint 2 is
the timer path. Browser endpoint 5 requests entropy from the HTTPS worker,
which then calls the entropy service. The worker serves realtime time on its
endpoint 4: mobile browser endpoint 4 reaches it, while desktop browser
endpoint 6 reaches it because desktop endpoint 4 belongs to the encrypted
browser-vault transfer. The runtime adapter has a `mobile` Cargo feature for
this distinction, and both desktop and mobile AArch64 Microkit profiles now
compile with the three hooks exported. The desktop manifest inventory checks
that endpoint 5 (entropy) and endpoint 6 (clock) are protected calls to the
expected worker endpoints. The browser image still does not link this adapter,
and neither protected protocol has yet been exercised by the full upstream
browser at runtime.

I staged the LibCore crate-root target profile and gated its host command-line
parser from the bare-metal build. That reduced its first compile attempt from
roughly 196 diagnostics to 24. The remaining errors now isolate the actual
service gap: upstream `anonymous_buffer.rs` only defines Unix and Windows
handle/platform implementations, and it directly needs `std::io`; the custom
target has neither. Event-loop code also needs explicit `alloc::boxed::Box`
imports, and `process::terminate_immediately` has no bare-metal implementation.
These errors should be fixed at the LibCore platform boundary, not papered over
by adding pretend filesystem, process, or shared-memory behavior to the Rust
compatibility facade. The edits and logs for this reduction remain in ignored
`build/ladybird-fullweb-review/` staging output; they have not been integrated
into the shipped browser source or linked into a Nexatrode component.

The shared-memory gap is a capability and ownership contract, not just an
allocator call. Ladybird's `AnonymousBuffer` can transfer a handle to a
compositor/decoder, duplicate it, keep mappings alive independently, and
validate that the backing object cannot be truncated after validation. The
Nexatrode implementation therefore needs a memory-object authority that can
allocate frames, issue appropriately restricted mappings/capabilities, and
retain lifetime through the last receiver. A pointer-only shim would lose the
cross-domain and revocation properties. Before implementing this backend,
define whether browser decoding and rasterization share one protection domain
or cross domains; the latter needs an explicit shared-frame capability protocol.
The current mobile/desktop browser prototypes use their own bounded buffers and
do not yet provide that upstream `AnonymousBuffer` contract.

The pinned upstream API has both Rust and C++ sides. Rust's
`Libraries/LibCore/Rust/src/anonymous_buffer.rs` owns and maps the backing
handle; C++ `Libraries/LibCore/AnonymousBuffer.cpp` maps the transferred handle,
duplicates it for snapshots, and checks backing size before trusting it. The
API is used for decoded image pixels (`LibImageDecoders/Rust/src/pixel_memory.rs`)
and large WebSocket payloads (`LibRequests/WebSocket.cpp` and
`LibRequests/RequestClient.cpp`), among other paths. A Rust-only handle shim
would therefore leave the C++ ABI and actual browser data paths broken.

The current Nexatrode desktop composition already has a fixed browser surface
shared with the compositor (`ladybird_frame`) and a separate bounded HTTPS
request/response page. Those mappings cover the existing UI and network path;
they do not implement arbitrary transferable buffers. A viable first native
profile can keep decode/raster allocations private to the browser protection
domain and publish only its fixed frame, while network payloads stay bounded in
the existing worker pages. Any upstream path that requires a buffer handle to
cross a protection-domain boundary must use an explicit capability-backed slot
protocol or remain unavailable; it must not reinterpret a pointer as a handle.

The native layout candidate now has a separate private-buffer backend in
`experiments/ladybird-native-layout/native_anonymous_buffer.cpp`. It allocates
inside the browser PD using zero-filled `calloc` and relies on that pinned
revision's reference-counted `AnonymousBufferImpl` for local ownership. The
candidate destructor wipes private bytes before freeing them. Descriptor
adoption remains `ENOTSUP`. This supports local palette/image-buffer allocation
but does not implement IPC transfer or capability revocation. The pinned
revision does not expose the newer snapshot/backing-validation methods, so this
candidate does not claim them. The `--paintable-tree-candidate` build compiled
the backend and strict-linked the candidate with zero missing symbols. No UTM
runtime exercise has been done for this change.

## Freestanding LibCore compile increment

For the isolated upstream `7922dddbba0a3a8f0a4a18b3f8e4ca8ab6593fb3` tree, the
small LibCore issues that do not require adding an OS service are now captured
in [`7922-libcore-freestanding-basics.patch`](../experiments/ladybird-native-dom/patches/7922-libcore-freestanding-basics.patch).
It imports `Box` explicitly in the Rust event-loop modules because an external
minimal `std` facade does not inject the sysroot prelude, and routes
`terminate_immediately` through the target's existing fail-stop `abort` hook.
This does not implement threads or process management.

Applied with the staged anonymous-buffer candidate, the focused AArch64
`libcore_rust` release build now succeeds. The candidate uses a thread-confined
`Rc` backing so the single-mutator assumption is enforced by Rust's type
system; an earlier `Arc` version needed unsafe `Send`/`Sync` implementations
and was removed. The staging script is idempotent and can reapply the candidate
without duplicating module declarations.

This is only a local browser-domain allocation backend. It deliberately does
not create transferable handles, prove C++ ownership compatibility, or supply
Microkit shared-memory capabilities. The full `libweb_rust` target still fails
before reaching its own source: the latest clean attempt fails in vendored
`fdeflate` because it imports `std::io` and does not declare a `no_std`
profile. The `fdeflate` issue is narrowed to a dependency used by LibGfx's PNG
encoder; the separate image-decoder crate is outside the current LibWeb Cargo
graph. Next, preserve the needed PNG output behavior with a target-capable
codec path, then continue through LibWeb's thread/runtime dependencies and
the C++ buffer ABI. Nothing in this compile result is a linked or runnable
upstream browser.

## Follow-up on the image codec dependency slice

The isolated target image-codec build now compiles the staged YUV 0.8.20
dependency with a target-only scalar `no_std` profile. Its host dependency
remains on upstream defaults. The staged patch disables `num-traits` defaults
in YUV and selects `libm`; this keeps the adaptation inside the target profile
instead of changing host behavior. The reusable stage script is
[`stage_yuv_nostd_profile.py`](../experiments/ladybird-native-dom/stage_yuv_nostd_profile.py).
To isolate that evidence from LibGfx's concurrent PNG and AK failures, I added
a generated workspace member under ignored `build/` and compiled `yuv` alone
for the custom AArch64 target. That build completed in release mode; remaining
warnings are cfg declarations for disabled optional YUV features and unused
alloc imports. The adapter also now imports `num_traits::Float` for the scalar
gamma `powf` calls, and repeated staging produces identical source hashes.

The first PNG attempt exposed that the crate assumes the Rust standard prelude
and imports `std` I/O in multiple decoder, encoder, and text metadata modules.
That attempt failed and was discarded. A follow-up target-only profile now
selects allocation-backed flate2 I/O, disables codec defaults that activate
`std`, and adapts those imports and scalar gamma math. Its reproducible stage
script is
[`stage_png_nostd_profile.py`](../experiments/ladybird-native-dom/stage_png_nostd_profile.py).
The PNG crate compiled to an AArch64 target artifact in the integrated LibGfx
build; the YUV target artifact also compiled. This is compile evidence only,
not a PNG decode/encode round trip or a linked browser image test.

That integrated LibGfx attempt now advances through PNG, YUV, AK's event-loop
profile, LibCore, and the compression dependencies. The next blocker is
LibIPC: its upstream Rust crate assumes a full `std` prelude and host transport
types, while the Nexatrode target has no `std`. It also expects a global
allocator and panic/runtime integration. Some transports are explicitly Unix
or Windows-specific, and LibGfx's font and image services use LibIPC types and
transport APIs. This requires a real Nexatrode IPC adapter or a deliberate
target profile for the upstream wire and service boundaries; a blanket fake
`std` would not provide the required transports. The current target LibWeb
build remains unlinked and unverified at runtime.

## LibIPC boundary audit and native transport direction

The current upstream `LibIPC/Rust` has two distinct layers. `wire.rs` defines
Ladybird's message headers, typed encode/decode traits, and payload encoding.
That format is useful on NexatrodeOS and is independent of Unix socket bytes.
The rest of the crate's normal `Transport` path is not: `transport.rs` and
`transport_socket.rs` use `std` synchronization, a process-wide I/O thread,
polling, Unix sockets, and descriptor transfer; other modules select Mach or
Windows handles. `TransportHandle` and `Attachment` are therefore ownership
contracts for host handles, not generic seL4 capabilities.

NexatrodeOS currently offers a different concrete contract. Microkit systems
declare each protection-domain channel and memory region up front. A small
request/reply uses `Channel::pp_call`; larger bounded payloads use mapped shared
memory and a sequence/state protocol, with `notify` to wake the peer. The
Ladybird HTTPS worker already uses that pattern for page requests and
responses. The current browser is a single protection domain with explicit
worker channels, not a process that can create socket pairs or pass arbitrary
file descriptors at runtime.

The upstream full-Web call sites make the adapter scope more specific:

| Upstream use | Current host assumption | NexatrodeOS seam to implement |
| --- | --- | --- |
| `LibWeb/Rust/src/image_decoder.rs` | Starts a separate decoder through `ServerEnd::with_transport_of_peer()` and hands its transport handle to C++ | Keep decoder isolation with a statically declared Microkit PD, bounded input/output slots, and a capability-safe frame ownership protocol; or explicitly colocate the decoder in the browser PD |
| `LibGfx/Rust/src/system_fonts/{client,host,service}.rs` | Uses LibIPC `Connection`, `DispatcherSlot`, and a font service transport | Use the local bundled-font provider where supported, or define a static font-service channel and bounded shared catalog/response pages |
| `LibWeb/Rust/src/paint_stage.rs` and `render_state/clock/render_clock.rs` | Use C++ IPC posters and connections for asynchronous presentation/clock work | Bridge to Nexatrode's existing compositor frame and timer/clock service with sequence-checked shared state and wakeups |
| `LibGfx/Rust/src/image_frame.rs` and `LibCore/Rust/src/anonymous_buffer.rs` | Encode and transfer owned handles for frame backing | Use fixed, declared shared slots with explicit ownership and bounds; never reinterpret a pointer as a transferable handle |

This means a no-std build of only the upstream wire codec would be useful but
would not unblock the browser by itself. Conversely, replacing all of LibIPC
with dummy in-process calls would erase real ownership and asynchronous
delivery semantics. The port should keep the upstream typed wire format where
it fits, then provide a Microkit transport/service boundary with these
properties: statically declared peers, bounded message and attachment counts,
sequence-checked request/reply state, notification-driven asynchronous work,
and no cross-domain buffer access without an explicitly mapped region.

The upstream paint path adds an earlier runtime requirement than the transport
itself: `LibWeb/Rust/src/stage_thread.rs` creates process-local worker threads,
parks them between jobs, and hands borrowed or owned Rust closures across the
thread boundary. `painting/ffi/main_thread_entries.rs` depends on that behavior
when it records display lists and rasterizes frames. Microkit's declared
protection-domain channels do not make an ordinary `std::thread::Thread`
inside the browser PD. Thus simply mapping `paint_stage`'s C++ poster to the
existing frame region would not make this upstream pipeline run.

The Microkit contract confirms the distinction: its channels provide
protected procedure calls and binary notifications between two declared PDs;
notifications can wake a peer for shared-memory work, while protected calls
are synchronous and must be bounded. The manual also says Microkit itself
provides no timer or sleep API. Nexatrode's existing timer PD is therefore the
right source for wakeups, but it does not create a second in-process worker
thread. See the [Microkit User Manual, channels and notifications](https://docs.sel4.systems/projects/microkit/manual/latest/#channels)
and [timer model](https://docs.sel4.systems/projects/microkit/manual/latest/#interrupts).

The practical integration sequence is now explicit: first choose and implement
the Nexatrode execution model for upstream render/paint jobs; then attach its
compositor presentation to the existing browser frame service; then provide
the message transport semantics needed by remaining service callers. A
single-PD worker pool would need a real same-address-space thread/runtime
implementation, while moving jobs into separate PDs would require a new
shared-state protocol because upstream passes closures and object references,
not serialized job descriptions. This choice must be made at the Ladybird
platform boundary rather than hidden behind socket-shaped APIs.

The existing browser graph is still useful: browser PD ↔ HTTPS worker,
browser PD ↔ compositor/frame, and browser PD ↔ timer/clock are declared
services. A credible first full-upstream path can build on those services, but
the current prototype does not yet supply upstream's stage-worker execution
contract. Image decoder and font service calls must also follow the declared
channel model before a full upstream browser can claim those capabilities.
Until those callers and their runtime behavior are connected, the upstream
target build remains incomplete.

## Target codec profile advances to Rayon

The target-only `fdeflate` adaptation is now staged and reproducible. Its
`nexatrode` feature uses the nightly allocation-backed I/O traits, imports its
`alloc` collections explicitly, and leaves the host feature path unchanged. The
staging script accepts both the older and current LibWeb/LibGfx target feature
edges, and verifies that the current profile propagates the PNG feature instead
of silently adding a duplicate dependency edge.

The isolated review stage now has a small no-std sequential Rayon adapter. It
retains the upstream layout call shapes for parallel iteration, thread-pool
installation, and scoped jobs, but runs every closure immediately on the caller
in program order and reports one thread. The upstream host source and product
build inputs are not modified by this staging adapter.

Evidence for the adapter itself: its crate compiles for
`aarch64-sel4-microkit.json` using the pinned nightly toolchain and
`-Zbuild-std=core,alloc,compiler_builtins`. That is only an isolated crate
compile; the full LibWeb dependency graph has not yet reached the adapter. Its
latest target build stops in upstream `libipc_rust`, `libhttp_rust`, `flate2`,
`indexmap`, and `libtextcodec_rust` before compiling `libweb_rust`. These crates
currently select host `std` APIs or host-oriented feature defaults. The earlier
`crossbeam-utils` diagnostic is not evidence of the present blocker after the
staged dependency graph changed. The browser target remains unlinked and
unrunnable.

This adapter also does not implement upstream `StageThread`: render and paint
closures, job lifetime/ordering, event-loop wakeups, and worker-affine state
still need a real Microkit-compatible execution model. Next, the dependency
graph needs target profiles for its actual upstream crates, starting with the
no-std surface required by LibWebCommon and LibIPC, and the allocation-only
`flate2` backend. These must preserve Ladybird's message and data semantics;
they cannot be replaced by generic success shims.

## LibHTTP Web-platform header profile

The `LibWebCommon` Fetch/MIME path imports upstream `HeaderListView`, `Header`,
and the HTTP token/parser helpers. It does not need LibHTTP's cookie jar,
proxy, cache, HSTS, or host-port service modules for this path. I staged a
`nexatrode` feature that keeps the upstream header, header-list, and HTTP
parsing implementation while excluding those host service modules. The target
profile uses `alloc` and single-mutator `Rc`/`OnceCell` aliases; the ordinary
host profile remains on `std` and `Arc`/`OnceLock`.

Evidence: a fresh staged copy passed `cargo check --release` for
`aarch64-nexatrode.json` with `--no-default-features --features nexatrode`.
The repeatable stage is
[`stage_libhttp_nostd.py`](../experiments/ladybird-native-dom/stage_libhttp_nostd.py).
This proves the upstream header and MIME-facing parser types compile in this
target profile; it does not prove HTTP networking, full `LibWebCommon`, or
browser linking. The complete LibWeb graph still fails in LibIPC and other
host-oriented dependencies. In particular, this LibHTTP profile does not
solve the thread-based IPC transport or its OS-handle ownership model.

## More upstream dependencies in the full LibWeb target check

The full `libweb_rust` target check now gets past three more upstream library
boundaries using target-only features in the disposable full-web stage:

- `libgc_api` keeps upstream tracing and cell APIs. Its `nexatrode` profile
  uses `alloc` and the bounded target prelude; it compiled for
  `aarch64-sel4-microkit`.
- `libxml_rust` keeps upstream XML parsing. Its target profile disables the
  host demangler and panic hook, uses the target's `getrandom` custom backend
  to retain an unpredictable seed for adversarial XML-name hashing, and
  compiled for `aarch64-sel4-microkit`.
- `libunicode_rust` keeps upstream character/property and calendar code with
  ICU4X compiled data. It compiled for `aarch64-sel4-microkit` without enabling
  ICU's host `std` profile.

The repeatable stage scripts are
[`stage_libgc_api_nostd.py`](../experiments/ladybird-native-dom/stage_libgc_api_nostd.py),
[`stage_libxml_nostd.py`](../experiments/ladybird-native-dom/stage_libxml_nostd.py),
and
[`stage_libunicode_nostd.py`](../experiments/ladybird-native-dom/stage_libunicode_nostd.py).
The checks used nightly `-Zbuild-std=core,alloc,compiler_builtins` for the
Microkit target. These are library compile checks, not parser behavior or
browser runtime tests. The aggregate `libweb_rust` check still stops in
upstream LibIPC: its production connection/transport path requires host
synchronization, I/O threads, and Unix/Mach/Windows handle types, none of which
the native target declares. The separate typed-wire Microkit probe remains
useful evidence but is not wired into production `FfiConnection`.

## LibIPC typed Microkit adapter probe

LibIPC's typed `wire.rs` format is separable from its host transport. The
repeatable stage at
[`stage_libipc_wire_nostd.py`](../experiments/ladybird-native-dom/stage_libipc_wire_nostd.py)
keeps upstream `wire.rs` and its derive macros, and compiles a typed
`MicrokitConnection` wrapper against the bounded-call transport. The wrapper
encodes upstream `SyncMessage` values, rejects nonempty attachment lists,
performs one Microkit call, and validates the response endpoint/message header
and complete payload decoding. It does not replace Ladybird's production
`CppConnection` yet.

The stage uses a small `u16` attachment-slot type only to satisfy upstream
wire codec type signatures. It is not an OS capability, shared-memory mapping,
or ownership transfer. Upstream `wire::File` is represented by that slot in
the codec probe, and `MicrokitConnection` rejects messages carrying it. A
target `cargo check --release` passed for `aarch64-sel4-microkit`, including
the wrapper and the real runtime-adapter dependency. This proves typed
serialization and compile-time transport integration. The paired fixture at
[`experiments/ladybird-native-ipc`](../experiments/ladybird-native-ipc/README.md)
now builds two separate Microkit protection domains, maps the same shared call
region into both, and boots them in local QEMU. The typed request/reply
completes, an oversize request is rejected before transport, and a request
with an attachment is rejected. The fixture also compiles a bounded typed async
poster: upstream `AsyncMessage` values are encoded with the same 16 KiB and
zero-attachment policy, queued into four fixed shared slots, and delivered
through a Microkit notification. The paired fixture verifies mailbox
backpressure, oversize rejection, slot reuse after a short output buffer, and
a typed async request/response round trip whose response carries the original
request ID. The local adapter stores bounded response callbacks, runs them
when the owning event loop dispatches a matching response, sends upstream's
cancellation control header, and drops late replies for canceled IDs. The
fixture checks that behavior and delivery of the cancellation notice. Peer-side
cancellation callback lifetime, cross-thread posting, and production
`FfiConnection` semantics remain unimplemented.

The adapter now asks the staged upstream encoder to enforce the 16 KiB byte
bound and zero-attachment policy while encoding. This avoids allocating an
oversized message and rejecting it only after serialization. Optimized numeric
and UTF-16 vector paths also go through the same bounded append operation. The
adapter maps size overflow to the transport's `RequestTooLarge` result and
attachment attempts to `AttachmentsUnsupported`. Target compilation and the
paired QEMU fixture cover the updated synchronous boundary and the distinct
async request/reply and cancellation mailboxes. Malformed peer handling and
recovery after a peer crash remain unimplemented.

## Microkit bounded call primitive

The runtime adapter now has a target-compiled [bounded IPC module](../experiments/ladybird-native-dom/runtime-adapter/src/bounded_ipc.rs)
for a single statically declared Microkit peer. It uses a shared region,
sequence-checked protected calls, and fixed 16 KiB request and response
buffers. The client copies replies only after an acquire check and clears both
shared payload buffers after the call. Calls carry bytes only: there is no
attachment count, generic handle transfer, or dynamically selected peer.

The full `runtime-adapter` crate passed the AArch64 Microkit target check using
the existing `qemu_virt_aarch64_el1/smp-debug` SDK headers. The paired IPC
fixture maps `SharedCall` and request/reply `SharedAsyncMailbox` regions into
two Microkit protection domains and completes a typed protected call plus
correlated async callback and cancellation handling in local QEMU. It still is not connected to
Ladybird's production `FfiConnection`/`ThreadSafeMessagePoster`; malformed
sequence handling, peer-side async cancellation/callback lifetime, and recovery after
peer failure remain to be exercised before using it as the browser's LibIPC
adapter.

## Current upstream LibIPC package profile

The isolated fullweb staging script
[`stage_libipc_microkit_profile.py`](../experiments/ladybird-native-dom/stage_libipc_microkit_profile.py)
now stages the complete upstream LibIPC Rust package against that bounded
Microkit adapter. It keeps upstream's typed `wire.rs` codec and derives,
selects the explicit Microkit sync/async modules, and compiles for
`aarch64-sel4-microkit`. A target `cargo check -p libipc_rust --features
libipc_rust/nexatrode` passes. The staged profile rejects attachments and
does not claim production C++ `FfiConnection`, cross-thread posters, or full
service routing.

The target profile now supplies that stack contract through the runtime
adapter: it derives the bottom of the fixed 1 MiB Ladybird PD stack from
`seL4_UserVSpaceTop`, the IPC page, and Microkit's guard page. The stage script
checks that both desktop and mobile browser builders still configure a 1 MiB
stack. This lets upstream regex compilation retain its existing 64 KiB
headroom guard; no always-safe or unlimited-stack stub is used.

With the stack contract in place, the broader `libweb_rust` check proceeds
into `LibGfx`, `LibAudio`, and `LibImageDecoderClient`. It currently fails
there because those production crates still depend on host `std` and the
host LibIPC `Connection`/`Transport` APIs. These are real platform-service
boundaries for font discovery, image decoding, and audio. The current
`libweb_rust` check log is
`build/ladybird-fullweb-review/microkit-libweb-check.log`.

### LibRegex target profile

The isolated fullweb stage now has a repeatable
[`stage_libregex_nostd.py`](../experiments/ladybird-native-dom/stage_libregex_nostd.py)
profile for upstream LibRegex. It keeps Ladybird's regex compiler, VM, stack
headroom check and Unicode dependency, while selecting the memory-only target
facade and Microkit stack-bound hook. Host Rust demangling and panic-hook
registration stay out of this `no_std` crate; the owning protection domain
uses its target `panic=abort` policy. The profile compiles the upstream
`libregex_rust` crate and its compiler for `aarch64-sel4-microkit`.
`cargo build --release` produced the target rlib at
`build/ladybird-fullweb-review/port/target/aarch64-sel4-microkit/release/liblibregex_rust.rlib`
(372 KiB; SHA-256 `7a6ab1135b2f88c1be940ab541754102200b3587afb229e55733778ceaa03097`).
This is code-generation evidence beyond `cargo check`; it is not linked into a
Microkit component.

This is compile evidence for the current single-mutator Microkit domain, not
proof that the newer upstream LibWeb thread stages can run. The facade's
thread-local cache is only valid while that domain remains single-threaded;
the upstream `StageThread` execution model still needs a real Microkit
scheduler/serialization adapter before LibRegex can be enabled in a complete
browser runtime. The isolated target check is recorded in
`build/ladybird-fullweb-review/libregex-target.log`. After staging LibRegex,
the aggregate LibWeb target check advances into `LibGfx`, `LibAudio`, and
`LibImageDecoderClient`, where host `std`, C++ transport and generated IPC
interfaces are still missing; its current log is
`build/ladybird-fullweb-review/libweb-target-current.log`.

### Rendering service boundary audit

The first browser-side image dependency is not just a decoder function.
`LibWeb/Rust/src/image_decoder.rs` owns the `LibImageDecoderClient` protocol:
it sends encoded input through `AnonymousBuffer`, schedules async decode
responses on the owning event loop, cancels in-flight calls, and retains
decoded frames. `LibGfx/Rust/src/image_frame.rs` then calls C++ frame
retention/receive functions and `libipc_rust::cpp_connection` attachment
encoding. The Microkit profile has neither that C++ connection nor transferable
attachments. To preserve the isolation of parsing untrusted images, the
platform path needs a bounded decoder protection domain and an explicit
shared-memory slot/ownership protocol, followed by a target implementation of
the frame handle boundary. A fixed-capacity shared slot primitive now exists
in the runtime adapter, with bounded encoded/RGBA storage, request IDs,
cancellation, frame validation, and scrubbing on release. The image experiment
now declares a lower-priority decoder PD, maps the slot into that domain, and
links the caller-buffer PNG/JPEG codec there. The standalone service ELF links
against the pinned Microkit SDK, and the runtime-adapter slot passes a target
`cargo check`. The native image adapter now submits bounded PNG/JPEG requests
to that decoder protection domain, polls and cancels them from the browser
event loop, validates returned frames, and clears transfer buffers. The shared
`ladybird-native-sites` desktop and mobile link commands include this client,
and the image-stage verification record reports two disposable cold boots.
This is a working NexatrodeOS-specific isolation path, not the upstream
`LibImageDecoderClient` protocol: upstream still expects `AnonymousBuffer`,
`libipc_rust::cpp_connection` attachment encoding, and its own decoded-frame
retention boundary. Those upstream client/frame interfaces remain unported,
and existing test evidence does not establish general production safety or
full image-format coverage. The next integration step is to converge the
platform adapter with Ladybird's upstream ownership and async contracts
without dropping the bounded decoder protection-domain boundary.

Text rendering is another production dependency: LibGfx owns font handles,
font database/cache behavior, shaping, and glyph paths consumed by LibWeb's
layout. The desktop OS must provide a font source and the target must retain
Ladybird's shaping/layout API. Audio and media add separate host IPC and
`std` assumptions; they can be implemented after the page-rendering path, but
must be treated as unsupported features until then rather than silently
reported as ported.
