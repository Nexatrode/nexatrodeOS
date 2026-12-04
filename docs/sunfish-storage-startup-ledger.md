# Storage startup ledger

This image answers a specific remaining gap after IMG_9920: which startup storage requests the native modem actually made, and whether each reply was prepared, queued, published and returned by GLINK. The offline review already verified seven matching Linux input blobs in the delivered ELF and seven source-derived locator replies. That does not prove physical storage request/delivery identity.

`sunfish-storage-startup-ledger` inherits the complete FAST STARTUP OUTCOME feature closure and selects STORAGE STARTUP LEDGER. The observer retains the first12 validated routed RMTFS requests and first16 vectors across those retained requests. Entries never rotate. It counts every accepted request/vector and explicitly counts omitted ones. A truncated record cannot establish its unprinted vectors. Original firmware, source snapshots, file behavior, FIFO checks, grant order, credit accounting and service scheduling stay enabled.

Capture uses decoded request metadata, a pure lookup of the server's validated handle-to-partition binding, actual prepared replies, successful queueing and existing publication/receipt/control events. It adds no status/FIFO/MMIO/shared-memory reads, extra payload copies or data hashing. Fixed metadata scans/copies and transition clock calls add overhead; handset timing is unmeasured. A phase flag may be present with an unknown clock. `FFFFFFFF` (or all F digits in a compact field) is unavailable, not a timeout or zero. Successful adapter admission sets the queue flag before fallible scheduling. A later scheduling fault cannot erase it. Successful server copy chunks remain recorded even if final validation fails; an uncertain copy that did not increment the server counter remains uncounted.

Live opaque receive handles are cleared from the observer at their real matching GLINK completion, before reuse can bind a new record. Historical records retain their ordinal/route/transaction independently. Completion is accepted only after a successful queue observation; validated Core completion can prove a missed publication phase while leaving that publication clock unknown. Client close is a validated peer/node-port event, not a reply acknowledgement. QRTR flow credit is not labeled a per-reply receipt.

## Panel layout

All values are hexadecimal. Host times are microseconds from native runtime start. These are host observation boundaries, not modem application execution times.

| Standard row | Contents |
| --- | --- |
|2|Runtime error/detail, total requests, omitted requests, total vectors, omitted vectors|
|3|Live IPA flags, pending ID, failed, timeout causes, committed publications, accepted responses|
|4|ELF receive, queue, publication, matching completion|
|5|ELF source-derived body match, completion, exact host credit requested/assigned/completed|
|6|Original WRQ peer, DATA acceptance, final ACK publication/completion, client close|
|7–18|One retained storage request per row, four compact lines per request|
|19|Vector legend and fixed request/vector capacities12/16|
|20–23|All sixteen vector positions, four compact lines per row|
|24|Current last completed RMTFS report: requests/replies/handles/active/message/failed|
|25|Queued/completed locator name masks|
|26|First TFTP request accepted after matching ELF completion: path class/opcode/peer/body bytes|
|27|WLAN RRQ count, PD state, WLFW count, historical IPA completion|
|28|Reminder of the four request-line groups|

Each request's four compact lines are:

1. Ordinal, node, peer port, QMI transaction, message ID, partition, input storage handle, phase flags.
2. Receive, dispatch entry, response-ready, successful queue, observed full publication, matching GLINK RX_DONE clocks.
3. Allocation bytes when applicable, QMI result/error, optional returned value low/high32bits, total vectors, omitted vectors.
4. Client-close clock, write direction, force-sync, successful copy chunks low/high32bits, vector-ledger start index, stored vectors.

Node/port/handle/sector/count/address and each timestamp retain full32-bit words. QMI transaction/message and flags use four hex digits; ordinal uses two; partition/direction/sync use one. Partition0/1/2/3 means modemst1/modemst2/fsg/fsc; F is unknown. Direction0 reads storage into shared memory,1 writes shared memory into RAM shadow. An OPEN has no input handle; its returned handle is the optional result value. An allocation result is the shared physical address. Empty success replies have no optional value.

Phase flags1/2/4/8/10/20/40hex mean received, dispatch entry, response ready, successful queue, publication, GLINK completion, client close. Bit80hex means vectors were omitted. A missing clock does not clear a measured phase. Dispatch is entry into the normal validated server path, not proof of successful data effects. Chunk counts reflect successful bounded server copies; an uncertain failing copy can have effects that are not counted. They are not byte digests or proof that the modem interpreted the data.

Each vector line is request ordinal, zero-based vector index, starting disk sector, sector count and shared physical address. Sector size is512bytes. The successful Linux reference's reads are:

| Partition | Sector | Sectors | Shared address |
| --- | ---: | ---: | --- |
|modemst1|1|1|`fde01200`|
|modemst2|1|1|`fde01200`|
|modemst1|2|4094decimal (`ffe`)|`fde01400`|
|fsc|0|128decimal (`80`)|`fde01000`|

Those follow four opens and a2MiB allocation. They are comparison values, not assumptions applied to the native capture. Peer ports need not be equal between boots. Returned file handles are resolved against the current server's real bindings.

## Stack and verification boundaries

The native runtime has no heap allocator. Fixed inline capture first reduced selected remaining stack to249136bytes, failing the unchanged262144-byte floor. A non-inlined helper now completes the original promotion construction before activation and service execution. Its operation/failure paths match the parent; no operation or guard is reordered. The expanded native frame audit includes that helper, the retained Owner constructor and the capture constructor on the actual opening caller path. Current measured selected headroom is371536bytes in the same5MiB mapping. This is a selected nested-frame regression budget, excluding TLS, indirect calls and unlisted descendants, not whole-program worst-case stack certification.

Offline tests exercise the actual Owner/FIFO/server path, the journal-derived nine-request sequence with exact private inputs, both delayed receipt orders, flow backpressure without effect replay, invalid handles, uncertain copies, overflow, missing clocks, foreign keys, opaque-key reuse and fresh capture. The actual renderer tests all positions, upper-word visibility in physical pixels, unknown/live versus historical outcomes, both framebuffer halves and stale clearing. Functional negative controls remove hooks or break identity/queue/receipt/overflow/result/display/stack behavior and must compile and fail their behavioral tests.

Parent/enabled/disabled complete protocol streams must agree, including the actual nine-request storage sequence, wire bytes, FIFO and storage operations, cursor state and final owners. The minimal Owner without Linux RMTFS must still compile. Parent artifacts remain sealed; inherited policy evidence is identified as inherited, never relabeled fresh. The final image still requires fresh native build,304capability negatives, actual SDK/Normal-NC archive reproduction, clean committed ELF identity, source/image seals and final independent verification. No device command is performed during preparation. A matching ELF reference body is not a captured Linux QMI payload. This is a diagnostic image, not a claim of WLAN startup or working Wi-Fi.
