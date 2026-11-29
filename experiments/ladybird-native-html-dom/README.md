# HTML parsing into native upstream DOM cells

This diskless experiment builds on the fingerprint-verified native Document
fixture and Ladybird `162412c81a44f37b9aa5686a431c1c5b0f9dd31c`.
The upstream Rust tokenizer and HTML tree builder call a native C++ bridge that
creates real `Web::DOM::Document`, `Element`, `Text`, `Comment` and `DocumentType`
objects. The handle registry holds GC roots, not duplicate tree data or JS
wrappers. Attributes, text, parent/child links and JavaScript identity belong to
upstream DOM cells. Generated WebIDL invokes their actual methods.

The native frontend drives trusted inline scripts through real LibJS in the
principal realm. It resumes the Rust parser afterward. This is not the full
HTMLScriptElement loading/preparation lifecycle, document.write, navigation,
rendering, external resource fetching or a visible Ladybird application.

The inert HTML factory uses upstream `DOM::Element` with an HTML qualified name.
It does not claim specialized HTMLElement/control behavior. Custom elements,
non-HTML namespaces, templates and shadow roots are unavailable. CreateElement's
optional compatibility argument accepts only an empty string; custom registries
and customized built-ins are rejected. The DOM bindings expose a deliberately
small set of queries and mutations. Partial IDL extensions are removed too, so
fullscreen and computed-style functions cannot leak into that surface.

The upstream pre-insertion validation, append, removal, replacement, textContent,
adoption, live child collection and ID-map algorithms remain. The post-insert
layout-only optimization asserts that no layout node exists. `extend.py` fences
rendering, focus, fullscreen, styling and related hooks; it preserves actual
cell initialization, storage and tracing. Invalidation tracks dirtiness without
computing CSS. Callback exception reporting, observers and custom-element
reactions have explicit unavailable-service policies. This restricted test
profile is not a claim of complete DOM, HTML, accessibility or event support.
The goal is to replace those boundaries with native services as the port grows,
while retaining upstream algorithms rather than another record-tree backend.

Parser inputs and cumulative callback strings are bounded to 64 KiB, rooted
parser nodes to 512, attributes to 64 per element and script-resume turns to 16.
These are parser-fixture limits, not a complete JavaScript execution budget.
The VM also retains the preceding fixture's bounded memory arenas, embedded
Roboto metrics and finite disposable entropy policy. There is no filesystem,
network, host sharing, device mapping or authority to personal data.

## Build

Prepare the prior native Document fixture first. Its tested source, libraries
and artifacts remain immutable. Then run from the repository root:

```sh
python3 experiments/ladybird-native-html-dom/prepare.py
python3 experiments/ladybird-native-html-dom/generate.py
python3 experiments/ladybird-native-html-dom/adapt.py
python3 experiments/ladybird-native-html-dom/extend.py
python3 experiments/ladybird-native-html-dom/build.py
python3 experiments/ladybird-native-html-dom/compose.py
python3 experiments/ladybird-native-html-dom/verify.py
python3 experiments/ladybird-native-html-dom/utm.py \
  --template build/ladybird-native-web/config-positive.plist
```

The pinned native Document Rust archive already contains the real tokenizer and
tree-builder code; the new bridge makes it reachable. No new Rust runtime or
panic handler is added. Compilation uses unchanged upstream class definitions,
matching generated bindings and actual compiler-generated type information.
There are no fabricated vtables, placeholder DOM objects or unresolved-import
fallbacks. Newlib's existing optional weak strerror hook is the sole weak import.

The runner validates source/image fingerprints and the one-PD authority
contract. It creates a fresh UUID, disables disks, networking, clipboard,
sharing and USB, runs cold boots and deletes only its own fixture. It does not
open a saved-data VM, wallet, chat database or the Pixel Wi-Fi checkout.

A negative image built with `build.py --deny-html-namespace` runs the positive
checks first, then requests SVG. The harness expects explicit namespace denial
and abort without a success marker. Rebuild without that flag and compose again
to restore the normal image.

## Verified result

On November 28, 2026, the normal diskless accelerated 4-vCPU UTM fixture passed
three cold boots with 13 checks per boot. In addition to the prior Document
startup checks, the guest verified:

- HTML entities and inline JavaScript mutating real DOM text and appending an element;
- object identity and tracing after the parser's root registry is released;
- removal/reinsertion, ID renaming, text-data setters and a live NodeList;
- hierarchy errors, forged-node rejection, invalid names and unavailable APIs;
- table foster parenting, inferred tbody and retained detached-node references;
- eight malformed-HTML reloads and GC rounds.

A separate cold boot ran those checks and then rejected an SVG namespace with
an explicit denial/abort and no success marker. Six host contract checks audit
algorithm provenance, actual cell lifecycle/text storage, narrowed bindings,
strict linking, the untouched prior fixture and the diskless authority contract.
All created VMs were stopped and deleted. Results and fingerprints are in
`docs/ladybird-native-html-dom-verification.json`.

This remains a single-protection-domain native browser-engine experiment.
It does not add Wayland, X11, Linux syscalls or a guest Linux environment.
The long-term integration target is upstream browser code plus native platform
backends and shared NexatrodeOS services; these restricted headless guards are
not a permanent replacement for those services or a browser security proof.
