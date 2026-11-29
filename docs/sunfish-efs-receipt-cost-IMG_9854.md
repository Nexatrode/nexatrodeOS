# IMG_9854 — EFS completes before close; prearm delay scales with operation count

The settled **EFS RECEIPT COST WINDOW** is associated with sourcee55c598d and imageSHA2566606ac3d09cb9a95b47b38b60c26823b1b04efeaed4db6f31aca870df5096cf7 through the supplied command/title, not an independently measured handset hash. Error0, IPA1, live37, PD7fffffff, WLAN RRQ0/WLFW0. Original HEIC, readable full-resolution crops, all27 rows, arithmetic and association are private under `native-efs-receipt-cost-window-v1/device-result/`. The delivery manifest stays immutable. No device command ran during analysis.

## Both EFS receipts completed before close

Both replies are peer0:22, TFTP ERROR opcode5/code1,19bytes, local port5002, first-attempt admissions. EFS1 is record12/intent0; EFS2 record14/intent2, both flagsbf. Both windows finished with zero history eviction, retaining their independent bytes-ahead bounds. Publication-to-modem-tail is6.160ms on each directly converted span; subtraction of displayed stamps gives6.161ms because separately converted timestamps round independently. FIFO consumption does not imply application acceptance.

| Event | EFS1 | EFS2 |
| --- | --- | --- |
| Accepted | 00DC3B38 | 00EE1B88 |
| Dispatched | 00E07F16 | 00EEF252 |
| Queued | 00E0C6B2 | 00EF39EB |
| Published | 00E764DA | 00F222FF |
| Observed modem tail | 00E77CEB | 00F23B10 |
| Last receipt-absent | 00F39EFC | 00F39EFC |
| First receipt-visible | 00F3E923 | 00F3E923 |
| Completion processed | 00F69B95 | 00FB4FB4 |
| Client close processed | 0105F1FD | 0105F1FD |

First visibility follows observed consumption by814.136ms for EFS1 and110.099ms for EFS2. Both visibility brackets are18.983ms. At first visibility there are136 and152bytes ahead of the matching receipts. From visibility to processed completion is176.754ms for EFS1 and485.009ms for EFS2 (the latter directly converted span is485.008ms). These elapsed intervals may contain other records and interleaved service work; they are not exclusive CPU measurements.

EFS1 completion precedes close by1005.160ms; EFS2 by696.905ms. Publication-to-completion is997.051/601.269ms. VIS_CLOSE and unread-at-close remain unknown because each watch finished before close. RX unread at arm was72/0bytes. No OACK/DATA follows these ERROR1 replies.

This reproduces the before-close EFS outcome and similar receipt-processing durations in [IMG_9847](sunfish-elf-release-fifo-IMG_9847.md), and the prompt second-receipt visibility from [IMG_9797](sunfish-efs-reply-overlap-IMG_9797.md). The7.231second EFS2 completion gap from [IMG_9851](sunfish-tx4-prearm-ops-IMG_9851.md) did not recur. The new run does not retrospectively assign that old gap to the same visibility or processing stage. Completing both EFS replies before close remains insufficient to produce WLAN startup in these boots.

## A credit opens the later ELF slot

First full01643802, last full016D4E44, two full-pool failures. Slot0 frees at016E41CB through a real GLINK RX_DONE. Its opening metadata01370007 identifies a QRTR RESUME_TX credit,52/52bytes, source1:5000→0:22, remote intent0. This owner has no reference-flow reservation: TOKEN/READIDX unknown, EFS1/EFS2 EXACT0 and UNKNOWN1 are appropriate. Intent0 must not be rebound to the earlier EFS1 reservation. Both EFS completions precede the first full snapshot by7.183/6.875seconds; they are no longer outstanding owners of that pool.

ELF RX0148DBC2/Q016FD7C7/P01718A71/D017FA3E4. Receive→queue2554.885ms, partitioned by displayed stamps into1545.426ms before transaction4 publishes,247.662ms publication→first full,657.865ms first full→release and103.932ms release→queue. First admission attempt0149FA35 is reason1/gates19; five attempts have no omissions. The first-free retry still commits normally. Queue→publication111.273ms, observed modem consumption6.123ms later. ELF receipt first-visible017596E3 has168bytes ahead, with658.689ms before normal processed completion; no history eviction. Original final ACK00D98604 precedes ELF. ELF completed1, WLAN/WLFW remain0.

## More checked work accounts for the slower prearm window

Transaction4 RX01421EF2/Q0146C25A/P01607094/D017978FC. Queue→publication1683.002ms. Queue observation0146C258→first-arm015B3D94 is1342.267ms on the direct span,1342.268ms by displayed-stamp subtraction. I/O occupies1327.018ms;15.249ms remains outside those measured calls. Prearm passes13, first gate3/flags121e, first committed choiceFFFF0005/parameter1, two converted arms. Only first-choice/lifetime evidence is retained; these fields do not reconstruct every control identity.

| Checked category | Calls | Total ms |
| --- | ---: | ---: |
| Status | 151 | 279.468 |
| Cursor | 151 | 279.794 |
| Reads | 56 | 103.768 |
| OTHER, enclosing total | 299 | 663.987 |
| Barriers, within OTHER | 249 | 571.148 |
| Writes, within OTHER | 13 | 24.159 |
| TX-head stores, within OTHER | 13 | 24.148 |
| RX-tail stores, within OTHER | 11 | 20.410 |
| Notify, within OTHER | 13 | 24.119 |

All657 calls reconcile. Four outer categories sum1327.017ms,1us below combined; OTHER subcategories sum663.984ms,3us below OTHER. MATCH1 establishes exact raw-tick partition. BARRIER is8B70C, not8870C. No unclassified time/calls remain. The displayed counts exhaust OTHER, leaving no RX-length calls in this combined-cursor path.

Compared with IMG_9851, calls increase129→657 (5.093times) and measured I/O262.146→1327.018ms (5.062times). Average checked-call cost is2.020ms versus2.032ms; barriers average2.294ms versus2.305ms. The same order of per-call cost accompanies much more checked work. This supports examining operation count and traffic interleaving rather than assigning the larger total to a slower individual validation. It is not a controlled benchmark, a diagnosis of every call's necessity or proof that all extra work is avoidable.

Source arithmetic accounts for249 barriers:151 sample acquires,13 pre-head releases,11 pre-tail releases and26 notify pairs give201 paired calls;11 receive-read acquires,11 post-tail completions and26 write release/completions give48 plain calls. This is compatible with the aggregate151 samples,13 committed writes and11 consumed records. The photo does not identify those records or prove a unique per-call chronology. Existing metadata/source, generation/identity/fault and readback boundaries remain required; deleting barriers or retiring published replies at close is unsupported.

The useful next offline target is what receive/control work and writer eligibility produced those151 samples and13 prearm passes before transaction4 publication, using saved replays and existing bounded header/gate histories. Do not repeat EFS serialization or assume the credit occupying the later pool was an EFS response. No further Pixel command is needed to interpret this panel or begin that review. No new image is claimed ready by this evidence note.
