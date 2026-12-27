# Native same-page navigation

Owned successor to native-completion. Real upstream Location hash parsing and
same-origin checks, HashChangeEvent/bindings and Document indicated-part lookup
connect to the existing native history and viewport. This is an explicit native
platform adapter, without a general POSIX runtime or full upstream Navigation API.

History entries carry a document-identity tag. Live same-document traversal keeps
the actual Window, DOM and JavaScript; other traversal and Reload retain real
replacement loading. Fragment scrolling uses real captured layout geometry and
queued document-bound hashchange events. Initial targets track pending layout;
explicit user scroll/focus cancels automatic movement. Native target-state style
invalidation uses the existing bounded style rebuild.

Build and verify from repository root:

```sh
python3 experiments/ladybird-native-fragments/prepare.py
python3 experiments/ladybird-native-fragments/build.py
python3 experiments/ladybird-native-fragments/compose.py
python3 experiments/ladybird-native-fragments/verify.py
python3 experiments/ladybird-native-fragments/runtime_utm.py
python3 experiments/ladybird-native-fragments/record.py
```

Development-only focused runs use LADYBIRD_FRAGMENTS_FOCUSED=core,
fragment-cases, or history-focus with --boots 1. The history-focus mode checks
fresh reverse Tab, id-less and duplicate-ID controls, offscreen editing/clicks,
and same-control wrapping. Focused runs cannot publish canonical evidence.
Full verification must retain all parent cases and complete two normal cold
boots with source/artifact/raw scanout hashes.

UTM's installed QEMU/HVF runtime runs four vCPUs/2 GiB with real VirtIO input and
1600x1000 scanout at2x. Fresh unregistered diskless fixtures only: no saved wallet,
chats, regular VMs, shares, clipboard or USB. Predecessor source/build/evidence,
shared main and Pixel/Wi-Fi work remain unchanged.

Limits include32history entries and2048byteURLs plus all inherited page/script/
resource/layout bounds. Window.location exposes actual Location read-only href
and hash; arbitrary Location navigation, full History/Navigation APIs, retained
cross-document history, nested contexts and general browser compatibility remain
later work. The native viewport is not a full upstream paintable scroll tree.
History.state currently uses bounded JSON-compatible cloning (64 KiB per state)
plus explicit top-level undefined handling. It does not yet implement the full
HTML structured-clone algorithm or support transferable/platform objects.
