# IMG_9883 — current ELF scheduling and receive sequence

Settled **ELF SCHEDULING RX**, associated by the requested command and panel title with delivered revision `ec8a1823477a7727335ba8ce085128c7b585e062`, image SHA-256 `adf9f5caaabcdcb9588c4b9921e4c0b457222b9e83379229cf4ce23165d28173`. There is no independently measured handset image hash. All132sealed top-level artifacts were rehashed unchanged; the original HEIC, inspection JPEG and checked literal transcription/arithmetic are in the profile's `device-result/`. The immutable delivery manifest is preserved.

Runtime error0; IPA complete1; ELF complete1;37live services; PD7FFFFFFF; **WLAN requests0 and WLFW servers0**. Current IPA flags1F, registration1, driver1, publications4, responses1, no pending message. No WLAN milestone advanced.

## Admission was short; transaction4 was already published

Reserve used1/exact-match1, window flags15hex, one admission attempt and no ledger omissions. Flags15contain started/admitted/completed, without failed-admission2. The first admission and admitted timestamp are both014E9C75; last failure is unavailable. Queue observation014E9C7Cfollows7us later. This does not establish that the ordinary pool had free slots: the existing reserved capacity was used.

|Exchange|Receive|Queue|Publication|Owner completion|
|---|---|---|---|---|
|Transaction4|01431AD8|01467471|01491E27|0175DA47|
|ELF|014D7AA1|014E9C7C|01610765|01793187|

ELF receive→queue74.203ms, queue→publication1207.017ms, receive→Owner2864.870ms. TX4published285.818ms before ELF arrived, so an unpublished TX4does not explain this boot's wait. Receive-pass end014E2391, registry entry014E23B1, selection014E5404and first/admitted014E9C75partition the short prequeue phase:43.248ms/0.032ms/12.371ms/18.545ms, then7us to queue.

Against IMG_9882, queue→publication is62.966ms longer (1144.051→1207.017), while receive→Owner is158.614ms shorter (3023.484→2864.870). This display-only image changes no scheduling policy. Different traffic, code layout and rendering prevent interpreting these differences as a controlled improvement.

## Fourteen timed writer passes explain the publication interval

Writer first014F824C, last01610749; passes14/timed14/omitted6; flags1mean finished, not active or regressed. Timed pass total519.141ms and maximum inter-pass gap135.360ms. These are whole writer-pass scopes, including selection/checks/callback work; they are not pure MMIO or callback durations.

The queue→publication interval reconciles as58.832ms queue→first +519.141ms timed passes +629.016ms calculated inter-pass gap residual +0.028ms last→Owner publication =1207.017ms. The gap residual uses the complete aggregate, not a reconstruction of six missing records. Independently converted timestamps/totals can differ by microseconds.

|Retained start/end|Command/kind|Parameter|Result|
|---|---|---|---|
|014F824C /01501303|14/0|45hex|committed1|
|0150E0B1 /0151716F|14/0|45hex|committed1|
|01523E47 /0152CEDE|14/0|45hex|committed1|
|01539072 /01542FE3|14/0|45hex|committed1|
|015DE9FD /015E7ADB|6/0|46hex|committed1|
|015EC369 /015F5457|6/0|50hex|committed1|
|015F9CD6 /01602D8F|9/1|remote6|committed1|
|01607647 /01610749|9/4|remote7, transaction5|committed1|

Commands14and6are reusable and ordinary receive-buffer returns. The last two records are QRTR credit and exact ELF DATA. All retained flags have fitting1; the final also has exact-ELF2. Six middle passes are omitted, so this is not the complete packet order and their individual choices/results are unknown.

All14ordinary priority observations hit gate2: an intent ACK was pending. Borrowed/grant gates are0/10/1/1/0/0/0/0/0/0/1/1: ten denial-state exclusions, one missing-backing exclusion, one no-yield exclusion, one credit-priority exclusion, then one selected opportunity. These are first-predicate observations, not ten ACK packets or a complete duration attribution. ACK statistics are sent1/blocked0/returns-ahead10/ads-ahead1/max-age1140.777ms. Individual advertisement and ACK timestamps, and the exact return which provided backing, are not displayed.

The existing queued handoff did run: arm014E9C7C, entry014E9C7F, end0159474E, flags0F, RX8/TX7. Its duration is699.087ms; flag10hex is absent, so ELF was not fully published when that handoff returned. This rules out a missing handoff, not the work inside it.

## Modem read was quick; completion processing was much later

ELF's88-byte transaction5uses remote intent7. FIFO arm0161075Ahas unread0, finished1, history evictions0. Observed modem consumption01611FA0is6.203ms after publication. Matching RX_DONE is last absent0166BFC4and first visible01670A66:368.676–387.782ms after that consumption sample. Normal Core completion0178E922follows first visibility by1171.132ms; Owner01793187follows18.533ms later. Publication→Owner is1583.650ms.

All12accepted RX records are retained, with no producer/display omissions, parse failures, clockless headers or overflow. The sequence is:

1. 128-byte QRTR DATA, peer49hex→local5000hex, local intent51hex.
2. An8-byte GLINK intent request for108bytes.
3. Another128-byte QRTR DATA, peer49hex→local5000hex, local intent52hex.
4. Eight8-byte RX_DONE_W_REUSE records for IDs0,1,2,3,4,5,10hex,6.
5. The matching8-byte ELF RX_DONE_W_REUSE for ID7.

The matching record begins at cumulative byte328(148hex); subtracting192bytes ahead locates prefix start136(88hex), exactly after the first DATA and intent request. Thus the visible prefix is the second128-byte DATA plus eight returns64bytes. No DEL_CLIENT appears in this complete publication-to-completion journal. The TFTP opcode/filename is not displayed and must not be inferred from QRTR DATA or these ports. Sample stamps are successful sample START, not arrival, decode or tail-commit times.

Post-publication checked IO accumulated status235.503ms/126calls, cursor235.542ms/126, read93.420ms/50, control596.753ms/267:1161.218ms and569outer operations. TX journal totals12records with4omitted headers. The IO scope starts at publication and ends at the last accepted record, before its physical tail update; it is wider than the visibility→Core interval. These checked-operation elapsed scopes include overhead/interleaving and are not bare-fence costs or an exclusive partition of the1.171seconds. No validation or FIFO order can be dropped on that basis.

## Existing work to reuse

IMG_9869had a different136-byte receipt prefix (DEL_CLIENT72 + eight returns64), and an unpublished TX4admission delay; neither should be copied onto this boot. IMG_9873already identified repeated reusable-return→new-RX cycles and showed why additional ACK attempts against newly nonempty RX cannot bypass the normal receive gate. Its positive-ACK/RX-veto snapshots are distinct from the ten denial-state observations here.

The current offline target is the normal receive/service work between these writer passes and the pending-grant/return sequence, using the saved replays and validation-cost evidence. The current panel establishes that the handoff ran and the modem read ELF promptly. It does not recover the six missing middle writer choices or the pre-publication RX identities. Repeating a generic grant-fit/ACK-attempt probe is not justified by this result. No additional Pixel command is needed to start the offline comparison; no next image has been built from this capture.
