# Native upstream Ladybird flex layout

Checked overlays connect real flex/inline-flex Box construction and FormattingContext selection to the pinned upstream FlexFormattingContext algorithm. Existing upstream DOM/tree construction, computed styles, LayoutState and CPU painter remain in use. No replacement flex algorithm, new OS-service stubs or new network/storage authority.

The style policy adds17 flex, alignment and size longhands to the previous27. CSS declarations, inline attributes, generic CSSOM and generated named accessors share44 longhands and13 shorthands whose complete metadata expansion is admitted. Existing inline serialization,4096-byte text/value/serialized storage,256-byte mutator names,64-declaration and32-level CSS component limits remain. At most8 nested flex containers are allowed before layout;9 produces a recoverable page error. This is a bounded experimental native renderer, not full browser compliance or production security.

Actual geometry and2× scanouts exercise rows/columns/reversals, wrapping after width mutation, flexible growth/shrink, alignment/gap/order, min/max, padding/borders/box sizing, intrinsic/percentage sizing, inline-flex, anonymous text, replaced PNGs and nested contexts. Real VirtIO events test editing and buttons in flex layouts. Navigation/history, safe error recovery and retired-document collection are checked along with the complete inherited style/history/focus suite.

Painting visits flex subtrees in stable CSS order. Pointer press and release share the frontmost-control lookup; value/focus visuals are painted with their own control. Keyboard Tab traverses visible enabled controls in DOM order. Overlapping negative-margin buttons and equal-order ties are verified with actual pixels and native clicks.

```sh
python3 experiments/ladybird-native-flex/prepare.py
caffeinate -dimsu python3 experiments/ladybird-native-flex/build.py
python3 experiments/ladybird-native-flex/compose.py
python3 experiments/ladybird-native-flex/verify.py
python3 experiments/ladybird-native-flex/profile_test.py
python3 experiments/ladybird-native-flex/harness_test.py
python3 experiments/ladybird-native-flex/acceptance_test.py
caffeinate -dimsu python3 experiments/ladybird-native-flex/utm.py --template /Volumes/untitled/sel4-personal-os/.cache/utm-accelerated/template.plist --boots 2 --qmp-only
python3 experiments/ladybird-native-flex/record.py
```

`build.py --baseline` retains the old NativeCSS unsupported-flex rejection for the real RED reproducer. `LADYBIRD_FLEX_EXPECT_RED=1` requires that failure; `LADYBIRD_FLEX_ONLY=1` skips inherited interactions for development; `LADYBIRD_FLEX_REVIEW_ONLY=1` exercises overlap and Tab ordering alone. None can publish final acceptance. Final evidence requires two normal boots, all normative result/scanout sets, source/generated/compile/configuration hashes and exact disposable UUID/bundle removal.

Only diskless disposable VMs are used. No saved wallet/chats, data-bearing VMs, shares, clipboard, host USB, Pixel/Wi-Fi or shared main changes. QMP-only mode targets guest input and scanout and can run while the Mac console is locked; normal console guards remain available.
