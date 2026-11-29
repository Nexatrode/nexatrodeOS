# Native Document startup experiment

This separate, disposable experiment builds on the verified native Page fixture
and Ladybird revision `162412c81a44f37b9aa5686a431c1c5b0f9dd31c`.
It targets upstream `Web::DOM::Document` construction and initialization, rather
than the earlier experimental record tree. It is a headless startup milestone,
not a rendered Ladybird browser.

The realm has a real LibJS execution context, `PrincipalHostDefined`, Page and
native environment settings object. The cooperative HTML task loop uses the
upstream Task and TaskQueue classes and the previously tested platform timer
backend. Rendering opportunities, browser globals, editing, network and files
are deliberately absent. The environment's universal-global-scope accessor
rejects use instead of pretending that the plain JS global is a Window.

The embedded, unmodified Roboto font uses its existing SIL Open Font License.
`ttf-parser` supplies actual TrueType metrics, family and scalar glyph lookup
without a filesystem, font discovery, Skia binary, or shaping service. The native
font cache is limited to 32 sizes. Host tests independently check the font's
SFNT metrics and reject malformed, null, truncated and oversized inputs.
Rendering, HarfBuzz shaping, other families and variable axes reject use.

StyleComputer, FontComputer, FontFaceSet and StyleScope are real upstream
objects. Document's initial empty CSS sheet uses upstream's existing empty-input
fast path. The stylesheet profile supports only empty, unowned sheets. Rules,
imports, nonempty media and nonempty stylesheet input reject use. Generated
WebIDL exposes only a small read-only Document/Node surface; constructors,
editing and browser services are not exposed. Original enums and dictionaries
remain available to compile the unchanged class definitions.

`adapt.py` makes explicit, reviewable native-profile changes in the ignored
staging directory. It does not edit the user's Ladybird checkout, synthesize
vtables, replace object layouts, or generate fallback implementations for
undefined symbols. Document's no-navigable layout/repaint and inactive-document
branches are retained; attempts to attach browsing contexts reject use. Cursor
and editing paths are unavailable. The real constructor, initialization,
finalization and GC tracing remain, with a native no-browsing-context guard in
the blink callback. Full editing/rendering behavior is not claimed.

Opaque origin nonces consume a finite pool of host-OS-generated entropy embedded
only in the ignored disposable image. Exhaustion fails closed. The pool restarts
on reboot; this is a diskless, networkless test provision, **not a production
entropy service**, and is never used with a saved wallet or chats. No seed or
entropy pool is committed.

Build inputs must be the fingerprint-verified preceding Page/DOM/VM stages.
The pristine source is copied from that stage; user working-tree changes in
`~/github/ladybird` are never imported. The public Microkit SDK is read only.
No Pixel device or Wi-Fi checkout changes are needed.

## Build and test

The scripts use the same pinned LLVM, Rust, ICU and Microkit tools as the prior
native experiments. Run from the repository root:

```sh
python3 experiments/ladybird-native-document/prepare.py
python3 experiments/ladybird-native-document/generate.py
python3 experiments/ladybird-native-document/adapt.py
python3 experiments/ladybird-native-document/rust_build.py
python3 experiments/ladybird-native-document/build.py
python3 experiments/ladybird-native-document/compose.py
python3 experiments/ladybird-native-document/utm.py \
  --template build/ladybird-native-web/config-positive.plist
```

The runner fingerprints sources and artifacts and validates the one-PD authority
contract before registering a fresh UUID. It removes disks, network, shared
folders, clipboard and USB from the new fixture, runs cold boots, then deletes
only that fixture. Existing VMs, wallets and chats are never opened.

Host checks:

```sh
NATIVE_TEST_FONT="$PWD/experiments/slint-notes/assets/fonts/Roboto-Regular.ttf" \
  cargo +nightly-2026-09-25 test --offline --locked \
  --manifest-path experiments/ladybird-native-document/fonts/Cargo.toml \
  --target-dir build/ladybird-native-document/font-host-target
python3 experiments/ladybird-native-document/verify.py
```

For the negative guest case, build with `build.py --deny-nonempty-css`, then
compose and run the same UTM harness. It expects an explicit denial and abort
when nonempty CSS is requested, with no success marker. Rebuild without the flag
to restore the normal fixture. Neither variant has storage or network access.

## Verified result

On November 28, 2026, the final diskless 4-vCPU accelerated UTM fixture passed
three cold boots with seven guest checks each. These cover real Document startup,
WebIDL properties, GC survival, the HTML task queue, TrueType metrics and the
empty stylesheet/font set after GC. One additional cold boot verified explicit
nonempty-CSS denial. All created fixtures were stopped and deleted.
Six host contract checks and two font parser tests passed. The strict link has
no unresolved strong imports; newlib retains its optional weak `_user_strerror`
override. VM/realm teardown, styled rendering, HTML-to-DOM parsing in this realm,
editing, arbitrary CSS and general browser networking remain outside this test.
The earlier HTML tree-builder and Page fixtures remain unchanged.

The artifact fingerprints and test summary are recorded in
`docs/ladybird-native-document-verification.json`.
