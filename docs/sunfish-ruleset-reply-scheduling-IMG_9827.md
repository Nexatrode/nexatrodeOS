# IMG_9827: same-peer admission wait and ready replies behind control turns

Settled **RULESET REPLY SCHEDULING**, associated by delivered command/title with source `278328bd230ef077f13acb6e4a366716ba9f1ded`, temporary image SHA256 `0b94753fbaf3dd08f41fdf8182e7e95e4bcf49caa281ba3b00197342e057bda0`. This is not an independently measured handset image hash. Original HEIC, readable JPEG/crops, all summary fields, all nine selection records and executable arithmetic are retained separately in `native-ruleset-reply-schedule-v1/device-result/`. All212 original delivery artifacts were reverified unchanged. No device command, new build or scheduling change was performed for this analysis.

Both original reports are bound. Ruleset2 is peer21/reservation15/remote intent1; ruleset3 is peer23/reservation17/remote intent3. Both StartupRead flagsBF and timeout1000ms. Four ruleset requests, no ruleset omissions, exact receipt mask3; global accepted RX94/committed TX123. The two selection histories have no omitted middle records or incomplete results. Their sampled state and exact chosen operations are therefore available for all five/four recorded passes, rather than inferred from aggregate counters.

## Admission and publication are now separated

| Interval | Ruleset2 | Ruleset3 |
| --- | ---: | ---: |
| Fresh request-visible → accepted | 21.604ms | 199.555ms |
| Accepted → dispatched | **55.667ms** | **55.231ms** |
| Dispatched → normally queued | **328.317ms** | **18.399ms** |
| Admission attempts / FlowBusy / NoCapacity | **3 / 2 / 0** | **1 / 0 / 0** |
| Queued → published | **310.473ms** | **389.127ms** |
| Accepted → published | 694.457ms | 462.757ms |
| Published → observed modem read | 6.160ms | 6.151ms |
| Publication before processed close | 552.495ms | 4,977.795ms |

Ruleset2 ACCEPT/DISPATCH/QUEUE/PUB/READ/CLOSE are `00F403D0 / 00F4DD43 / 00F9DFC0 / 00FE9C89 / 00FEB499 / 01070AB8`. Ruleset3 is `01086642 / 01093E01 / 010985E0 / 010F75E7 / 010F8DEE / 015B6A6A`.

The first ruleset is also peer21, original reservation13/local port5003. Its real completion is `00F8C021`,310.353ms after ruleset2 acceptance; ruleset2 queues73.631ms afterward. The original reply to that destination remains a normal admission constraint while live. The two observed FlowBusy failures and this same-peer identity confirm an admission wait, rather than a full eight-slot pool. Individual failed-attempt clocks/blocker snapshots are not printed, so do not assign every microsecond of the328.317ms to a particular failure or assert which exact attempt saw which packet. The ordinary source predicate can retain a destination for transport/QRTR ownership conditions; a client close is not permission to release it.

Ruleset3 has no FlowBusy or NoCapacity failure. Its55.231ms acceptance→dispatch plus18.399ms dispatch→queue account for only73.630ms before admission. Its dominant remaining host interval is after normal queueing. The current partition must not be replaced with another generic same-peer or full-pool explanation.

Compared with IMG_9824, ruleset2 acceptance→publication is272.715ms shorter (967.172→694.457ms), while ruleset3 is34.076ms longer (428.681→462.757ms). The new build changes observation/display, not scheduling; these separate boots do not isolate a performance improvement caused by a policy change.

## What actually took the writer turns

Ruleset2 records five selection points, all successful callbacks:

| Selection clock | State mask | Selected operation |
| --- | --- | --- |
| `00F6C40B` | 0060 | Grant ACK; target not yet queued, ready credit present |
| `00F9201C` | 0040 | Advertisement; target not yet queued, ready credit present |
| `00FB63E8` | 005F | QRTR credit DATA, selected kind1; exact target queued, fitting and ready |
| `00FCB881` | 001F | RX_DONE; exact target queued, fitting and ready |
| `00FE0CC9` | 081F | Exact target DATA, kind6/peer21/reservation15 |

FIT3/READY3 out of five does **not** mean two queued attempts lacked buffers: the first two selection points precede admission and have no bound target transmit. All three sampled queued selections have a fitting remote buffer and pass the existing readiness selector. The first such point is99.368ms after queueing; the credit and receive return take the two intervening turns. Ready-credit selection→RX_DONE selection→target selection gaps are87.193/87.112ms, and target selection→publication is36.800ms. The total queued→publication is310.473ms. There are no WouldBlock, uncertain, follow-up rejection, idle or outbound-intent-request results.

Ruleset3 records four selection points, all fitting/ready and successful:

| Selection clock | State mask | Selected operation |
| --- | --- | --- |
| `010ADA3C` | 003F | RX_DONE |
| `010C35E7` | 003F | Advertisement |
| `010D91D4` | 003F | Grant ACK |
| `010EE622` | 083F | Exact target DATA, kind6/peer23/reservation17 |

Its first selection occurs87.132ms after queueing. Subsequent selection gaps are89.003/89.069/87.118ms, followed by36.805ms from exact selection to publication. These add to389.127ms. There is no sampled buffer-fit/readiness failure, credit turn, blocked callback, uncertain callback, restricted-follow-up rejection, idle result or outgoing intent request in this history.

These are **Core selection-point clocks after the normal prelude**, not Adapter callback-entry clocks or exclusive CPU costs. Selection-to-selection elapsed time includes prior publication work, receive/service/runtime/painting and the next prelude. Selection-to-publication also includes record construction, callback and Core bookkeeping. The page cannot assign the gaps exclusively to any one operation. It samples no fitting-buffer state at queue time; the first sampled ready selection is not proof that the buffer was unavailable before it.

The grant-related records have no printed intent ID or ACK parameter. Their order is visible, but adjacent advertisement/ACK records must not be bound to a particular incoming grant request from this page alone. In particular, the grant-pending bit remains set on later selections; do not claim it represents one unchanged request across the entire interval. Existing actual-buffer/grant ordering and credit ownership checks remain required.

## Later receipts and Wi-Fi outcome

Both replies are consumed promptly once published, but the long later receipt delay remains:

| Receipt interval | Ruleset2 | Ruleset3 |
| --- | ---: | ---: |
| Observed reply read → receipt first visible | **7,196.203ms** | **6,091.990ms** |
| Receipt first visible → matching Core completion | 306.204ms | 566.312ms |
| Matching completion after processed close | 6,956.072ms | 1,686.658ms |

Both receipts first become visible at `016C82C4`; actual completions are `01712EE0 / 017526EC`. Successful callback and observed consumption do not establish remote application acceptance. Derived first-visible→reply-read elapsed is722.221/668.463ms, allowing microsecond conversion rounding. The actual timeout option is1000ms, but the remote application start/last-absent request bound is not printed here; these observations do not prove an application deadline was met.

First ruleset completion precedes close by936.599ms. Both EFS completions precede their close in this boot, by1,002.314/699.120ms; the second EFS late-return result from IMG_9824 must not be imported here. Conversely, this success does not guarantee the next boot's EFS timing. The original first write sent DATA; its final ACK completes88.978ms before close and10,020.853ms before ELF publication.

ELF queue→publication111.685ms, publication→read6.169ms, read→Core completion921.024ms, body match1, eventual credit mask7. IPA complete1, registration1/driver1/publications4/accepted response1/no pending ID; RAM MCFG write1/file length1, unparsed0. **PD7FFFFFFF; WLAN RRQ0; WLFW servers0.** No WLAN startup milestone advanced.

## Next offline target

The useful remaining host target is the ready queued replies waiting through ordinary control publications and roughly87–89ms between selection points. Reuse the existing checked writer/service replays to evaluate a bounded group of ordinary turns after real admission, preserving fresh RX vetoes, advertisement-before-ACK, QRTR credit priority, exact original target binding and the blocked-write fallback. Do not bypass same-peer admission, cancel a published predecessor, or remove validation to obtain a shorter number.

This page identifies the operations that went ahead of the replies; it does not certify a safe new scheduling change, explain the private modem's six-to-seven-second receipt delay, or establish that reducing the host delay alone will start WLAN. No unchanged rerun or additional Pixel command is needed to interpret this result.
