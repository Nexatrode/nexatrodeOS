# IMG_9824: corrected request bounds and pre-acceptance work

The settled **RULESET INGRESS COSTS** photo is associated with delivered source `1e18355cea18aeb031238de427920aa9ea258829` and image SHA256 `494e0595edfb2089517f71af7142dcbc449ea3b6f2a2a5613bb479cbd4c9b286`, by the supplied command and panel title. This is not an independently measured handset image hash. Original HEIC, readable crops, complete summary rows, both frozen eight-entry contexts, executable arithmetic, derived results and hashes are preserved separately in `native-ruleset-ingress-window-v1/device-result/`. All193 immutable delivery artifacts were reverified unchanged. No device command, new build or scheduling change was performed for this interpretation.

## Fresh timing replaces the withdrawn IMG_9823 inference

Both requests have flags0xD: original report bound, fresh arrival bound and work difference, without cached early input. Missing timing, arrival loss and continuity breaks are all zero. Their original reservations are0x15/0x17, peers0x21/0x23, remote intents1/4. History evictions14/22 do not invalidate these retained exact spans. The legacy arrival source is explicitly disabled. This establishes usable final-record visibility bounds in this boot; it does not rehabilitate the old frozen-history timings.

| Interval or successful work | Ruleset2 | Ruleset3 |
| --- | ---: | ---: |
| Last-absent → first-visible bracket | 18.951ms | 18.934ms |
| First-visible → acceptance, printed elapsed | **21.540ms** | **199.483ms** |
| Successful validation checks | 2 | 20 |
| Measured check time | 12.202ms | 122.380ms |
| Status / cursor / acquire stages | 3.694 / 3.700 / 4.808ms | 36.879 / 37.337 / 48.162ms |
| Remaining elapsed time | 9.338ms | 77.103ms |
| Acceptance → reply publication | **967.172ms** | **428.681ms** |
| Publication → observed modem read | **6.130ms** | **6.131ms** |
| Request first-visible → observed reply read | 994.843ms | 634.295ms |
| Reply read → matching receipt first-visible | 6,819.026ms | 5,749.258ms |
| Receipt first-visible → Core completion | 388.830ms | 794.145ms |
| Core completion after processed close | 6,661.867ms | 1,431.325ms |

The explicit elapsed and separately converted absolute timestamps can differ by1us; independently floored stage sums can differ from the combined check total by2us. The arithmetic checks allow only these rounding differences. Checks consume about56.6%/61.3% of the measured intervals, approximately6.1ms each. Counts mean successful normal Ring validations, not packets or individual page-table scans. Remaining elapsed includes other I/O, service/runtime/display work and gaps; it is not exclusive CPU attribution. The discovery sample itself and the target RX acceptance are excluded, as documented in the [observer design](sunfish-ruleset-ingress-window.md).

Ruleset2 has no other accepted RX or committed TX operation in its measured pre-acceptance interval. Its eight preceding context records mostly precede first visibility, and must not be assigned as work inside that interval. This rules out the claimed seconds-long pre-acceptance backlog as a basis for the next scheduling change.

## Ruleset3's 144-byte prefix is accounted for

The frozen context and category counters agree on two accepted GLINK DATA records and two outgoing operations after discovery, before target acceptance:

| Timestamp | Record |
| --- | --- |
| `01028438` | Incoming52-byte intent request, before target visibility |
| `01037396` | Advertise4096-byte buffer0x2F, before target visibility |
| `01038B83` | Target ruleset3 final record first visible |
| `0103DFCC` | DEL_CLIENT node0/port0x22, EFS peer;72-byte GLINK record |
| `0104CF08` | Positive grant ACK |
| `01053B3C` | DEL_CLIENT node0/port0x21, earlier ruleset peer;72-byte GLINK record |
| `01062AA7` | IPA reply, source0x4002→port0x20, QMI response flag2, transaction2/message0x35 |
| `010696BE` | Target ruleset3 accepted |

The two72-byte close records account for the144 bytes ahead at first visibility. The outgoing grant ACK and IPA DATA response match the two TX counters. Message0x35 is `DRIVER_INIT_COMPLETE` in the pinned native Linux IPA profile. These are accepted/committed observations; their timestamps do not measure the entire underlying operation or remote application processing. Grant advertisement still precedes the ACK. The preceding OPEN is channel0xC/name length7; this capture does not print its name, so it cannot identify that channel's service.

The measured122.380ms of checks is substantial, but the page does not resolve the20 checks to individual callers. Existing [caller notes](sunfish-wrq-post-return-callers.md) identify receive peek/commit, writer, admission and service revalidation as possible sources. Reuse those saved observations and exact current code before choosing a bounded optimization; no FIFO or native-domain check can be removed based on aggregate cost alone.

## Receipts and startup outcomes

Both later ruleset receipts first become visible at `0164F344`, long after their replies were consumed, and both Core completions follow processed close. The page identifies host observation boundaries, not when the private modem emitted the receipts or why it withheld them. No new grant/credit causal dependency follows solely from this coincidence.

First ruleset completion precedes close by849.003ms. EFS1 completion precedes close by914.591ms, but **EFS2 completion follows its close by6,543.942ms** in this boot. This is a real later-boot regression relative to the successful pair in [IMG_9797](sunfish-efs-reply-overlap-IMG_9797.md); do not generalize either run to all boots. The current panel does not print EFS2 publication/read/receipt-visibility phases, so it cannot locate that gap.

The original write's final ACK completes89.001ms before its close and8,512.874ms before ELF publication. ELF publication→read is6.109ms, read→receipt visibility1,791.939ms, visibility→completion407.264ms. ELF body match1 and eventual host-credit mask7 remain present. IPA complete1, registration1, driver1, publications4, accepted response1, no pending message. Four ruleset requests, no ruleset omissions, both watched ruleset receipts, MCFG RAM write1/file length1, unparsed0. **PD7FFFFFFF, WLAN RRQ0, WLFW servers0.** This boot establishes corrected attribution, not a WLAN advance.

## Next offline target

The largest remaining measured ruleset2 delay is acceptance→publication967.172ms, rather than its21.540ms pre-acceptance wait. Ruleset3 also spends428.681ms after acceptance. Compare exact dispatch, ordinary queue admission, grant/credit eligibility and writer turns across saved traces, retaining the separate late EFS2 outcome. The incoming52-byte grant and its advertisement are already present before ruleset3 visibility; its ACK and the IPA reply are confirmed intervening work. Do not repeat an unchanged generic arrival probe or infer that the old seconds-long request backlog still exists.

Ruleset2's modem-read clock is994.843ms after first visibility but1,013.794ms after last absence. That bracket straddles one second; this page does not print its actual timeout options or remote start time. It therefore does not prove that an application deadline was met. Offline replay can establish ordering/eligibility and preserve exact wire/ownership checks, not physical elapsed time. No additional Pixel run is needed to interpret this result; a new verified image should follow only a concrete safe change or a remaining exact measurement requirement.
