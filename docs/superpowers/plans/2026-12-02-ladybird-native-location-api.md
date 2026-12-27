# Native same-origin Location API plan

**Goal:** Expose real upstream Location component properties and navigation methods through NexatrodeOS’s existing bounded native browser loader.

**Architecture:** An immutable successor to `ladybird-native-fragments`. Upstream Location parsing and IDL bindings feed a small native adapter: same-document changes preserve the live page; cross-document loads use the existing same-origin fixture/HTTPS policy and bounded history.

**Limits:** Keep the 2048-byte URL and 32-entry history bounds, existing origin allowlist and cross-origin denial. No persistent storage, new host authority, or changes to the fragment predecessor.

## Review focus

- `replace()` must not fetch for same-document fragments and must not leave a traversable prior entry.
- `reload()` must replace the current document through the same native path as the toolbar.
- Malformed, oversized, denied, or retired-document navigation must not partially change URL/history.
- A callback that navigates during `hashchange` must not commit stale status or scroll state.

## Task 1: Create a successor and expose the upstream interface

**Files:** `experiments/ladybird-native-location-api/`; a new specification and plan; generated output under `build/ladybird-native-location-api/`.

- [x] Add a failing host test for the full same-origin Location WebIDL profile.
- [x] Expose `href`, origin and URL component properties plus `assign`, `replace`, and `reload`; leave cross-origin property access closed.
- [x] Prepare the successor from source-bound fragment artifacts and compile/link only its changed native units.

## Task 2: Route mutations through bounded navigation

- [x] Same-document operations retain the current Document and event/history behavior.
- [x] Cross-document `assign` and `replace` use the existing HTTPS/fixture loader; Reload uses the native replacement path.
- [x] Verify with host tests and a controlled guest fixture for successful, denied, invalid, and over-limit destinations.

## Task 3: Verify end to end and record provenance

- [x] Preserve all predecessor host and browser regressions.
- [x] Run two focused clean diskless UTM cold boots for Location properties, navigation, denial, bounds, reload, scanout, and process cleanup.
- [x] Resolve the inherited offscreen typing discrepancy: both complete boots now observe `offscreen-typed|ok=1` and `NHTTPS|VALUE|Adax`.
- [x] Record the successor verification without staging or committing the broader worktree.
