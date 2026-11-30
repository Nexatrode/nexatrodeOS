# ELF Queue and IO Costs

IMG_9863 queued ELF in73.411ms but waited1,172.406ms to publish. Transaction4 had published282.653ms before ELF arrived, so its earlier unpublished-predecessor wait cannot explain that boot. The modem read ELF about6.096ms after publication; Core processed its visible completion788.741ms later. The120-byte prefix was a DEL_CLIENT for node0/port49 and six genuine buffer returns. WLAN/WLFW remained0.

The existing exact ELF writer trace already records writer starts/ends, choices, callback outcomes, fitting/exact-selection flags, priority/grant counters and omissions. It was not rendered by IMG_9863. The saved IMG_9861 trace shows a different204msqueued window with TFTP DATA, an RX_DONE and ELF. IMG_9845 shows a247mswindow with QRTR credit and ELF. Neither recovers the unrendered choices in9863. Current actual Core replays cover twelve blocked writes and retained opening/tail records, fitting buffers, synthetic no-callback follow-up, uncertain publication, clockless/regressed clocks and exact freeze/reset. Their synthetic clocks are not handset deadlines.

The621observed outer operations in9863 consumed1.254476s. The source's category3 includes RX-length reporting, TX writes, TX-head stores, RX-tail stores, barriers/paired observations and notifications. Category2 includes TX readback as well as RX reads. Hence294category3calls are not294packets. Fourteen committed writes were counted, six middle headers omitted. The aggregate does not prove that validation can be cached or skipped across FIFO/epoch boundaries.

This default-off feature inherits `sunfish-elf-tx4-io-work`. It makes no queue, selection, credit, grant, retirement, validation or ordering change. It reuses the existing writer trace and copies existing CPU-side detail totals/calls into the exact published ELF watch. No new clocks or transport IO/observations are added. All previous RX/TX/port49 records remain stored. The additional snapshot is under256bytes. Native layout/diagnostic overhead can still alter timing; this is not a demonstrated speed fix.

At exact normal ELF publication, it stores six existing detail counters and two existing barrier-domain counters. After each normally accepted RX record, including the existing late OPEN path, it copies the latest counters. The genuine generation/session/opaque-request matched Core receipt freezes the existing watch. Reset removes it. A decoded snapshot precedes possible RX-tail/notification failure; it does not certify that later operation succeeded. Invalid sampling/decoding does not append a snapshot. Missing, saturated or regressed values remain `FFFFFFFF`.

The expected title is **ELF QUEUE AND IO COSTS**:

| Rows | Meaning |
|---|---|
|2|runtime error; reserve used; reserve/window exact identity match; window finished (absentFFFFFFFF); cost-watch present; FIFO watch finished|
|3|ELF receive/queue/publication/Owner completion; receive-to-queue and queue-to-publication|
|4|first/last writer; accumulated timed writer duration; max inter-call gap; queue-to-first; last-to-publication|
|5|writer passes/timed/omitted; finished/active/regressed bits0/1/2; publication calls/mask|
|6–9|all8ordinary priority and12borrowed/grant gate counts; ACK sent/blocked/return-ahead/advertisement-ahead counts; these are gate observations, not packet counts|
|10|ACK max age; published QMI transaction/bytes; FIFO arm; FIFO finished; history evictions|
|11–12|8existing writer records, four mini-lines per row: start/end,full16-bit command,kind,flags,full16-bit transaction,parameter,result|
|13–18|publication-to-accepted-Core-RX snapshot deltas: RX-length,TX payload,TX head,RX tail,barriers,notification; each row is elapsed microseconds and call count|
|19–20|existing before/after barrier-domain elapsed/call deltas; subsets already included in barrier/control scopes, not added to totals|
|21|outer control duration versus six-detail sum; outer control calls versus six-detail sum; absent/invalid inputs stay unknown|
|22|modem-read observation; receipt last absent/first visible; bytes ahead; Core/Owner completion|
|23|FIFO arm/unread/remote intent/finished; RX count/omissions|
|24|first retained DEL_CLIENT sampleSTART,node,port,actual bytes,ordinal; RX clockless count|
|25|four outer duration categories; sum of four call counts; sum of separately converted durations|
|26|four outer call categories; committed TX count/omissions|
|27–28|IPA/PD/WLAN/WLFW/live services/ELF completion; current IPA flags/registration/driver/commits/responses/pending message|

Writer records retain first4/latest4 and explicitly show omissions; unknown record fields areFFFFFFFF. Command0/result0 is an existing synthetic no-callback marker, not a packet. Flags: fitting1, exact ELF selection2, blocked4, uncertain8. Callback result0none/1success/2WouldBlock/3Uncertain. Fields are not packed together or truncated. Timed writer sums exclude untimed calls and gaps; `regressed` prevents treating them as a complete reliable timeline. Publication counters are a separate scope from these eight callbacks.

The IO detail snapshots cover the same arm-to-final-accepted-RX scope as the parent outer counters. Each category excludes operations outside enabled profiling. The TX packet itself precedes arming. The final matching RX-tail store and later Owner work are outside the final accepted-RX snapshot. Elapsed operation scopes include validation and runtime overhead, not exclusive CPU or radio airtime. Before/after barrier-domain samples are nested subsets. A watch-present flag does not certify available counters. Omissions and FIFO history evictions limit chronology/appearance claims.

Validation:827Owner,883IRQ and356Core executions pass (2,066total; one existing ignored private-loader comparison in each Owner/IRQ suite). Six fresh producer/native-getter/actual-adapter counterexamples and four physical-renderer controls reject as intended. The native counter getter is compiled directly from its source and tested with a clock function that panics if called. Both physical framebuffers render identically. Selected nested stack headroom363,680bytes against262,144required, with the exclusions above. The independent review found no Critical/Important issues.

Deferred minor display notes: an absent record renders eightFFFFFFFFfields, while a retained choice without a QMI transaction preserves the16-bit0000FFFFsentinel; the guide wording could distinguish these more explicitly. Initial row clearing also duplicates the per-row clearing and can be removed in a later display change. Neither note changes protocol checks.

Packed verification: authenticated boot layout, complete compiled text in loader, compressed/wrapped payload,304fresh negative capability mutations, and pinned SDK/whole loader/CapDL/report reproduction pass. Actual packed archive has8Normal-NC capabilities across24,581objects. Private profile `.cache/sunfish-native-wifi/private/native-elf-queue-io-costs-v1`; image69,042,176bytes; SHA256 `9054c899a2bc752103bef0a8f8f443e2d84a30c29e10b782830d7fb55b56970d`. No device command ran; the image awaits a manual cold temporary boot.
