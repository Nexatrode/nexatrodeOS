# Native parser-blocking classic scripts

Immutable successor to `ladybird-native-parser`, using pinned upstream
HTMLParser/HTMLTokenizer, HTMLScriptElement and ClassicScript on seL4 Microkit.
This is a bounded native browser experiment; it adds no POSIX runtime or Linux VM.

Ordinary external classic scripts now pause the actual parser while native
transport completes. GC-traced parser sessions retain the Document, parser and
admission counters across tasks. Native scopes bind each real run/resume to its
session; completion removes the registry root and detaches the parser. Stop,
retirement and replacement navigation abort pending parsing and suppress stale
script compilation through a script-session epoch.
The native event loop excludes discarded documents before building its bounded
GC-rooted layout working set, so retired pages are neither retained by that pass
nor charged against the 32-active-document guard.

The frontend renders partial DOM and accepts real input during a pause. EOF
setup, inline stylesheet collection and readiness wait for actual completion.
Local packaged pages and native HTTPS pages share this boundary. Inline classic
scripts also wait on upstream's blocking stylesheet set. Promise checkpoints
distinguish native bootstrap contexts from genuinely executing JavaScript.

Existing bounds remain: 64 KiB HTML/DOM text, 512 nodes, 16 inline and 8 external
scripts, 16 KiB script source, bounded resources and the inherited origin policy.
Full HTMLParserEndState, modules, document.write, fragment loading, full Fetch,
CSP/CORS and arbitrary website compatibility remain unfinished.

Run, in order, from the repository root:

```sh
python3 experiments/ladybird-native-blocking-scripts/prepare.py
python3 experiments/ladybird-native-blocking-scripts/build.py
python3 experiments/ladybird-native-blocking-scripts/verify.py
python3 experiments/ladybird-native-blocking-scripts/compose.py
python3 experiments/ladybird-native-blocking-scripts/runtime_utm.py --boots 2
python3 experiments/ladybird-native-blocking-scripts/record.py
```

The runtime uses UTM's installed QEMU engine with four HVF vCPUs, 2 GiB memory,
1600×1000 output at 2×, fresh unregistered UUIDs and no disk. There are no shared
folders, clipboard, audio or USB. The TLS fixture and response barriers are
loopback-only. No saved wallet/chat data or Pixel/Wi-Fi state is used.

`LADYBIRD_BLOCKING_FOCUSED` selects development cases (`core`, `gates`, `order`,
`style`, `head`, `errors`, `stop`, `lifecycle`, `reload`, `navigation`, `reentrant`,
`quota`, `packaged`, `packaged-stop`). Focused runs cannot publish canonical verification. Normal
runs retain all ancestor checks and require every new observation and actual
scanout. The recorder checks exact source, binary, runtime, log and image hashes,
two terminal exit-zero cold boots and removal of the disposable runtime bundle.

Barriers prove that clicks and forced GC occur before response release. Checks
cover script/Promise/timer record ordering, EOF style pixels, head-only partial
pages, failures, Stop, reload, navigation inside an ErrorEvent, quota continuity,
packaged EOF setup, stopped sparse local-page relayout and eventual retired realm collection. Observed click latency
is a fixture sample, not a general responsiveness guarantee.

Archived observations remain in the experiment's build directory, including the
immutable predecessor's ordinary-src rejection and the failing reload case.
The original byte-limit fixture used body-text NULs, which HTML ignores; the
corrected test uses attribute NUL replacement to exceed cumulative UTF-8 storage.

Implementation and tests remain uncommitted until a separate integration request.
