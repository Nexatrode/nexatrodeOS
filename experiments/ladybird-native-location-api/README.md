# Native upstream Location API

Owned successor to `ladybird-native-fragments`. Genuine upstream Location WebIDL
exposes URL component properties plus `href`, `assign`, `replace`, and `reload`.
Mutations use the same-origin bounded HTTPS loader and native history; unsupported
and cross-origin URLs fail before navigation state changes. This is an explicit
platform adapter, not a general POSIX runtime or the complete Navigation API.

Same-document traversal keeps the live Window, DOM, and JavaScript realm.
Cross-document traversal and reload use real replacement loading. Fragment
scrolling uses captured layout geometry and queued document-bound `hashchange`
events. Initial targets track pending layout, while explicit user scroll or focus
cancels automatic movement. The existing bounded style rebuild handles target
state invalidation.

Build and verify from repository root:

```sh
python3 experiments/ladybird-native-location-api/prepare.py
python3 experiments/ladybird-native-location-api/build.py
python3 experiments/ladybird-native-location-api/compose.py
python3 experiments/ladybird-native-location-api/verify.py
python3 experiments/ladybird-native-location-api/runtime_utm.py
python3 experiments/ladybird-native-location-api/record.py
python3 experiments/ladybird-native-location-api/record_focused.py
```

The focused `LADYBIRD_FRAGMENTS_FOCUSED=location-api` run exercises the new API
in disposable UTM cold boots; record_focused.py records it without claiming a
full regression. An earlier full run had reported the inherited offscreen
id-less input value in the wrong order (`xAda`). The subsequent complete
source-bound run passed that same input case on both cold boots, recording
`offscreen-typed|ok=1` and `NHTTPS|VALUE|Adax`, along with all inherited
regressions. See `docs/ladybird-native-location-api-verification.json`.

The fixture uses a fresh unregistered, diskless UTM runtime with four vCPUs,
2 GiB, VirtIO input, and 1600×1000 scanout. It does not use saved wallet or chat
data, regular VMs, shared folders, clipboard, or USB. The fragment predecessor,
shared main checkout, and Pixel Wi-Fi work remain unchanged.

Limits include 32 history entries and 2048-byte URLs plus all inherited page,
script, resource, and layout bounds. URL components, `href`, `assign`, `replace`,
and `reload` are restricted to the active fixture origin and the existing HTTPS
policy. General browsing origins, full History/Navigation APIs, retained
cross-document documents, nested contexts, and general browser compatibility
remain future work. The native viewport is not a full upstream paintable scroll
tree. History state uses bounded JSON-compatible cloning (64 KiB per state) and
top-level `undefined`; it does not implement the full structured-clone algorithm
or transferable/platform objects.
