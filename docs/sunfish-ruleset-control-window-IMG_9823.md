# IMG_9823: requests visible seconds before acceptance; later grants span close

**Offline correction, November28:** the request-arrival interpretation in this original title and the first table is withdrawn. The new capture queried `registration_rx`, whose head history can stop updating after registration and the original writer's close. Passing a later unread count to that frozen history can map a new record to an old span. An actual Adapter replay reproduces this alias. Consequently rows3/5's request absent/visible clocks, and every derived request-visible→accept/publication/read interval below, are **unreliable**. They do not establish a1.760/3.028second pre-acceptance backlog. The opaque request/reservation binding was correct; the temporal history source was not. The separate reply-consumption/receipt watches, accepted/publication/close clocks, retained control records and WLAN/WLFW outcomes remain usable. The replacement [live ingress measurement](sunfish-ruleset-ingress-window.md) disables the legacy arrival source, continuously samples its own already-validated RX-head history and checks its freshness before lookup. Original photos/arithmetic are preserved as historical evidence, with this correction taking precedence.

**Replacement physical result:** [IMG_9824](sunfish-ruleset-ingress-IMG_9824.md) measures fresh waits21.540/199.483ms, with no lost arrival bounds or continuity breaks. Its current-boot analysis supersedes the withdrawn request-backlog interpretation and next-target recommendation below.

The settled **RULESET CONTROL WINDOW** photo is associated with source `7ec14b579b8d97708b47c978ef6fd98ab1c4469d`, temporary image SHA256 `b0b287d124e9026dc22e0c2402aaecb4197c55d7d04fad3b79d679be651c99df`, by the delivered instruction and panel title. This is not an independently measured handset image hash. The original HEIC, readable JPEG/crops, summary rows, explicitly partial selected-control transcript and executable arithmetic are retained separately in `native-ruleset-control-window-v1/device-result/`. All176 original delivery artifacts were reverified unchanged. No device command or new image build was performed for this interpretation.

## Earlier receive delay is now measured

Ruleset2 is peer22/reservation15/remote intent0; ruleset3 is peer23/reservation16/remote intent2. Both original final request records map to the same RX-history span: last absent `00D6682D`, first visible `00D6B1B6`, an18.825ms bracket. The full opaque request handles bind this observation before admission assigns the original transport sequence; the display joins the complete sequence. These are final-record visibility bounds, not modem generation times or the first fragment's arrival.

| Interval | Ruleset2 | Ruleset3 |
| --- | ---: | ---: |
| Request first visible → accepted | **1,760.126ms** | **3,027.814ms** |
| Accepted → reply publication | 456.418ms | 385.644ms |
| Publication → observed modem TX-tail crossing | 6.158ms | 6.100ms |
| Request first visible → observed reply consumption | **2,222.702ms** | **3,419.558ms** |
| Observed consumption → receipt first visible | 6,927.220ms | 5,730.364ms |
| Receipt first visible → exact Core completion | 188.652ms | 502.534ms |
| Exact Core completion after processed close | 6,399.298ms | 1,166.778ms |

Ruleset2 ACCEPT/PUB/TAIL/RXVIS/DONE/CLOSE are `00F18D34 / 00F88416 / 00F89C24 / 01624F98 / 01653084 / 01038B42`. Ruleset3 is `0104E51C / 010AC788 / 010ADF5C / 01624F98 / 0169FA9E / 01582CE4`. Both receipts arrive after processed close. The modem consumes each reply promptly once published, but the accepted→publication interval hides a substantially longer earlier receive/dispatch delay. This changes the useful next comparison from another generic late-reply writer turn to the work done while those original requests were already visible.

This page does not print the actual request options or an application deadline. Do not import a timeout option or clock from another boot. The measured intervals establish elapsed delays, not exclusive CPU accounting, application rejection, or the private modem worker's exact reason for withholding a receipt.

## What the retained grant/credit records establish

The window records212 entries:92 accepted RX and120 successful checked TX. It retains64 and explicitly omits148 middle entries. The retained prefix ends with an incoming108-byte grant request at `00DBC288`; the retained suffix starts at `014DA6CB`,7,464.003ms later. Therefore this photo cannot establish when that exact earlier request was advertised/ACKed, or certify all intervening credits before either close. Equal request sizes do not bind requests across this missing interval.

Within the continuous retained prefix, the first108-byte request at `00C187CF` is followed by advertisement24 at `00C703C9`, then a positive grant ACK at `00C7DAD0`. These precede the original write's OACK, DATA, final ACK and close, and both later ruleset closes. This early grant path is not missing.

Within the continuous retained suffix:

| Event | Same-clock timestamp | Observation |
| --- | --- | --- |
| Advertise buffer50,4096bytes | `0157C139` | 27.563ms before peer23's processed close |
| DEL_CLIENT node0/port23, using intent50 | `01582CEB` | Header recorded7us after Core close `01582CE4` |
| Positive grant ACK | `01591AEB` | **60.935ms after** peer23 close |
| Next108-byte request | `01597F1C` | Begins the next retained grant sequence |
| Locator QRTR RESUME_TX, source4003→port9 | `015C19FC` | **257.304ms after** peer23 close |
| ELF reply, QMI transaction5/message21 | `015CF0AE` | Successful TX header; exact publication summary `015CF0C8` |
| Advertise buffer51,4096bytes | `015DC6F6` | 280.538ms after the next108-byte request |
| MCFG RRQ from49, using intent51 | `015E32AC` | Accepted before that grant ACK |
| Positive grant ACK | `01600EB5` | 429.977ms after request;147.683ms before ruleset receipt visibility |
| Another108-byte request | `016072EF` | Starts the next retained grant sequence |
| Advertise buffer52,4096bytes | `01623780` | 115.857ms after request |
| Both original ruleset receipts first visible | `01624F98` | **6.168ms after advertisement52** |
| Positive grant ACK | `01661F1A` | **249.730ms after receipt visibility** |

The later advertisement/ACK sequences remain in normal order. The first of these incoming requests is outside the retained suffix, so the advertisement50/ACK sequence cannot be equated with the prefix's request merely because its size could fit. The following two requests/advertisements/ACKs occur in an unbroken retained stream with no intervening new grant request. This is a protocol-order correlation, not a new per-request opaque grant identifier.

These TX timestamps establish successful normal commit/notification, not when the modem read each advertisement/ACK or returned a DATA buffer. The visible DEL_CLIENT/MCFG packets use newly advertised receive intents before the corresponding positive ACK is printed; this alone is not a host advertisement-before-ACK violation. At least one positive ACK and the observed locator credit go out after close. Final ELF credit mask7 establishes eventual completion, but does not give that credit's completion timestamp or prove all earlier credits finished before close.

Receipt visibility shortly after advertisement52 suggests checking receive-buffer/control availability as a possible dependency. It does **not** prove that advertisement caused the receipts. Conversely, waiting for the later positive ACK cannot be necessary for this already-visible receipt arrival: both receipts precede that ACK by249.730ms. The exact late-return cause remains unresolved.

The suffix also retains five QRTR type4 announcements and their actual reusable returns on intent45 over415.051ms. Their service identities are not printed. They occur **after ruleset3 acceptance**, so they cannot be assigned as the cause of its earlier3,027.814ms visibility→acceptance interval. They are relevant to later receive/control work before peer23 close, not a reconstruction of the148 omitted middle entries.

## Startup outcomes and next target

First ruleset completion is1,024.300ms before its close. Retained EFS1/2 completions are781.787/695.114ms before their close. The original final ACK completes88.277ms before close and8,778.393ms before ELF publication. These successful boundaries remain established; do not restart generic first-OACK/final-ACK/EFS-completion probes.

ELF publication→observed tail6.072ms, tail→receipt visibility345.881ms, receipt visibility→Owner completion965.278ms. ELF's visibility timestamp `01624F99` is within1us of the two ruleset receipt observations; these are separate optional observer clock reads, not three independently measured remote emission times. Body match1/credit mask7. IPA complete1, registration1/driver1/publications4/accepted response1, no pending message. Runtime error0, ruleset total4/omitted0, unparsed0, exact receipt mask3. MCFG RAM write1/file length1. **PD7FFFFFFF; WLAN RRQ0; WLFW servers0.** No WLAN milestone advanced.

The next offline target is the service/receive path between the shared request visibility span `00D6682D–00D6B1B6` and the exact ruleset2/3 acceptance clocks. Reuse existing validation-cost, receive/dispatch and EFS notes to determine which records/checks consumed those windows. The broad64-entry view lost that interval to its bounded middle omission; repeating this unchanged capture cannot recover it. Preserve ordinary grant order, QRTR credit ownership, FIFO validation and real receipt retirement. No additional Pixel command is needed to interpret this result, and no scheduling fix is established by these timings alone.

Related notes: [capture semantics and offline source comparison](sunfish-ruleset-control-window.md), [previous receipt boundary](sunfish-ruleset-reply-fifo-2026-11-27.md), [successful EFS pair](sunfish-efs-reply-overlap-IMG_9797.md).
