# Native DOM and WebIDL migration: first increment

This starts the transition from the HTML parser test tree to Ladybird's native
object/binding infrastructure on ARM64 seL4/Microkit. It does **not** complete the
replacement with `Web::DOM::Document`, and is not a rendered Ladybird browser.

The upstream source revision is
`162412c81a44f37b9aa5686a431c1c5b0f9dd31c`, read using `git archive` from
`~/github/ladybird`. Uncommitted changes in that checkout are not build inputs.
All staging and generated files live in `build/ladybird-native-dom`.
See [`docs/ladybird-upstream-update.md`](../../docs/ladybird-upstream-update.md)
for the port's update and compatibility-review procedure.
To inspect a local upstream ref before changing the pin, run
`python3 experiments/ladybird-native-dom/upstream_delta.py --source ~/github/ladybird --target origin/master`.
It is read-only and does not fetch or update the source checkout.

## What runs natively

- The real Rust LibWeb HTML tokenizer/tree builder and real LibJS engine from the
  previous verified experiment.
- Upstream `Bindings::PlatformObject`, `Intrinsics`, `HostDefined`,
  `InterfacePrototypeObject`, `InterfaceConstructor`, WebIDL conversions and
  tracing code.
- Upstream `Web::DOM::NodeList` and `StaticNodeList`, tested as an **empty** native
  collection with indexed access, `item()`, iteration, length and brand checks.
- Fresh generated bindings from the matching upstream `BindingsGenerator`, built
  separately for the host. All 653 upstream IDL inputs plus two explicitly named
  experimental interfaces are generated; only three interfaces are linked.
- `ExperimentalNode` and `ExperimentalDocument` wrappers derived from the real
  `PlatformObject`. Their accessors, argument conversion, required-argument
  checks, constructors and prototype inheritance are generated from WebIDL.
  These replace the earlier hand-written JavaScript property closures.

The parser still writes bounded experimental backing records. It does not yet
create upstream `Web::DOM::Node`, `Element` or `Document` objects. The custom
interfaces have distinct names to keep that distinction observable in JavaScript.
The real `Node.cpp` compiles for the native target, but is **not linked or executed**
in this fixture. Full upstream Node/Document bindings are generated, not exposed.

The node identity cache remains rooted across GC. Its epoch checks reject reads,
writes and insertion using objects from a previous parse. Quotas remain 512 node
records, 64 attributes per element, 64 KiB input/cumulative string bytes and 16
parser driver turns. Detached records remain until the next parse; this is not
the final DOM ownership model. VM/realm lifetime remains the process lifetime,
as in the prerequisite LibJS profile; full VM teardown is not claimed.

## Explicit platform boundary

The sole `PlatformObject` adaptation replaces the Window named-property exposure
operation with a diagnostic and fail-stop. It is unsupported without a browsing
context. Indexed `NodeList` operations retain their upstream implementation.
The profile selects whole upstream-generated intrinsic specializations; it does
not synthesize vtables or provide success stubs. Linker errors remain fatal.

The 502 shared AK/LibJS/GC/Unicode/Regex headers are checked byte-for-byte against
the borrowed native VM build before compiling. The previous VM's documented
Unicode-only/fail-stop limitations still apply. No new guest POSIX runtime,
networking, storage, threads or general browser services are provided here.

`Document` currently constructs a Page-backed style computer, font computer,
font-face set, editing host, stylesheet and cursor timer, and registers with the
HTML event loop. Its compile boundary also reaches socket and synchronization
headers. The native compile profile now gives `Document.cpp`, `Element.cpp`,
`EventTarget.cpp`, `Node.cpp` and `PlatformObject.cpp` the real pinned upstream
definitions while keeping LibIPC transport opaque and using a checked
single-mutator `RWLock`. This does not implement `MessagePort` transport or
inter-thread locking: those remain explicit porting work, not reasons to add a
general POSIX layer. `Document.cpp` is compile-only and is not yet linked or
executed. The next step is native message delivery and a real headless
Page/PageClient boundary, followed by actual Document/Element creation and
substitution of the parser callbacks. Using fake constructors would conceal
that work.

## Build

Prerequisites are the verified stages `build/ladybird-native`,
`build/ladybird-native-vm`, `build/ladybird-native-web`, their recorded LLVM/Rust/
ICU/libc/SDK inputs, and the host's Ladybird vcpkg dependencies. The source build
does not read regular-VM installation metadata, saved disks or embedded keys.

```sh
python3 experiments/ladybird-native-dom/prepare.py
python3 experiments/ladybird-native-dom/host_tools.py
python3 experiments/ladybird-native-dom/generate.py
python3 experiments/ladybird-native-dom/platform_adapter_test.py
python3 experiments/ladybird-native-dom/build.py
python3 experiments/ladybird-native-dom/compose.py
python3 tests/ladybird_dom_utm.py --template build/ladybird-native-web/config-positive.plist
```

Host CMake requires a public suffix list even for its tools-only configuration.
`host_tools.py` requires the already obtained public input at
`build/ladybird-native-dom/caches/PublicSuffix/public_suffix_list.dat` with SHA-256
`92bb44fa2f00c134a669a60afaaace0ba2a60910e961192674baee810a3dd464`.
Network downloads are disabled on reproducible rebuilds. This host-tool input is
not linked into the guest. The host generator is built from pinned source; stale
headers or an older generator in the user's Ladybird build are not reused.

`compile.py DOM/Node.cpp` checks the actual upstream Node compilation boundary;
it does not claim a runnable Document. `compile.py DOM/Document.cpp` still fails
at the unported platform dependency boundary described above.

For negative fixtures, rebuild and compose with `build.py --denial-test` (SVG),
or `build.py --named-property-denial-test`, then use the same UTM runner. Restore
the normal profile afterward. Negative fixtures must fault after the expected
denial marker and must never print the success marker.

## Verification and isolation

The UTM runner validates every fingerprint and the exact Microkit system before
starting a fresh four-vCPU HVF VM. The fixture has no guest disk, network, USB
sharing, clipboard sharing, shared directory, device/driver authority or storage
channel. It has a 32 MiB general heap, 32 MiB GC arena and 8 MiB VM mapping arena.
Only fresh disposable fixture UUIDs are stopped and deleted.

The tests execute inline script while parsing, then independently inspect the
mutated native backing records. They cover entities/Unicode, malformed HTML
repair, implied elements, table foster parenting, template isolation, wrapper
identity through GC and eight reset/GC rounds. New checks cover generated
prototypes, inherited getters, constructor/receiver/argument brand validation,
required arguments, conversion exceptions, stale setters/child handles and real
upstream NodeList behavior through GC.

Results and artifact hashes are recorded in
`docs/ladybird-native-dom-verification.json`. Saved wallet/chats, regular UTM VMs
and the Pixel/Wi-Fi checkout are outside this experiment.
