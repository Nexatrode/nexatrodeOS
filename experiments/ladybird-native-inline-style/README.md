# Native Ladybird inline CSS and CSSOM

Generated overlays connect upstream `Element` inline attributes and real `CSSStyleProperties` mutations to the native cascade/layout/painter. Generated WebIDL provides `HTMLElement.style`, standard declaration methods, and 45 named longhand/shorthand accessors. The bounded inline profile is regenerated from the current native parser whitelist plus native-profile `overflow-x/y` and four upstream-supported border-radius longhands; changes to the inherited parser set are verified against the generated property include. Custom properties are admitted within the same 4 KiB serialized-text, 64-declaration, 256-byte-name and parser-depth bounds, so upstream `var()` substitution can feed supported properties. Unsupported and resource-bearing properties remain inert. Eleven safe shorthands are admitted only when every transitive longhand is supported; `border` image resets remain excluded. Upstream serialization avoids unprovided shorthand candidates for inline declarations. No duplicate cascade, replacement CSS parser, new origins or OS services.

Inline style text and setter values are limited to4096 UTF-8 bytes, names to256 bytes, and stored declarations to64/4096 serialized bytes. Actual component recursion is limited to32 levels in the real token consumer, including its discard path; strings/comments are tokenized normally. Over-budget pages use the existing recoverable error path. Ordinary invalid values/priorities are ignored by upstream parsing. SameObject identity survives attribute changes and detached-element lifetime.

The owned stage generates modified C++/WebIDL from immutable pinned predecessors. It compiles UI, configured broker, declaration/Element implementations, changed prototype metadata, the CSS-string attribute sink, the guarded active parser, three generated bindings and selected upstream named-property functions. Parser/layout/image/TLS service sources otherwise remain pinned prerequisites. Compile seals bind owned/generated inputs and actual compiler dependencies to outputs; inherited engine objects are reported as reused.

```sh
export LADYBIRD_INLINE_STYLE_STAGE=build/ladybird-native-inline-style-current
python3 experiments/ladybird-native-inline-style/prepare.py
caffeinate -dimsu python3 experiments/ladybird-native-inline-style/build.py
python3 experiments/ladybird-native-inline-style/compose.py
python3 experiments/ladybird-native-inline-style/verify.py
python3 experiments/ladybird-native-inline-style/profile_test.py
python3 experiments/ladybird-native-inline-style/harness_test.py
caffeinate -dimsu python3 experiments/ladybird-native-inline-style/utm.py --template /Volumes/untitled/sel4-personal-os/.cache/utm-accelerated/template.plist --boots 2 --qmp-only
python3 experiments/ladybird-native-inline-style/record.py
```

`build.py --baseline` deliberately links the old attribute-rejecting Element for a RED development reproducer; the recorder rejects it. `LADYBIRD_INLINE_ONLY=1` runs only the new interaction tests for development and cannot publish final evidence. Final acceptance includes the preceding full history/focus/resource/GC suite and two cold boots with real VirtIO input and scanout.

Only fresh diskless disposable UUIDs are used. No saved wallet/chats, regular VMs, shares, clipboard, host USB, shared main changes or Pixel Wi-Fi work. This remains an experimental bounded native browser profile.

`--qmp-only` explicitly permits UTM control while the Mac console is locked: all input goes through the recorded disposable guest QMP connection, never to host keyboard/mouse. Default visible-mode console checks remain; both modes retain exact-UUID shutdown and deletion checks.

The recorder requires every named history/focus/style result and scanout, then verifies actual file hashes. Cleanup succeeds only after the exact UUID disappears from UTM and its owned bundle path is gone.
