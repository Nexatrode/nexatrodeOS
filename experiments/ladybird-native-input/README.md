# Native input and local Ladybird navigation

This isolated experiment adds real VirtIO keyboard/tablet input to the verified
native painting fixture. Its native host provides a focused address field,
Back/Reload controls, wheel and keyboard scrolling, and two packaged local pages.
It retains the 1600 × 1000, 2× native software-painted surface.

## What is upstream and what is native

The links are genuine upstream `HTMLAnchorElement` cells, with original
constructors, initialization, tracing, attribute handling and hyperlink utilities.
An upstream-generated narrowed binding exposes the real `href` getter/setter;
the interface enum ABI and original class header/fields are unchanged. URL parsing
uses the real LibURL Rust integration and upstream ICU IDNA code. Guest checks
exercise a Unicode hostname, malformed host rejection, anchor type and JS `href`.

The host copies link hit rectangles and owned href strings from real layout line
fragments. It mediates clicks and loads only two exact packaged local URLs. The
address field, cursor, history and browser controls are native host UI. They are
not HTML form controls or a replacement DOM. Native input does not yet dispatch
the full upstream MouseEvent/KeyboardEvent/focus/activation path. Calling the
unprovided upstream Window-navigation activation path or Blob URL service fails
explicitly. DOM URL parsing retains its real non-Blob path. Style invalidation
conservatively requests a full native recomputation rather than pretending the
production incremental invalidator is connected.

## Input authority and limits

The existing public VirtIO input driver runs in its own protection domain with
keyboard/tablet IRQs. Two MMIO-relative offsets change for the explicitly
assigned `.30`/`.29` buses; success-only startup prints are suppressed to prevent
interleaved serial markers, while error diagnostics remain. A trusted single-window router
consumes the bounded raw ring, validates records, coalesces positions and routes
focused events through an endpoint. The browser receives no raw input ring,
input DMA, input registers, GPU registers or GPU DMA mapping. As in the earlier
VirtIO fixtures, trusted hardware drivers share the MMIO page range; this is not
an IOMMU or complete hardware-isolation claim.

The browser validates event kind, coordinates, key/button values, modifiers and
message shape. The display broker keeps the prior read-only surface mapping and
frame validation. No disks, network, USB passthrough, clipboard or directory
shares are configured. Saved wallet/chats, the regular VM and Pixel Wi-Fi work
are not used. The tested layout and painting stages remain fingerprint-verified
and unchanged. No typed address text or actual touch coordinates are logged;
the serial log includes fixture page IDs, public layout rectangles and actions.

US-style ASCII address editing is bounded to 127 bytes. Ctrl+L focuses the address;
Ctrl+A selects; Backspace edits; Enter opens one of the packaged pages; Escape
cancels. Back and Alt+Left use a 16-entry bounded local history. Ctrl+R and the
Reload control rebuild the document. Wheel, arrows, Page Up/Down, Home and End
scroll within the calculated content extent. The glyph cache and frame/command
limits remain those of the painting fixture.

## Build and tests

```sh
python3 experiments/ladybird-native-input/prepare.py
python3 experiments/ladybird-native-input/build.py
python3 experiments/ladybird-native-input/compose.py
python3 experiments/ladybird-native-input/verify.py
python3 experiments/ladybird-native-input/utm.py --template build/ladybird-native-web/config-positive.plist
```

The harness creates only a new disposable UUID, with explicit VirtIO keyboard and
tablet devices. It normally runs two cold boots and deletes its fixture;
`--keep-running` retains that one disposable VM after success. It sends real QMP
input events through VirtIO and the driver/router path, rather than directly
calling browser callbacks. It verifies local-link navigation, Back, wheel/key
scrolling, address typing and editing, keyboard/mouse Reload, blocked URL recovery,
Escape, repeated navigation and per-load GC. Original scanout captures and OCR
are retained. OCR uses a separate contrast-normalized image to recognize colored
links; the displayed PNGs are unmodified captures. Page-area pixels must restore
after Back/Home and remain stable after Reload.

Five host contracts cover capability rejection, genuine Anchor fields/lifetimes
and bindings, actual URL/Unicode code, unchanged tested inputs and strict links.
The 26 previous HTML/CSS/layout checks and five malformed-frame rejection checks
run before the interactive fixture. License notices accompany generated artifacts
in the ignored `build/ladybird-native-input` directory.

This remains a trusted local native-browser experiment. It does not supply HTML
forms, full DOM input-event behavior, external links, images, HTTPS, downloads,
tabs, general navigation/origin isolation, desktop-shell integration or automatic
UTM window resizing. Rendering and presentation still update a full surface;
there is no claim of GPU rasterization or production input/rendering performance.
The keyboard profile lacks IME, international layouts and general text selection.
The inherited layout/painting and VM-lifetime limitations continue to apply.
