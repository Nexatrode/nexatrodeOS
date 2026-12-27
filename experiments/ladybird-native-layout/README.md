# Native upstream block and inline layout

Pinned Ladybird: `162412c81a44f37b9aa5686a431c1c5b0f9dd31c`.

This headless ARM64 experiment extends the verified native HTML/CSS stage with
genuine upstream HTML cells, a local browsing context and traversable viewport,
OpenType shaping, and upstream block/inline layout. It does not paint a page yet.
It requires neither a Linux VM nor a POSIX browser runtime.

## Verified in disposable UTM

Three 4-vCPU accelerated cold boots passed all 27 checks each. These include the
preceding 19 HTML/CSS checks, actual HTMLDiv/Paragraph/Span/Heading cells, native
glyph runs, viewport attachment, block positions and inline wrapping, resizing,
event-turn relayout after a JavaScript class change, and six alternating text
replacements with layout and garbage collection. The JavaScript class-change
test also clears DOM/style dirty flags before the event-loop flush; the changed
DOM version alone must trigger recomputation and update inherited color, font
size and descendant width.

At a 320-pixel viewport, the first block measured 320 × 40, the second started
at y=40, and the paragraph occupied three lines (54.02 CSS pixels high).
Widening to 800 pixels reduced the paragraph's line count and height. JavaScript
then narrowed it to 180 pixels and caused automatic relayout at task completion.

A separate cold boot passed the positive checks before explicitly denying
`display:flex`, with an expected abort and no success marker. All test VMs were
deleted. Three Rust tests with `--locked --offline` cover ligatures, combining characters,
UTF-16 glyph clusters, grapheme/line boundaries, malformed input and buffer bounds.
Twelve host contracts cover provenance, interface ABI, lifetimes, authority and
strict linking. No unresolved strong imports are permitted.

The fixtures have no disks, network devices, shares or USB access. The regular
VM, saved wallet/chats, Pixel Wi-Fi work and preceding tested stages are untouched.

The native `Navigable` profile now also carries upstream session-history entry
accessors, active-document bookkeeping, child-navigable enumeration, ongoing-
navigation state, and compositor/async-scroll cleanup. These additions compile
into the zero-undefined strict link and the updated diskless image passed three
positive UTM cold boots. The boots exercise the existing viewport/layout suite;
they do not yet exercise HTTP Back/Forward traversal.

An opt-in `--paintable-tree-candidate` now commits upstream paintables and
records upstream DisplayLists after layout, resize, and JavaScript relayout.
Three disposable UTM cold boots passed; each produced a bounded, nonzero
DisplayList command count (11–19 commands in the recorded fixture runs). The
candidate preserves shaped glyph commands but deliberately does not create
Skia text blobs, rasterize the list, submit a surface, or present pixels. It is
a rendering-boundary experiment, not yet a visible native Ladybird page.

## Native integration boundaries

- Actual `Layout::TreeBuilder`, `BlockFormattingContext`, `InlineFormattingContext`,
  `LineBuilder`, line boxes and layout state calculate geometry. Numeric snapshots
  are read from their used values. No substitute layout engine supplies positions.
- Embedded Roboto and Source Code Pro proportional and monospace faces (regular,
  bold, italic and bold italic) are shaped with pinned rustybuzz. The fixed-width
  faces are checked for equal ASCII advances at startup. Upstream ASCII
  break fast paths remain unchanged; native Unicode grapheme/line adapters use
  pinned unicode-segmentation and unicode-linebreak, returning UTF-16 offsets.
- Pointer, keyboard, paste and scroll DOM event dispatch remain upstream and are
  fed by Nexatrode's native input path. The upstream SDL gamepad polling entry
  point is an explicit no-op because this profile provides no gamepad service;
  no SDL runtime or device access is linked.
- Genuine Document, HTMLElement and context cells retain their real fields and
  tracing. Three public nonvirtual native entry points are added without changing
  class fields or interface enum ABI. The local context has no Window/WindowProxy,
  navigation service or serialized History API state.
- The native host supplies a small UA sheet, one author sheet, and upstream decimal
  and disc builtins. Whole-tree style and layout reconstruction is deliberately
  conservative. Script execution comes from the trusted fixture driver.
- The default geometry profile stops before `LayoutState::commit`; the opt-in
  candidate creates upstream paintables and records commands, then stops before
  rasterization, surface submission and presentation. Original graphics
  implementation structs and cleanup paths are retained; Skia text-blob caches
  remain empty. No fake vtables, fabricated graphics objects,
  success-returning platform stubs or linker-error-generated imports are used.
- The inherited fail-closed VM policy is copied locally; exactly two Unicode
  granularity helpers now provided by upstream Segmenter replace their old denial
  entries. The original VM fixture is unchanged.

## Scope and limits

Layout admits html/head/body, div, p, span and headings. Inert title/script/style
cells do not start resource loading. Block/inline flow is supported; flex, grid,
tables, lists, SVG, controls, pseudo content, image resources, accessibility and
painting are unavailable. Basic parser tests for tables precede layout mode and
do not claim table layout support. Unsupported display kinds fail explicitly.

The inherited author property subset remains color, background-color, font-family,
font-size, width, height, display and physical margin longhands. CSSOM mutation,
inline style attributes and `getComputedStyle` are not exposed. No animations,
transitions, text-transform, external CSS/font fetching or full UA stylesheet is
provided. Host font discovery and arbitrary-family fallback remain unavailable;
the native profile embeds the two bounded families documented above. Dictionary-
based segmentation and general Intl.Segmenter are outside this milestone; Unicode
adapters admit line and grapheme granularity, and UTF-32 iteration is unavailable.

Bounds: author CSS 16 KiB/64 rules; UA CSS 4 KiB/32 rules; 512 styled elements;
2048 layout nodes; 4096 UTF-16 units per shaping/segmentation operation; 16384
output glyphs. These are not a complete hostile-page execution/allocation budget.
The fixture retains its VM/realm for process lifetime and does not claim teardown,
a browser process sandbox, networking or persistent storage.

## Reproduce

Run from the repository root, with the preceding fingerprint-verified native CSS,
Document, VM and parser stages available. Only this experiment's ignored build
directory is written. The preparation script validates the preceding manifests.

```sh
python3 experiments/ladybird-native-layout/prepare_all.py
python3 experiments/ladybird-native-layout/rust_build.py
python3 experiments/ladybird-native-layout/build.py
python3 experiments/ladybird-native-layout/compose.py
python3 experiments/ladybird-native-layout/verify.py
python3 experiments/ladybird-native-layout/utm.py --template build/ladybird-native-web/config-positive.plist
```

Use `build.py --deny-layout-display`, compose and run the same harness for the
negative test, then rebuild/compose without that flag to restore the normal image.
The harness only creates and deletes its new disposable UUID.

For standalone Rust checks:

```sh
NATIVE_TEST_FONT="$PWD/experiments/slint-notes/assets/fonts/Roboto-Regular.ttf" \
  cargo +nightly-2026-09-25 test --offline --locked \
  --manifest-path experiments/ladybird-native-layout/shaping/Cargo.toml \
  --target-dir build/ladybird-native-layout/shaping-host-target
```

Generated fingerprints, serial traces and dependency license notices are in
`build/ladybird-native-layout/`. The small tracked verification record is
`docs/ladybird-native-layout-verification.json`. The next visible milestone is
painting these real layout results into a native surface.
