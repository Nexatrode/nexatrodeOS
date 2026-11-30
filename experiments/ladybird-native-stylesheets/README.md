# Native upstream stylesheet links

This extends the tested resource fixture at pinned Ladybird revision
`162412c81a44f37b9aa5686a431c1c5b0f9dd31c`. Real upstream `HTMLLinkElement`
cells, their generated WebIDL bindings and lifecycle callbacks now own real
`CSSStyleSheet` objects in each document's `StyleSheetList`. Stylesheet discovery
is no longer part of the native post-parser script/image consumer.

The upstream insertion callback starts loading; removal disassociates the sheet.
The upstream stylesheet processing path parses CSS, creates the owner-associated
sheet, adds it to the list and dispatches load/error events. List insertion uses
upstream DOM tree ordering, even when responses complete out of order. This
fixture deliberately defers the theme response until after its later override.
Native matching now considers every enabled linked sheet, retaining sheet and
rule source order after selector specificity. Existing upstream cascade and
inheritance remain in use.

A package-only adapter replaces the Fetch transport boundary. It delivers real
upstream Response cells through the previous bounded ResourceLoader. No fake
Fetch classes, guessed layouts, network success, sockets, POSIX runtime or disk
access are introduced. The HTMLLinkElement, Response and stylesheet-list class
headers are unchanged from the prerequisite. This is not the full upstream
Fetch pipeline: request policy, CSP, CORS, integrity, preload, icons, arbitrary
network resources and their Fetch state machines remain unported.

Native adaptations conservatively invalidate all document elements after sheet
changes. The existing flat-style-rule CSS profile is retained: no CSS imports,
font downloads, background-image loading, nested rules or general media-feature
queries. Media supports empty/all and not-all; other media values are inactive.
The profile explicitly checks that CSS import and image-resource collections
remain empty. This work does not claim full CSS or browser compatibility.

JavaScript tests exercise document.styleSheets and link.sheet identity, multiple
sheets, disabling/enabling, href changes, rel removal/restoration, dynamic
insertion/reordering/removal, racing href changes, missing/wrong-MIME resources,
media changes and removal before completion. Sixteen stages check actual computed
colors and stylesheet counts. Six further probes cover harmless rel edits on
loaded/pending sheets and synchronous load/error handlers replacing a request;
they check the real document load-delayer counter after the old completion returns.
Scanned pixels and OCR verify the visible result, including the final changed stylesheet text color.
An in-flight stylesheet is also retired in the same input turn as navigation;
stale completion must not attach a sheet to the next page or run old handlers.
Old resource sessions and Window realms must be garbage-collected. This verifies
object lifetime, not secure erasure of released bytes.

Bounds: eight linked sheets per document, 16 KiB per CSS response, at most sixteen
outstanding link requests, the previous 64 KiB package and resource response
limits, and the previous PNG/DOM/layout quotas. Only trusted synthetic packaged
pages are supported. The finite native entropy, driver trust, CPU painter and
software-ticker limitations of preceding fixtures remain.

```sh
python3 experiments/ladybird-native-stylesheets/prepare.py
python3 experiments/ladybird-native-stylesheets/build.py
python3 experiments/ladybird-native-stylesheets/compose.py
python3 experiments/ladybird-native-stylesheets/harness_test.py
python3 experiments/ladybird-native-stylesheets/verify.py
/usr/bin/caffeinate -di python3 experiments/ladybird-native-stylesheets/utm.py \
  --template build/ladybird-native-web/config-positive.plist --boots 2 --keep-running
```

Stop on failure. Final verification requires a full build. Preparation and
composition fingerprint prerequisite sources, upstream/generated profiles,
objects, artifacts and licenses, including inherited stb_image notices. Only
this experiment's ignored build stage is written. UTM creates a unique disposable
VM with no drives, network, shared directories, clipboard or host USB sharing.
Browser authority remains limited to its existing heap/GC/stack/frame mappings;
raw input/GPU hardware remains behind the existing brokers. Saved wallets,
chats, the regular VM and Pixel Wi-Fi sources are not test targets.

Harness regression tests exercise persisted results after a UTM registration
timeout, a start timeout after starting, and confirmed deletion. Unconfirmed registration stays marked for
UUID-specific cleanup; it is never reported as a deleted fixture. Cleanup waits
for transitional startup and forced-stop states to settle before claiming deletion.

The active-state spelling observed from utmctl is `started`; recovery also accepts
`running` and `paused`. A host regression test covers the observed CLI spelling.
