# Native Ladybird flex layout

Continue the native Ladybird port by rendering real flex layouts through upstream LibWeb. The user has authorized continued implementation and automated disposable UTM tests without manual test prompts. This design is the implementer's call under that authorization.

## Approach

Restore upstream flex Box construction and FlexFormattingContext through checked overlays of the actually linked Element and Forms FormattingContext providers. Compile the unmodified pinned upstream FlexFormattingContext.cpp. Keep the current real DOM, cascade, LayoutState and CPU painter. A replacement flex algorithm would fork behavior unnecessarily; a full display-list renderer would leave the present geometry gap unresolved while expanding scope.

## Behavior

- Real flex and inline-flex, row/column and reversals, wrapping, growth/shrink/basis, alignment, gap and ordering. Block/inline contents, nested flex, text and controls must use upstream tree construction and geometry.
- Stylesheets, inline attributes, generic CSSOM and generated named setters share the prior27 longhands plus17: flex-direction, flex-wrap, flex-grow, flex-shrink, flex-basis, align-items, align-self, align-content, justify-content, row-gap, column-gap, min-width, min-height, max-width, max-height, order and box-sizing. Only shorthands with completely admitted transitive expansion are accepted; serialization remains reparsable.
- Retain4KiB declaration/value bounds,256-byte mutator names,64 declarations and32 CSS component depth. Limit nested flex containers to8 before layout; reject9 with a recoverable page error, then allow navigation to a valid page. Existing512 styled-element limit remains. This experimental bound protects the1MiB UI stack while the full upstream layout algorithm is being integrated.
- JavaScript style mutation rebuilds actual layout and changes captured pixels. Changing the container width must rewrap children. Native input remains usable in and after flex pages. History and retired-document GC continue working.
- Unsupported grid/table/SVG layout continues to use existing recoverable errors. No new network origins, filesystem/storage, permissions, POSIX surface, device access or saved data.

## Evidence and isolation

Own experiments/ladybird-native-flex and build/ladybird-native-flex. Inline-style/history/sites stages and sources remain immutable. Validate parent input/artifact and generated/compile seals, then generate owned overlays and bindings; rebuild all changed units and direct users of changed binding headers. Strict linking must resolve real algorithms, without unsupported-symbol catchalls.

Observe host policy/profile RED before implementation and real current-browser unsupported-flex RED in a diskless disposable UTM fixture. Then require actual used geometry and2× scanout colors for row, column, reverse, wrap/rewrap, grow/shrink, alignment, gap, border/padding, min/max, nested and inline-flex cases; real JS checks for API parity and real keyboard/mouse controls. Check nesting boundary/rejection/recovery, unsupported display recovery, Back/Forward and old-realm/resource GC. Run the complete inherited history/style/input/resource suite and new flex cases in two normal cold boots. Independently require every named result and scanout, hashes and exact UUID/bundle deletion.

Leave saved wallet/chats, data-bearing VMs, Pixel/Wi-Fi and shared main untouched. Leave changes reviewable and uncommitted unless separately requested. This remains bounded native LibWeb support, not a full browser-compliance or production-security claim.
