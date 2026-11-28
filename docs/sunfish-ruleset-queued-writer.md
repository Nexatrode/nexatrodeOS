# Bounded writer group after later ruleset admission

Device result: [IMG_9832](sunfish-ruleset-queued-writer-IMG_9832.md). Both groups entered but stopped at pending RX with zero writes; normal continuation later published both replies. WLAN/WLFW stayed zero.

IMG_9827 separates ruleset2's328.317ms dispatch-to-queue wait (two FlowBusy failures) from its310.473ms queue-to-publication wait. Ruleset3 queues first try and spends389.127ms after queueing. Both are fitting/ready on every sampled queued selection. RX_DONE, advertisement and grant ACK take earlier turns for ruleset3; a ready credit and RX_DONE take earlier queued turns for ruleset2. Selection gaps around87–89ms include ordinary I/O, receive/service/runtime/painting and the next Core prelude; they are not exclusive callback CPU costs. The new increment targets those extra loop gaps, without changing the earlier same-peer admission constraint.

The existing first-ruleset and EFS helpers already provide at most four ordinary checked publications, stopping at fresh RX, backpressure, no remote intent, idle or the first DATA operation. An actual Adapter replay confirms RX_DONE→advertisement→grant ACK→ERROR with the same complete wire and ordered Fake I/O as manually executing those guarded ordinary calls. In a separately modeled credit-priority state, the QRTR credit is selected by the unchanged arbiter and ends the group after one DATA. The target remains queued and later publishes/completes normally. The fairness bits used to construct that test state are test-only; no flow token, receive state, completion or production selector is synthesized. These are modeled valid schedules, not a reconstruction of every omitted handset grant identity or a real-time benchmark.

## Narrow enabled policy

Feature `sunfish-ruleset-queued-turn` inherits the delivered scheduling profile. Compilation alone leaves the new Owner policy disabled. Native runtime explicitly enables it at startup. Separate authoritative policy state retains the first three distinct opaque TFTP handles/peers observed through the existing validated request-event/datagram path for RRQ `/readwrite/ota_firewall/ruleset` on the actual server port. Duplicate notifications for an existing handle do not advance this bounded prefix. It excludes the first request, unrelated paths/ports and the fourth or later request. Each retained handle includes its normal owner/generation identity; numeric intent, peer or diagnostic sequence cannot substitute for that handle.

Only after the exact retained reply passes **normal queue admission**, its immutable bytes equal the existing19-byte missing-file ERROR1, and the pending Owner reply is consumed does the second or third captured request become eligible for one additional group. FlowBusy/NoCapacity get no group and keep their normal response/ownership handling. A known matching client close, a spent opportunity, pending MCFG close cleanup or pending firmware close cleanup excludes it. Successful admission still follows ordinary finish/return, route, capacity, same-peer flow and QRTR checks. No duplicate-overlap rule is broadened and no live predecessor is retired on close.

The group spends its one-shot opportunity before the fallible writer work and reuses the existing `publish_ruleset_error_turn` helper unchanged. Each of at most four calls goes through ordinary Adapter `publish_next` with the fresh validated RX-empty guard and normal arbiter. It neither selects a target transmit directly nor skips older/priority work. Control publications may continue within that bound. The first DATA, including a credit or unrelated reply, ends the group; this deliberately does not lend another attempt past a credit. Pending/arriving RX stops publication, and the real blocked-write/read-notification fallback remains. Unknown/uncertain writes retain normal terminal containment. Idle, missing remote intent and exhaustion of four control operations do not synthesize target progress. The existing scheduled ordinary continuation remains responsible for unfinished work.

The two Owner construction paths initialize this state. It has no separate transport reset bypass; ordinary generation/terminal handling is unchanged and a fresh Owner begins with empty disabled state. No diagnostic flag, timestamp, diagnostic capture index or StartupRead field drives policy. Read-only report joins use the original opaque handle only after the decision. No new production Core Session behavior, shared/FIFO read site, optional CPU-clock site, mapping, capability, server/provider/file behavior or cleanup/retirement rule is introduced. The extra ordinary writer calls do add checked I/O, can publish normal work sooner, and change real execution/painting time.

## RULESET QUEUED WRITER

The child retains the complete parent admission/selection timing layout, including exact reply read/receipt/close, both EFS outcomes, original DATA/final ACK, ELF and live IPA/WLAN/WLFW. It changes the title and three summary rows:

- Row2: error, ruleset count, exact receipt mask, first ruleset peer and original reservation low/high. The initial reply identity remains available for the same-peer admission comparison.
- Row26: PD, WLAN RRQ, WLFW, unparsed control count and ruleset omissions.
- Row28: for ruleset2 then ruleset3, three words each: policy flags, packed group commands and packed group result.

Policy flag bits0–4 mean enabled, exact handle captured/joined, opportunity spent, matching close observed, helper entered. Closed is the state at display time, not a claim that a close was known at group entry. A successful before-close group can therefore show closed later in the settled panel. The separate actual publication/close clocks establish its chronology. A spent opportunity with no helper entry is possible on an earlier validation failure and must not be called a successful write.

Commands are four bytes, earliest in the low byte:6 RX_DONE,5 advertisement,8 grant ACK,9 DATA projection (which can be a QRTR credit or unrelated packet),FF unknown/nonprojected, zero unused. Use the inherited exact selection rows/kind/reservation and publication clock to identify the target; this small command pack alone does not prove target delivery.

The result's bytes from low to high are successful Session writes, RX-veto count, blocked count and stop reason. Stop0 includes exhaustion of four control operations;1 first non-control/DATA;2 pending RX;3 backpressure;4 awaiting intent;5 idle;6 error. Counts saturate at255 for display; actual one-shot groups remain at most four Session writes. No joined policy report gives three zero words. All ordinary parent unknown/clockless/full-reservation display semantics remain.

## Offline checks and readiness

Actual Owner tests cover immediate second/third admission/publication and real receipts, first/fourth/default-off exclusions, clockless scheduling, FlowBusy until a real predecessor return, known/unrelated closes, terminal validation/uncertain errors, a pending-RX one-shot veto with normal continuation, older other-peer DATA retaining its turn and the combined firmware/server-check dispatcher. Actual Adapter tests compare complete guarded ordinary wire/I/O, preserve a credit-first turn and catch fresh RX arriving between validation and head publication. The inherited buffer/ownership/backpressure/fault suites remain required. A policy-disabled child/parent replay verifies unchanged complete wire/I/O for the ruleset/grant/credit/close schedule; it does not claim enabled scheduling has identical timing or fewer validations.

Functional removal controls must fail if the new post-admission hook, capture, enable or first-request exclusion is removed, if it is allowed after rejected admission, if its fresh-RX guard is disabled, or if a credit no longer ends the group. Existing35 controls remain required. Source boundaries recover the exact parent outside the marked policy/runtime/display additions; production Core Session and the reused writer are unchanged. The test-only fairness constructor is explicitly excluded from native builds. The actual renderer preserves all inherited phase/turn values, prints both group outcomes on both physical buffers and exercises absent, blocked, RX-veto and clockless cases.

The native build uses the pinned SDK and existing memory policy. Readiness requires a fresh selected-stack audit,304 rejected capability mutations, eight actual packed NC mappings, complete loader/report/CapDL reproduction, source/private-input pins and a byte-identical committed-source rebuild. The selected stack audit excludes TLS, indirect calls and other descendants and is not whole-program worst-case certification. Original profiles/manifests remain immutable.

Private profile: `.cache/sunfish-native-wifi/private/native-ruleset-queued-writer-v1`. After the final verification manifest completes, manually cold temporary boot its `fastboot.img`, wait at least one minute and photograph the complete **RULESET QUEUED WRITER** panel, including both admission/selection blocks and the bottom group words. This tests whether the opportunities run in a real RX window and shorten publication/receipt delays. It does not establish that the private modem's later receipt delay will disappear, or that WLAN firmware/WLFW will start.

Candidate temporary image: **69,021,696 bytes**, SHA256 `a0c53744c86d4d3d98c05517133b7090b05bcf1ab9a8e60629b723bdf07f02ec`. The private final manifest is the readiness authority. The selected native stack audit leaves575,920bytes, above the262,144byte required headroom in the five-MiB mapping.

After final verification completes, fully power off and enter bootloader fastboot, then run:

```sh
cd /Volumes/untitled/sel4-personal-os &&
"$HOME/Library/Android/sdk/platform-tools/fastboot" -s 02281FQC200058 boot \
  .cache/sunfish-native-wifi/private/native-ruleset-queued-writer-v1/fastboot.img
```

Wait at least one minute for **RULESET QUEUED WRITER** to settle; photograph both phase/selection blocks and the bottom group words. No device action is automatic.
