# Native Ladybird classic scripts

This disposable experiment advances the verified native stylesheet fixture to real upstream `HTMLScriptElement` cells and `ClassicScript` records. It uses the pinned Ladybird source at `162412c81a44f37b9aa5686a431c1c5b0f9dd31c`, the Rust parser, actual Window realms and DOM events, and a native package-only transport.

## Behavior

- Parser-created deferred scripts run in document order despite reversed completion; async takes precedence over defer.
- Dynamic scripts default to async; setting `async=false` before insertion preserves insertion order.
- Genuine `document.currentScript`, element load/error events and cancelable Window ErrorEvents; syntax/runtime errors still produce element load after successful fetching.
- Parser-created data blocks stay inert, modules/import maps report errors, initially empty scripts can later receive src, and EOF-marked scripts remain started/inert.
- Started scripts do not reload when src changes or after detach/reinsert. Removal alone does not cancel the fetch.
- Native parser-host loading, interactive and complete readiness, DOMContentLoaded and Window load; async does not postpone DOMContentLoaded.
- Same-stack navigation from script/image/readiness listeners suppresses subsequent old-document jobs, releases guards/queues and permits GC of old realms/records.
- Bounds: 8 external classic-script admissions per document, 16 outstanding script loads, 16 KiB per response, 16 stylesheet transport loads and 32 aggregate package requests. Budget exhaustion reports a bounded asynchronous failure.

## Source profile

`prepare.py` validates the immutable stylesheet stage, then builds a separate owned stage. `scripts_profile.py` retains real upstream class fields, visitors, script preparation/queue algorithms and execution records. A single script-end disposition invokes upstream preparation; native EOF markers update the real already-started field. Explicit nonvirtual native parser and retirement entry points are added to HTMLScriptElement; no fake HTMLParser or Badge is manufactured. A deliberately small generated WebIDL surface exposes async/defer and currentScript; src mutation uses setAttribute.

The native boundary replaces unavailable Fetch/policy services with asynchronous packaged UTF-8 text/javascript loading. Document readiness is coordinated by the native parser host, not the full HTMLParserEndState algorithm. Native event dispatch checks discarded realm settings between listeners so navigation cannot run later old callbacks. Window exception reporting retains real ErrorEvent dispatch and the upstream recursion guard; native diagnostics replace worker/developer-console forwarding. The old NativeResources script executor is removed; its bounded PNG consumer remains.

Native package-loader and link-budget exhaustion are failures instead of assertions. All inherited stylesheet, forms, Window, input and scanout checks remain enabled in full acceptance runs.

## Run

From this worktree, with the verified stylesheet stage available:

```sh
python3 experiments/ladybird-native-scripts/prepare.py
python3 experiments/ladybird-native-scripts/build.py
python3 experiments/ladybird-native-scripts/compose.py
python3 experiments/ladybird-native-scripts/verify.py
python3 experiments/ladybird-native-scripts/harness_test.py
caffeinate -di python3 experiments/ladybird-native-scripts/utm.py --template build/ladybird-native-web/config-positive.plist --boots 2 --keep-running
python3 experiments/ladybird-native-scripts/record.py
```

`--only` builds and `--scripts-only`/`--script-start` UTM runs are development aids and cannot establish full acceptance. The verification record requires a full rebuild and two complete cold boots. Each fixture has a unique UUID; failed runs stop/delete only that disposable VM. No drives, network, shares, clipboard or host USB are provided.

## Limits

Trusted synthetic packaged pages only. No modules, import maps, external parser-blocking scripts, dynamic inline-script expansion, HTTP(S), arbitrary files, CSP or Trusted Types security guarantees. Non-JavaScript data blocks are inert. The unchanged inline-parser baseline still runs through its original native driver. The inherited flat CSS/media, fixed 2x CPU painter, software ticker and driver-trust limitations remain. This expanded fixture owns a finite 64 KiB pool from host OS entropy, generated once into the ignored build stage for this fixture; it fails closed on exhaustion, is reused for fixture rebuilds and cold boots, and is never a production entropy service or used with personal data. GC audits establish ended lifetimes, not secure erasure.

Saved wallet/chats, the regular accelerated VM, Pixel Wi-Fi code, the main checkout and hardware sessions are outside this experiment.
