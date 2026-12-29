# Native LibJS parser, VM and garbage collection

This second experiment executes actual JavaScript source in Ladybird's LibJS
on ARM64 seL4/Microkit, without a Linux guest, POSIX runtime or host JavaScript
engine. It extends the separate [cell/GC experiment](README.md). It is a
restricted engine bring-up, **not the Ladybird browser or a conformant complete
JavaScript environment**.

## Implementation

The pinned upstream commit remains
`162412c81a44f37b9aa5686a431c1c5b0f9dd31c`. A pristine Git archive is verified
before a second isolated copy receives the recorded Rust compatibility edits.
The user's edited Ladybird checkout is never built or modified.

The real Rust lexer/parser and bytecode generator use `core` and `alloc` with
a narrow, memory-only source adapter named `std`. The adapter exposes no file,
socket, thread or clock service. Root-crate panics abort; its `catch_unwind`
compatibility entry does not recover from a panic. Two temporary validation
sets are dropped before their borrowed names are moved, to accommodate the
no-std hash-table implementation. Dependencies are locked in `vm-Cargo.lock`.

The real C++ VM, realm, intrinsics and **C++ bytecode interpreter** are compiled.
The optional assembly interpreter and Test262 multi-agent harness are excluded.
Native TomMath and simdjson provide the exercised numeric and JSON operations.
LLVM's hash-pinned RTTI implementation supports the engine's actual casts and
type information; this is not a replacement `dynamic_cast` implementation.
There is no C++ exception unwinding.

One native TLS instance is initialized before Microkit static constructors.
The build checks the ELF TLS size and alignment against that implementation.
The native ICU 78.1 Unicode core now supplies Unicode 17 casing, normalization,
identifier/category/script properties, and the property/case-folding operations
used by the exercised regular expressions. Pinned upstream `LibUnicode/String`,
`Normalize` and `CharacterTypes` implementations use that core. Small conversion
helpers are retained separately from upstream `ICU.cpp` so the unfinished
calendar/formatting layer is not pulled in.

ICU common source, its data archive and Unicode's normalization test data are
SHA-256 pinned in `icu_inputs.json`. The data is linked read-only into the ELF;
file lookup and dynamic loading are disabled. This milestone embeds the full
31.6 MiB ICU data archive; trimming that read-only image is future work. ICU's mutex platform backend is
adapted only for this single-mutator process: lock/unlock state is checked and
recursive locking or reentrant initialization aborts. It offers no thread wait
or claim of multi-thread safety. The Unicode algorithms remain unchanged.

Unported Unicode/Intl functions have an explicit function-only denial catalog
in `vm_unsupported.json`. The linker checks which catalog functions are defined
by the selected native Unicode objects, and emits denial bindings only for the
remainder, recording both lists in `unicode-bindings.json`. Those bindings log
the exact operation and abort, returning no invented result. Every other
unresolved import remains fatal. This includes no substitute LibJS engine
methods, data, vtables, allocator or numeric implementation. Locale-sensitive
APIs, general Intl formatting, Temporal, segmentation and broad regular-expression
conformance remain unfinished.

Wall-clock requests stop explicitly because the upstream caller otherwise
ignores `clock_gettime` failure. Secure randomness is unavailable and returns
an error; this fixture is not suitable for untrusted web scripts, `Math.random`,
or security-sensitive operations. The no-std hash seed is not a CSPRNG.

## Isolation and memory

The system contains one protection domain, serial diagnostics and no channels,
IRQs, storage, network or device driver. The disposable UTM configuration has
no disks, network interfaces, clipboard or shared directory. No vault service,
saved wallet/chat image or personal installation manifest is an input.

The fixture provisions a 32 MiB general heap, a 32 MiB GC pool, an 8 MiB VM
mapping, a 1 MiB Microkit stack, and bounded weak-reference/TLS buffers in BSS.
GC allocators reserve one type-owned 16 KiB block at a time and zero each
block before reuse. Composed browser profiles pass their mapped GC pool size
to the runtime.
They cannot exceed the GC pool. Monotonic time and cooperative sweep timers
are real; multiple mutator threads are not supported. Anonymous mappings are
limited to the weak-page and single VM-mapping profiles. No executable mapping
is offered. File opening and reading return access-denied errors.

The reported GC reservation is **not total process memory**. The VM/context are
deliberately retained until the disposable process is destroyed; upstream also
documents unresolved VM teardown issues. This experiment does not claim the
zero-live-cell VM destruction property verified separately for the cell/GC
harness, or prove that memory is safe against arbitrary malicious scripts.

## Build and test

First build the cell/GC prerequisite as described in `README.md`. The VM builder
also uses the existing public picolibc sysroot, Homebrew LLVM 23.1.6, Rust
`nightly-2026-09-25`, and the Ladybird checkout's public vcpkg headers/dependency
sources, including the pinned ICU common source and data. The initial LLVM RTTI source download is SHA-256 pinned. Cargo builds
offline and locked, so its pinned registry packages must already be cached.
All generated source, objects, binaries, licenses and logs are under ignored
`build/ladybird-native-vm`.

```sh
python3 experiments/ladybird-native/vm_build.py
python3 tests/ladybird_vm_contract_test.py
python3 tests/ladybird_vm_utm.py \
  --template /path/to/public/utm-accelerated/template.plist

# Separate intentional denial run, using disposable data only:
python3 experiments/ladybird-native/vm_build.py --denial-test
python3 tests/ladybird_vm_utm.py \
  --template /path/to/public/utm-accelerated/template.plist
```

The UTM runner verifies the image and input manifest, then creates a fresh,
diskless, four-vCPU HVF fixture. Normal mode performs three cold boots; denial
mode performs one. It saves traces and stops/deletes only its own fixture even
on a test failure. It never opens the regular saved-data VM or a physical Pixel.

Object cache keys include source, flags, compiler and header contents. Linking
uses explicit successful translation-unit lists, avoiding stale object files.
`build.json` records pristine/ported trees, port files, dependency sources,
objects/commands, runtime inputs, notices and exact ELF/system/loader hashes.
Third-party notices accompany the generated artifacts under `licenses/`.

## Verification

The positive guest checks VM/realm creation, TLS, a 1,000-object loop returning
499,500, a Unicode identifier returning 42, BigInt and JSON, syntax/runtime
error recovery, rooted JavaScript-cycle survival and reclamation after release,
and eight rounds of 5,000 loop allocations with completed collection. Unicode
operations are checked again after each of those collections.

The broader suite has 44 fixed JavaScript cases. It covers multilingual casing
(including context-sensitive Greek sigma and expansions), four normalization
forms, supplementary characters, lone surrogates, Unicode regex properties and
case folding, strings, classes, closures, collections, BigInt, JSON, typed
arrays, generators, exceptions and property descriptors. Promise chains,
rejections, async/await and job ordering are tested with GC between enqueueing
and explicitly draining the real LibJS promise-job queue. This does not provide
a browser event loop, timers or worker threads.

The ICU backend also checks all 20,034 rows of Unicode 17's NormalizationTest
matrix: 400,680 normalization relations per boot. An exhaustive scan of
1,114,112 code points hashes lower/upper/simple-fold mappings, general category,
ID_Start and ID_Continue. The guest signature must match a separately compiled
reference using the existing host ICU library. These checks exercise the native
backend; the fixed JavaScript cases separately cover its engine integration.

The negative guest runs those checks, then requests
`new Intl.NumberFormat('en').format(42)`. It must reach a recorded unported
Unicode locale/formatting denial and terminate only the
test protection domain. It must never emit the normal success marker afterward.

The original core-only verification remains in
`docs/ladybird-native-vm-verification.json`; the Unicode milestone is recorded
separately in `docs/ladybird-native-unicode-verification.json`.
The next porting work includes the remaining Intl APIs
and trusted service adapters, followed by broader engine conformance and a
LibWeb/graphics experiment. This result does not establish DOM, HTML/CSS,
browser IPC, networking, GUI or a production browser sandbox.
