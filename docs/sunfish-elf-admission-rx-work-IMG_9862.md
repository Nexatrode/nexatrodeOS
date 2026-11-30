# IMG_9862 — unpublished predecessor, then ordered receipt backlog

Settled ELF ADMISSION RX WORK, runtime error0. Associated with deliveredd80cc042/imageSHA2562b618be9cc6f263583b075f260f72ac9daab162236d8e27a90e6b93ca762cdf7 by the preceding manual command/title, not an independently measured handset hash. Original HEIC, full-resolution top/RX crops, readable panel, literal transcription, hashes and checked arithmetic are private in native-elf-admission-rx-work-v1/device-result/. All114delivered artifacts rehash unchanged. No new image or device command ran during this analysis.

## Prequeue is eligibility of an unpublished transaction4

ELF acceptance014D0D93/Q0165DD41/P0168FA15/Owner017E295C; receive→queue1626.030ms, queued203.988ms, publication→Owner1388.359ms, total3218.377ms. This is only1.173ms shorter than9861, effectively the same timing pattern, not a demonstrated performance improvement. Reserve enabled/spent/used1, configured9, full target/window match1, finished1. Three normal admission attempts and three same-pair receipts are retained without omissions; flags1F.

| Attempt | Time | Reason / gates | Transaction3 | Transaction4 |
| --- | --- | --- | --- | --- |
| 1 | 014E2DB5 | same-peer1 /19 | flags3b, intent4 | flags28, no intent |
| 2 | 015A986A | same-peer1 /19 | flags3b, intent4 | flags28, no intent |
| 3 | 0165DD39 | admitted0 /01 | flags3b, intent4 | flags3b, intent10 |

Transaction4 is unstarted/unassigned at both failed checks. By admission it is fully published/assigned, while GLINK completion is still pending, and the existing third-reply allowance admits ELF while both earlier replies remain owned. No reason2/3/4/5 rejection is recorded. USED1 establishes ordinary slots were unavailable at final allocation and the separate record was used; it does not make all earlier1626ms a continuous pool rejection. Gates19 OR multiple-owner1/unpublished8/no-remote10; gates01 alone is not a universal block.

Phases: acceptance→receive-pass-end43025us; receive-end→registry-entry31us; entry→selection12236us; selection→first check18470us. First→second failed check813749us; second→successful check738511us; admission→Owner queue8us. All sum to1626030us. Registry preselection call/run counts are0 because ELF was selected on the first such selection path; this is not proof the later retry gaps had no runtime/service work. The actual transaction4 publication lies after the second failed check and no later than admission. Its exact publication time/selected writer callbacks are not rendered, so the738511us bracket cannot be assigned to one operation.

## The136bytes are now identified for this boot

The decoded journal has12records, no omissions/unknown sample clocks/unparsed headers/overflow, and freezes on the exact completion. Total decoded bytes280(118hex). Record sizes and cumulative ends are contiguous:

| Ordinal | Decoded record | Size | Cumulative end |
| --- | --- | ---: | ---: |
| 1 | GLINK DATA, TFTP RRQ opcode1, peer-port49→local5000, receive intent52 |128|128|
| 2 | GLINK intent request7 for52bytes(34hex) |8|136|
| 3 | GLINK DATA, QRTR DEL_CLIENT type6, control portsFFFFFFFE, receive intent53 |72|208|
| 4–11 | GLINK RX_DONE_W_REUSE14, intent IDs0,1,2,3,4,5,10hex,6 |8each|216–272|
| 12 | Exact ELF RX_DONE_W_REUSE14, intent7 |8|280|

The matching record starts at272; subtract its136bytes-ahead bound to locate prefix start136. Therefore the prefix consists of record3's72byte DEL_CLIENT packet plus records4–11's64bytes of returns. Record1's128byte RRQ and record2's8byte grant request preceded that first-visible tail position. **No late OPEN occurred in this captured journal**; its fixed path remains tested. DEL_CLIENT payload node/port and the RRQ filename are not rendered, so do not infer which client closed or label the RRQ as WLAN firmware. QRTR metadata parsing alone is not TFTP server dispatch acceptance. Current WLAN firmware counter remains0.

The timestamps are latest successful cursor-sample START tags, not decoder-entry/completion clocks. Record3 sample016E9EA2 is15451us after first-visible receipt016E6247. Record12 sample017DC95E is993980us after record3 sample; actual Core matching clock017DE164 adds6150us. These reconcile the1015581us first-visible→Core interval, but the sample spans include validation, runtime interleaving and writes as well as processing the recorded incoming record. They do not prove each buffer return itself costs its whole gap.

## Receipt and I/O partition

FIFO arm0168FA0C has zero unread bytes, remote intent7, finished1 and zero history evictions. Modem-tail016911F5 follows publication by6112us. Matching receipt last-absent016E182D/first-visible016E6247 bounds appearance329272–348242us after observed consumption. Normal Core017DE164 and Owner017E295C leave1015581us visible→Core and18424us Core→Owner. Thus prompt modem consumption is reproduced; ordered host processing of visible bytes remains substantial. This does not authorize skipping the prefix or retiring at visibility.

Existing outer I/O duration counters from ELF arm to record12's post-decode/pre-tail snapshot are status198681us/cursor198897us/RX83658us/TX522228us, sum1003464us. From record3's snapshot to record12 they increase152232/152396/65067/402401us, sum772096us. TX is the largest measured category. These are operation-scope elapsed durations, including their checks, not an exclusive CPU partition of the1015.581ms first-visible interval: snapshot boundaries differ and other host work is outside them. The journal records incoming headers only; it does not identify all outbound writes counted by TX or every validation call.

IPA historical1/current flags1F, registration1/driver1/commits4/responses1, no pending message; ELF done1, live37, PD7FFFFFFF. **WLAN RRQ0 and WLFW0**: no WLAN milestone moved.

Next offline work should replay the transaction4 publication/ELF eligibility handoff and the concrete DEL_CLIENT plus8return prefix, using the existing native validation/I/O notes. The current missing facts are which checks/writes occupy those known intervals, not another generic writer-fit/grant probe. No additional Pixel command or repeat boot is needed to interpret this panel. This boot's exact136byte contents cannot be retroactively assumed for9861's unrendered window.
