# Native headless CSS experiment

This separate diskless fixture extends `ladybird-native-html-dom`, pinned to
Ladybird `162412c81a44f37b9aa5686a431c1c5b0f9dd31c`. The preceding tested fixture,
user's Ladybird working tree, regular UTM VM and Pixel checkout are not modified.

The upstream CSS tokenizer, syntax parser, selector parser and declaration value
parsers create actual CSS rules, style declarations and style values. The native
host provides one author stylesheet and a bounded rule scan. Matching uses the
upstream selector engine and specificity calculation; matching rules are ordered
by specificity and source order. Upstream cascade application handles normal and
important declarations. The complete upstream property parser is retained for
Ladybird’s own lazily parsed initial values; author declarations are limited
separately at stylesheet conversion. Upstream `StyleComputer::compute_properties` supplies
initial values, inheritance, relative lengths and computed values, stored in the
actual element's GC-traced `ComputedProperties`.

DOM mutation keeps the existing conservative dirty flags. At the end of a native
HTML event-loop turn, after microtasks, the style host visits dirty documents and
recomputes the small tree parent-first. That is intentionally a full-tree style
pass, not production incremental invalidation. No layout, painting or implicit
browsing context is introduced. A native explicit style flush is also available.

## Deliberate scope

The profile admits unnested author style rules and these declared properties:
`color`, `background-color`, `font-family`, `font-size`, `width`, `height`,
`display`, and the four physical `margin-*` longhands. Other declarations,
substitution values, at-rules (including imports and downloadable fonts), and
nested rules are ignored with diagnostics. This is a staged CSS subset, not full
CSS conformance. Stylesheet installation is a native host API; `<style>` resource
lifecycle, inline `style`, CSSOM mutation and JavaScript `getComputedStyle` are not
exposed yet. JavaScript can change class names and ordinary attributes through
real generated WebIDL, in addition to the preceding text/tree mutations.

Type, universal, ID, class, attribute and ordinary combinator matching use the
upstream engine. A limited set of structural pseudo-classes is retained. Other
pseudo-classes fail explicitly rather than inventing UI state. Pseudo-element
traversal is unavailable. `:root` identifies the document element in the inert
HTML-element profile instead of requiring specialized HTMLElement subclasses.

There is one real embedded Roboto face, used as the native fallback. Font loading,
shaping, variable fonts and nonregular faces remain unavailable. Animations,
transitions, custom properties, CSS resource fetching, layout and rendering are
outside this milestone. Native font selection supplies metrics to the actual
upstream property-computation path; it is not a system font database.

A stylesheet input is limited to 16 KiB, accepted rule count to 64, and a style
pass to 512 elements. These bounds do not constitute a complete parser recursion,
JavaScript instruction or hostile-browser memory budget. Tests use trusted local
fixtures and disposable entropy, no persistent disk or network authority.

## Reproduce

Build and verify the preceding HTML/DOM fixture first. From the repository root:

```sh
python3 experiments/ladybird-native-css/prepare.py
python3 experiments/ladybird-native-css/generate.py
python3 experiments/ladybird-native-css/css_adapt.py
python3 experiments/ladybird-native-css/build.py
python3 experiments/ladybird-native-css/compose.py
python3 experiments/ladybird-native-css/verify.py
python3 experiments/ladybird-native-css/utm.py \
  --template build/ladybird-native-web/config-positive.plist
```

The adapters are explicit and kept separate from the pristine upstream source.
Linking must resolve every strong import; there are no generic import fallbacks,
fabricated object layouts or vtables. The harness validates input fingerprints
and the single-PD authority contract, then creates a new UUID with no disks,
networking, USB, clipboard or shared directories. It deletes only its own VM.
This is not a full browser sandbox or a production browser-security claim.

A build with `--deny-css-state` is the negative fixture: after the positive
checks it requests `:hover` and must explicitly deny that unavailable state with
no success marker. Rebuild normally and compose afterward to restore the
positive image.

## Verified result

On November 28, 2026, three cold boots in a diskless accelerated 4-vCPU UTM
fixture passed 19 checks each. They cover the 13 preceding HTML/DOM checks plus:

- selector specificity, source order and important declarations;
- inherited values, explicit inheritance, initial values, `em` and `rem` lengths;
- JavaScript class/attribute changes followed by an automatic event-turn flush;
- reparenting, text changes and computed-style survival through GC;
- eight alternating inherited-font and `:empty` text-invalidation/GC rounds,
  followed by two automatic text-only event-turn updates on the same text node;
- invalid declaration recovery and ignoring an import without any network device.

A separate cold boot passed those checks, then explicitly denied an unavailable
`:hover` state with an expected abort and no success marker. Eight host contracts
verify algorithm provenance, original parser handling of internal defaults,
limited bindings, strong-import resolution, the untouched preceding fixture and
the diskless authority contract. All created disposable fixtures were deleted.
The normal image is restored after the negative test. Fingerprints and results
are recorded in `docs/ladybird-native-css-verification.json`.
