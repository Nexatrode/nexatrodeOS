# REUSE CYCLE IO COSTS

Default-off leaf `sunfish-reuse-cycle-io` inherits the delivered [REUSE ACK RX WINDOW](sunfish-reuse-ack-rx-window.md). Profile: `native-reuse-cycle-io-v1`. Parent [IMG_9873](sunfish-reuse-ack-rx-window-IMG_9873.md) identified twelve ACK cancellations caused by new RX, with no transmit-space block. Its header stamps alone cannot assign the33.9/61.3ms repeated intervals to checked I/O versus other runtime work.

The offline actual Session/Adapter replay holds published transaction3 and queued4, injects NEW_SERVER at the reusable return's existing doorbell and preserves the original next receiver/writer. A wrapper counts the actual Io methods used by native profiling, rather than guessing pairs from adjacent fake log entries. It finds:

| Phase | Status | Cursor | Read/readback | Control | Total |
| --- | ---: | ---: | ---: | ---: | ---: |
| 0 Return→extra writer end | 1 | 1 | 0 | 1 | 3 |
| 1 Extra end→accepted RX header | 2 | 2 | 4 | 3 | 11 |
| 2 Accepted header→successful tail consume | 2 | 2 | 0 | 5 | 9 |
| 3 Consume→next reuse opportunity | 4 | 4 | 1 | 12 | 21 |

Total44checked calls per ordinary announcement cycle; a wrapped RX adds physical reads. This installs a synthetic logical prefix in a fresh Adapter and is not a full Owner/handset replay. Native may interleave other obligations, which is exactly what the next image measures. The older checked-call costs are from other boots and are not multiplied into a claimed current handset time saving.

The new feature copies the existing cumulative four outer time totals and call counts at these four points. Existing normal parsed headers, exact parent ordinal/tail matching and successful tail consumption establish identity. Copies call neither clocks nor hardware; no profiler enable, scheduling, FIFO validation, grant advertisement/ACK ordering, QRTR credit, publication budget or quarantine behavior changes. The parent cached positive-ACK veto and mandatory entry validation remain enabled. All real writes retain the same full checks.

Cost evidence retains first4/latest8 records, aligned to the parent's ordinal, with omissions. Each header/consume point freezes once; mismatched/unknown parent cursors, invalid RX copy and failed consume cannot manufacture a completion. Successful reset clears both watches. Counter values from attempted failing operations remain diagnostic counts, not proof of successful transport authority. Missing, saturated, regressed or overflowed inputs yield unknown phase results. Phase3 requires the next consecutive retained ordinal; gaps and saturation never bridge. It is the next reuse opportunity, not necessarily the same buffer.

## Reading the panel

- Rows2–4: runtime error; cycle total/omissions/cached vetoes/matched headers/successful consumes; TX4 and ELF receive/queue/publication/completion times and deltas.
- Row6's four mini-lines: phase0–3, status/cursor/read/control elapsed microseconds, then those four call counts. These aggregate only valid phase deltas; row25 supplies valid counts.
- Rows8–13: all12retained cycles, two mini-lines each. A: ordinal, returned ID, return age, matched RX age, full channel/command, parameter, record bytes, packed QMI transaction/message, successful-consume flag. B: ordinal followed by total checked microseconds and total call count for each phase0–3.
- Rows14–24: work summary and all40existing headers, first16/latest24 on producer overflow. QRTR DEL_CLIENT metadata is decoded payload node/port; absent payload remains unknown.
- Row25: valid phase0/1/2/3 counts, retained count and omissions. Row26: target publication calls/mask/ACK sent/blocked and parent fresh-RX/space counters. Rows27–28: WLAN/WLFW/IPA outcomes and live IPA state.

`FFFFFFFF` means unknown. A missing aggregate with nonzero valid count can indicate sum overflow; zero valid count means there was no complete valid pair. Partial aggregates must be read with their valid counts. Time counters cover only existing profiling-enabled backend calls; time outside them remains outside their totals. Displayed elapsed ticks include checked backend/runtime work, not the bare fence or radio airtime. The first return/header ages are existing observer timestamps, not exact peer arrival instants. Native storage/layout and rendering changes can perturb timing even though protocol/IO calls are unchanged.

## Verification

Standalone scalar tests cover every category/phase, exact identity/freeze, first4/latest8 retention, gaps, reset, missing/regressed/saturated data and aggregate overflow. Actual FIFO tests compare complete wire bytes and checked-call sequences across ten announcement cycles in ordinary and wrapping rings; fault, copy validation, mismatch, unknown-counter and reset cases preserve quarantine and unknown consumption. Actual native counter getters compile directly with a clock that panics if invoked. The physical renderer checks all12cycles/all40headers, full-width identifiers, missing DEL payload/clocks, partial/absent scenes and dense→sparse redraw on both buffers. Fresh mutant controls must reject deliberate defects.

Delivery also requires the full Owner/IRQ/Core profile suites, named full wire/IO parity with only this leaf disabled, strict feature-off source reversal, native build, boot/payload inclusion,304capability counterexamples, pinned SDK/whole-loader reproduction, actual NC archive audit, scoped stack check and forced isolated root compilation tied to the final clean revision. Preserved parent141artifacts are immutable. Existing primitive counterexamples may be inherited only with explicit original hashes/provenance and unchanged source or strict source recovery; inherited evidence is never called a fresh run.

No boot speedup or WLAN milestone is claimed by this measurement-only change.

## Manual cold boot

```sh
"$HOME/Library/Android/sdk/platform-tools/fastboot" -s 02281FQC200058 boot \
  /Volumes/untitled/sel4-personal-os/.cache/sunfish-native-wifi/private/native-reuse-cycle-io-v1/fastboot.img
```

Expected title: **REUSE CYCLE IO COSTS**. Send the settled upper cost rows and lower outcome. The image is ready only after the private immutable manifest says verification is complete; no automated device action is performed.

Review verification adds a shared16-case feature-on/off transcript (normal/wrap and return/ACK/copy/tail/lifecycle faults), comparing complete writes, ordered I/O, results, cursors and quarantine. Saturated ordinals cannot display an unaccepted parent header. Weak negative tests were reproduced passing incorrect regression/gap mutations; strengthened tests reject them. Full corrected suites:845Owner+901IRQ+362Core=2108passed, with one preexisting private-input case ignored in each Owner/IRQ suite. Deferred minor display limitation: row2 N is lifetime, while HEAD and CONSUMED count retained records (at most12).

Final packed verification:69,046,272-byte image SHA-256 `475d6cad9cd6af673eb7cb272bf8eace5b65fb336eaa8bf62537edb0fb294da7`; native ELF SHA-256 `c14d9db04eaa298c0101da7888431294972ecee36f7a5b21f14026baa2e76d35`. Boot layout, full compiled text/payload inclusion,304 rejected capability mutations, reproduced SDK/tool/loader/CapDL/report and actual archive (24,582objects/eight NC mappings) pass. The selected nested-frame stack budget leaves306,640bytes against262,144required, excluding TLS, indirect calls and unenumerated descendants. A forced isolated root compile/link matched the packaged ELF. The pre-review renderer package was archived privately and never offered for handset use.

Interpretation limit: if an extra turn saw empty RX, a later matched header is future traffic; its phase1 interval is not evidence that that header blocked the earlier ACK. The parent's exact FIFO evidence and committed40-header timeline remain the authority for that distinction. All phase aggregates require their displayed valid counts.

Recorded decisions: collect same-boot phase costs before changing scheduling (cost if more evidence was unnecessary: one additional diagnostic boot); preserve the input-hash-bound ledger and immutable parent141artifacts (cost: local cache space). The user's permanent-main/integration authorization and manual-only device boundary remain in effect. Final source revision and independent artifact/control rehash are sealed after this public source checkpoint in the private manifest.
