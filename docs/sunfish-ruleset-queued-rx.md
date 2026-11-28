# Observe the RX that vetoes later ruleset writer groups

Device result: [IMG_9834](sunfish-ruleset-queued-rx-IMG_9834.md). R2 starts with EFS buffer returns and channel OPENs; R3 starts with a52-byte intent request and a server announcement. Normal replies are read before closes; both EFS replies complete before close. WLAN/WLFW remain zero.

[IMG_9832](sunfish-ruleset-queued-writer-IMG_9832.md) shows both one-shot post-admission groups entered but stopped with pending RX and zero Session writes. Both normal replies eventually published; neither intended group ran through its control sequence. The previous ready-selection histories cannot identify the FIFO header at the earlier Adapter veto. This increment adds that missing observation, with no scheduling change from `5410bce2`.

Feature `sunfish-ruleset-queued-rx` inherits the delivered `sunfish-ruleset-queued-turn` policy. The exact captured second/third opaque request handles still control eligibility, normal admission and the original once-only groups. A separate observer index arms only around the existing helper call and is cleared on either result. It never chooses a packet, spends an opportunity, retries a group, cancels a live packet or changes close/credit/grant handling. A read-only Owner accessor retains the original full-handle join before exposing a report.

The existing strict-writer veto hooks open one observation window per group at the initial validated-RX veto (tag1) or the later checked-write veto (tag2). Each records an optional clock, cached unread bytes, startup early-queue count and validated RX tail/head. The opening snapshot reads no payload and therefore has no invented header. Ordinary receive hooks then provide the headers already copied by the normal peek (tag3), an already staged early record (tag4), idle (tag5), or a partial/pending result (tag6). These are **pre-ingestion observations**: a valid copied header does not prove successful Core acceptance or remote application processing. A partial result carries no header. No extra sample, shared-memory/FIFO read, ingest call, cursor update or publication is introduced.

Each window retains12 events: the first four and the latest eight if it overflows, with exact total/omitted counts. It stops at the first observed normal receive idle (stop1) or64 receive observations (stop2). Stop0 with an opening means it is still active, including if a terminal fault prevented more receive work; it must not be called drained. Unknown cursor/header/clock values stay unknown. Separate initial head/tail, per-event tail/unread and early counts allow later analysis to distinguish work inside the initial window from arrivals afterward; subsequent records must not all be called original blockers without that comparison. Early staged records are distinguished from FIFO-tail records. No initial-window payload is read eagerly.

The optional clock is read at one new observer site while a window opens/remains active. It is diagnostic and never a policy input. The added storage, report painting and timestamps can change elapsed handset time; this is observation of the existing policy, not a timing-neutral instrumentation claim. Normal transport I/O and wire are compared in actual Fake/Owner replays with the group policy enabled, including two pending-RX admissions, continuation and genuine receipts. Test clocks are not a hardware deadline benchmark. Both Adapter constructors initialize the observer; the existing validated transport reset clears it only after successful reset.

## RULESET QUEUED RX

The panel shows error/IPA/PD/WLAN/WLFW/ruleset count, then two blocks, R2 and R3:

- Queue/publication/processed-close/completion clocks, peer and original reservation low word. The retained report join uses the full opaque handle; printed numeric IDs alone are not authority.
- Veto clock, initial unread bytes, early count, tail, head, and packed count (`total` low16, `omitted` high16).
- The inherited group flags/command/result packs, veto tag, window stop and active indication. Group flags and result have the same legend as [the previous panel](sunfish-ruleset-queued-writer.md). The settled close flag is not a group-entry timestamp.
- Up to12 two-line receive entries. First line: clock, tag, GLINK command, channel, parameter, copied record byte length, tail, unread. Second line: QRTR type, source port, destination port, exact DEL_CLIENT node/port if decoded, early count. `FFFFFFFF`/`FFFF` mean unknown/unavailable. Parameter interpretation depends on command; it is not always an intent ID. A continuation chunk cannot independently claim an initial QRTR header or exact close.

The footer retains ELF queue/publication/completion/body match/credit, original DATA/final-ACK completion/close, EFS completions/closes, both reply-read/receipt-visible clocks and receipt/unparsed/omission counts. This provides the outcome alongside the earlier blocker. The long receipt delay and WLAN startup remain unresolved; no source claim implies this diagnostic fixes them.

## Offline verification and manual boot

The original parent artifacts remain immutable. Source normalization recovers the exact parent production sources outside observer/display additions and the equivalent helper-result local used to clear the observer arm on failure. Production Core and the reused writer helper are unchanged. Tests cover actual pending-RX capture and normal continuation, absent/no-veto, clockless, partial/header completion, validation faults, exact-close versus early/partial metadata, bounded opening/tail retention, inherited grant/credit/backpressure/fault handling and the actual physical renderer. Functional removals of arming, event hook, copied header and bounded stop must fail. Full existing removal controls and capability/stack/boot/SDK/payload audits remain required before readiness.

Private profile: `.cache/sunfish-native-wifi/private/native-ruleset-queued-rx-v1`. The final private manifest is readiness authority. For the next cold temporary boot, power fully off and enter bootloader fastboot, then run:

Candidate image:69,017,600bytes, SHA256 `5c0eeb85149a8890517c4ae19b10869c960a65ec9cead2f5b3d8fc48e65454a6`. The selected native stack audit leaves503,152bytes in the five-MiB mapping, above the262,144byte required headroom. This excludes TLS, indirect calls and other descendants and is not whole-program worst-case certification. Actual Owner/IRQ/Core suites pass789/824/337 tests, with783 in the immediate-parent Owner suite; Owner/IRQ retain one existing ignored case each.

```sh
cd /Volumes/untitled/sel4-personal-os &&
"$HOME/Library/Android/sdk/platform-tools/fastboot" -s 02281FQC200058 boot \
  .cache/sunfish-native-wifi/private/native-ruleset-queued-rx-v1/fastboot.img
```

Wait at least one minute and photograph the complete **RULESET QUEUED RX** panel. Two overlapping close-ups are useful for the small header lines. No device commands run automatically.
