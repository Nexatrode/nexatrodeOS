# Native LibWeb HTML parser integration experiment

This first LibWeb milestone runs its **real upstream Rust HTML tokenizer and
tree-construction algorithms**, connected to a bounded experimental C++ tree
host and small native LibJS bindings on ARM64 seL4/Microkit.

**The host is not upstream `Web::DOM`.** This does not port Ladybird's C++ DOM
classes, generated WebIDL bindings, Window/Page integration, CSS, layout,
rendering, networking or browser UI. The purpose is to establish and test the
HTML parser's callback boundary and actual inline-script pause/resume behavior.
The experimental tree API must not be presented as DOM/browser conformance.

## What runs

Ladybird remains pinned to commit
`162412c81a44f37b9aa5686a431c1c5b0f9dd31c`. Preparation copies only the verified
public source/compatibility snapshot from the preceding
[native LibJS/Unicode experiment](../ladybird-native/VM.md) into a separate
ignored build stage. It never copies the edited Ladybird working tree.

The HTML crate receives the same memory-only `core`/`alloc` source compatibility
used by LibJS. No HTML tokenization or tree-construction algorithms are changed.
Its own upstream host build script generates entity and interned-name tables
and its C-compatible header. A source test removes the explicit compatibility
imports and verifies all seven Rust source files against the pinned snapshot.
The dependency lockfile is retained in `web-Cargo.lock`.

The fixture reuses the verified native LibJS, collector, ICU and Microkit
runtime objects. It builds a new Rust archive containing the actual HTML parser
and LibJS, and checks that the three existing JS/Unicode/Regex FFI headers are
byte-identical before linking the borrowed C++ objects. Unknown imports remain
fatal; no fake `Web::DOM` implementations are supplied to make a link succeed.

The C++ host implements the HTML parser's tree callbacks with document,
element, text, comment, doctype and template-fragment records. Parser node
handles are checked integer IDs, not raw pointers. The test JS surface exposes
`document.getElementById`, `document.createElement`, `document.body`, node
`textContent`, `id` and `appendChild`. It uses real LibJS native accessors and
functions that read or mutate the underlying C++ records. These are bound test
operations, not generated WebIDL methods or complete DOM semantics.

On a parser-blocking inline script, the upstream parser returns control to the
host. The host collects garbage, runs the actual script through LibJS, and
resumes the parser. Native assertions independently inspect the changed text
and appended node afterward.

## Bounds and authority

- One protection domain; no IPC channels, IRQs, storage or network drivers.
- A 32 MiB general heap, 32 MiB GC pool, 8 MiB VM mapping and 1 MiB Microkit
  stack, using the existing bounded native runtime and read-only ICU image.
- At most 512 tree records, 64 attributes per element, a 64 KiB input and
  cumulative string-byte budget, and 16 parser-driver turns per document.
- Wrapper identity is cached with explicit GC roots. Resetting the active
  tree clears the cache and increments its generation; old wrapper operations
  reject access before looking up a reused node ID. Forged objects are rejected
  by identity rather than trusting an accessible numeric property.
- Non-HTML namespaces, external scripts, custom-element names and unsupported
  shadow-root creation stop explicitly. Declarative shadow roots are disabled.
- The UTM runner creates fresh diskless four-vCPU HVF fixtures, with networking,
  USB sharing, clipboard and directory sharing disabled. It deletes only its
  own stopped fixture. No saved wallet/chat disk or installation is an input.

Only fixed trusted fixture scripts are exercised. Script CPU limits, origin
isolation, full DOM lifecycle/teardown, app locking and production browser
sandboxing are not established. Like the preceding VM experiment, the realm
and VM are retained until the disposable process is destroyed.

## Reproduce

First build and verify the native LibJS/Unicode prerequisite. This experiment
validates the base manifest and exact borrowed runtime/object inputs, and all
new output stays under ignored `build/ladybird-native-web`.

```sh
python3 experiments/ladybird-native-web/build.py --prepare
python3 experiments/ladybird-native-web/audit.py
python3 experiments/ladybird-native-web/compose.py
python3 tests/ladybird_web_contract_test.py
python3 tests/ladybird_web_utm.py \
  --template /path/to/public/utm-accelerated/template.plist

# Intentional rejection of an unported namespace in another disposable fixture:
python3 experiments/ladybird-native-web/build.py --denial-test
python3 experiments/ladybird-native-web/compose.py
python3 tests/ladybird_web_utm.py \
  --template /path/to/public/utm-accelerated/template.plist
```

The positive guest checks entity-decoded Unicode text; a real inline script
changing a heading and appending a paragraph; wrapper identity across GC;
forged-node rejection; absent file/network APIs; implied elements and malformed
formatting repair; stale-wrapper rejection after reset; table foster parenting
and implied `tbody`; isolated template contents; and eight parser-reset/GC
rounds. The negative guest runs those checks then must stop on SVG admission,
without printing normal success. Three positive cold boots and one negative
boot are required by the runner.

`build.json` binds the fixture to its sources, Rust snapshot, generated ABI,
borrowed objects/runtime, commands, licenses and exact image hashes. Test traces
and fixture-cleanup results stay in the build stage. The summary record is
`docs/ladybird-native-web-verification.json`.

## The genuine DOM boundary still ahead

The pinned LibWeb build lists 1,199 C++ sources and 25 direct dependency entries.
`audit.py` records the exact source/dependency evidence in `libweb-boundary.json`.
The next substantial step is replacing this test host and its JS surface with
upstream `Web::DOM::Document`/Node/Element, generated WebIDL bindings and the
necessary realm/Page/event-loop integration. Graphics, fonts and Skia are part
of that dependency graph even before a complete browser frontend is available.
