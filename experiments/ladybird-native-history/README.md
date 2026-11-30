# Native Ladybird history and focus scrolling

Bounded Back/Forward history over the immutable, verified native-sites engine. Own source contains navigation/focus changes and tests; the build recompiles the UI and configured broker, rebuilds the unchanged TLS worker for the disposable fixture, and reuses fingerprint-verified parser/DOM/layout/image objects.

History keeps 32 URLs and scroll offsets in memory. Back/Forward reload through the existing loader, preserve scroll across delayed layout, and discard old document/realm/resources. Reload replaces an entry, a new successful navigation truncates Forward, and failed/stopped loads do not commit. Manual scrolling or Tab focus overrides pending restoration. No cached live documents, form restoration or persistence. Origin authority is unchanged.

Offscreen focus reveal uses rooted control identity, including absent/duplicate IDs and same-control Tab wrap.

```sh
python3 experiments/ladybird-native-history/prepare.py
caffeinate -dimsu python3 experiments/ladybird-native-history/build.py
python3 experiments/ladybird-native-history/compose.py
python3 experiments/ladybird-native-history/verify.py
caffeinate -dimsu python3 experiments/ladybird-native-history/utm.py --template /Volumes/untitled/sel4-personal-os/.cache/utm-accelerated/template.plist --boots 2
python3 experiments/ladybird-native-history/record.py
```

Only fresh diskless disposable UUIDs are used. No saved wallet/chats, regular VM, shared main checkout or Pixel Wi-Fi changes. The recorder rejects partial/development runs, stale fingerprints and missing cleanup. `LADYBIRD_HISTORY_FOCUS_ONLY=1` enables a development focus reproducer that cannot publish final acceptance.
