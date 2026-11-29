# First visible native Ladybird page

This disposable ARM64 experiment takes the verified native layout milestone to
pixels. The local fixture uses real HTML/DOM, upstream CSS computation,
TreeBuilder, block/inline formatting, line fragments and rustybuzz-shaped glyph
IDs. A small NexatrodeOS painter renders box fills, solid borders and shaped text
using the embedded Roboto font and pinned stb_truetype rasterizer. It displays a
1600 × 1000 surface at 2× density, with native window decoration outside the page.

This is a native painting adapter over real upstream layout, not the complete
upstream LibWeb paintable/display-list/Skia pipeline. No fabricated vtables or
replacement layout engine are supplied. It does not use NetSurf to render the
page, a Linux guest, host browser, remote screenshot or host text rendering.

## Boundaries

The browser protection domain receives its existing private heap, GC pool and
stack, plus one bounded writable frame and one presentation endpoint. A separate
native broker owns VirtIO-GPU MMIO and DMA. Its mapping of the browser frame is
read-only. It checks dimensions, stride, even/stable revision, opcode and message
length before copying pixels to its own backing memory and submitting fenced 2D
transfer/flush requests. Completion IDs, lengths, fences, status and deadlines are
checked. A compromised browser could draw arbitrary pixels in its own surface;
this fixture is not a complete hostile-web-content sandbox.

The VM has no disks, network, USB devices, directory shares or clipboard sharing.
No regular VM, saved wallet/chats or Pixel Wi-Fi inputs are used. The pinned
tested layout stage and all its object/header inputs remain unchanged. Only three
C++ units are replaced: the probe adds the demo, LayoutHost captures used values
while they are alive, and CSSParser admits physical padding and border longhands.
All other upstream layout/binding objects are borrowed with fingerprint checks.

## Validation

`utm.py` captures actual QMP scanout pixels for six phases: initial page, narrow
viewport, restored viewport, JavaScript DOM/style mutation, clipped scrolling,
and scroll restoration after GC. Both guest-frame hashes and scanout hashes must
restore exactly. Pixels outside the page must remain unchanged during scroll.
CSS fill/border colors and antialiased text must be present. All 26 preceding
HTML/CSS/layout checks run first. Five malformed frame requests must be rejected:
unpublished, odd revision, invalid width, wrong opcode and wrong message length.

The harness normally performs two cold boots and deletes only its fresh disposable
UUID. `--keep-running` retains that one diskless fixture after a successful test.
Four host contracts check exact authority (including rejected extensions), real
layout capture, untouched tested inputs and absence of unresolved strong imports.
Serial logs, PNG/PPM captures, manifests and license notices stay in the ignored
`build/ladybird-native-paint` directory.

## Reproduce

With the tested native-layout and earlier VM/CSS stages available:

```sh
python3 experiments/ladybird-native-paint/prepare.py
python3 experiments/ladybird-native-paint/build.py
python3 experiments/ladybird-native-paint/compose.py
python3 experiments/ladybird-native-paint/verify.py
python3 experiments/ladybird-native-paint/utm.py --template build/ladybird-native-web/config-positive.plist
```

The stb_truetype header is copied from the existing public NetSurf dependency
cache only after checking its fixed SHA-256. Its dual-license notice accompanies
the existing Ladybird, font and Rust dependency notices. None of the NetSurf
application or rasterizer code is linked.

## Limits

This first page is local and driven by trusted fixture code. Scrolling, viewport
resize and JavaScript changes are programmatic tests; keyboard/mouse input,
links, forms, images, HTTPS, automatic UTM window resizing, OS-shell integration
and general browser navigation are not connected yet. The window decoration is
drawn by the native host, rather than managed by the desktop compositor.

Painting supports the tested horizontal block/inline text, flat colors and solid
physical borders. It lacks full stacking, positioned layers, transforms, rounded
corners, shadows, opacity groups, text decorations, writing modes and general
Unicode/font fallback. The inherited layout exclusions (flex/grid/tables/lists,
controls/SVG/generated content) remain. The painter copies at most 32768 commands
and fewer than 16384 glyphs per capture; a 256-entry bounded glyph cache rasterizes
only the pinned font at 4–96 CSS pixels. Full surface rendering/transfer is used;
this is not a GPU-rasterization or performance milestone.
