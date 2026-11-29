# Native packaged Ladybird resources

This extends the verified Window fixture at pinned upstream revision
`162412c81a44f37b9aa5686a431c1c5b0f9dd31c`. A package-only source profile of
upstream `Web::ResourceLoader` delivers real header, data and completion callbacks
through its retained `resource://` branch. A native `Core::ResourceImplementation`
serves an embedded allowlist through genuine `Core::Resource` byte buffers.
Filesystem loading returns an error, and file/network URLs are rejected before
resource lookup. No disk, sockets, RequestClient, IPC transport or Linux runtime
is created.

The explicit native ResourceLoader header profile removes its unused network
ownership fields and adds a heap-only initializer/constructor. It is not binary
compatible with a network-enabled loader. Every linked consumer is newly compiled;
the prerequisite image has no ResourceLoader implementation. Core::Resource and
LoadRequest retain their real upstream class layouts. This is a source port,
without substitute Web classes, guessed virtual tables or unresolved-symbol
fallbacks.

A bounded native consumer discovers stylesheet links, ordered deferred classic
scripts and PNG images after the existing HTML parser finishes. Loaded CSS goes
through LibWeb's parser/style engine; scripts use real LibJS in the document's
Window realm. Image load/error events use real DOM dispatch. PNG decoding uses
the same pinned stb_image dependency already available in the native NetSurf
stage. Pixels are clipped and alpha-blended by the CPU painter.

This consumer does not yet implement the full upstream HTMLLinkElement,
HTMLScriptElement, HTMLImageElement or Fetch state machines. The link/script/img
fixture nodes use genuine generic DOM::Element cells. Module scripts, parser
blocking scripts, arbitrary image codecs, CSS imports, HTTP, cross-origin policy,
upstream replaced-image layout and production image caching remain future work.
The existing style host supports one bounded author stylesheet. Only bundled
trusted test pages are used.

The native event loop snapshots document and pending-task references into rooted
vectors before work that can collect garbage. This prevents GC finalization
from invalidating an iterator over the live weak document registry, while keeping
headless style flushing available to the prerequisite tests.

Each resource completion crosses a native deferred boundary. Navigation retires
the consumer, clears its document/element references and releases decoded pixels.
Late callbacks still finish the loader's bookkeeping, but do not execute scripts
or change the next page. Weak references and genuine GC audit retired sessions
and Window realms. Collection does not imply erasure of all released heap bytes.

## Bounds and verification

The embedded package is below 64 KiB total. Each response is capped at 64 KiB;
there are at most 16 consumer jobs and 32 outstanding loader requests, including
the outgoing and incoming navigation generations. Decoded images are capped at
512 pixels per side and 65,536 pixels total before decoding. Only PNG decoding is
compiled, without stdio. The fixture retains the existing 2x 1600x1000 CPU painter
and experimental software ticker.

Tests reuse the 26 baseline checks and genuine-input forms/Window interactions.
They also verify external CSS, ordered JavaScript, nested timers/microtasks/Promises,
PNG colors and alpha blending in actual scanout. Missing CSS, invalid JS, wrong
MIME, corrupt/oversized PNG, forbidden file/network requests and a non-package
path fail without breaking valid resources. A queued external script is retired
in the same input turn as navigation, then session/realm collection and zero
pending requests are checked.

```sh
python3 experiments/ladybird-native-resources/prepare.py
python3 experiments/ladybird-native-resources/build.py
python3 experiments/ladybird-native-resources/compose.py
python3 experiments/ladybird-native-resources/verify.py
/usr/bin/caffeinate -di python3 experiments/ladybird-native-resources/utm.py \
  --template build/ladybird-native-web/config-positive.plist --boots 2 --keep-running
```

Stop after any failed command. Inputs and staged artifacts are fingerprinted;
prerequisite stages must match their recorded manifests. Only the new ignored
resource stage is written. UTM creates a new disposable UUID with no drives,
network, shares, clipboard or host USB sharing. The browser mappings are unchanged. A clock notify to the input broker and
a broker-to-driver poll notify recover missed VirtIO IRQ edges; neither grants
the browser raw input or hardware access. A separate `--poll-only` test removes
the input-driver IRQ capabilities entirely to verify this fallback. Saved wallet/chat VMs and Pixel Wi-Fi sources
are not test targets. Licenses and upstream notices are copied into the build
bundle, including the pinned stb_image notice.
