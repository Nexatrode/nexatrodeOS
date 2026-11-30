# IMG_9869: unpublished TX4 delays ELF; complete receipt prefix identified

Settled ELF STARTUP CHAIN, runtime error0. Associated by preceding manual command/title with maind65f0bcf and imageSHA2561a6553c80b23e14e42fe17c2e08df7cbdd4e9ed6c4489c24dc84ebf2f549df63, not an independently measured handset hash. Raw HEIC, full PNG/crops and literal transcription/arithmetic are private under native-elf-startup-chain-v1/device-result/. All99delivered top-level artifacts remain unchanged; immutable delivery manifest preserved.

## Prequeue: transaction4 is genuinely unpublished at failed checks

Reserve USED1, exact opaque target/window MATCH1, windowflags1F, three admission attempts, no ledger omissions. ELF receive014A439A/queue016314E4/publication016631A8/Owner017B627E. Receive→queue1626.442ms; queue→publication203.972ms; publication→Owner1388.758ms; total3219.172ms. Versus9868's3350.624ms total, this is131.452ms shorter, not a demonstrated scheduling improvement from a renderer-only image.

| Check | Time | Reason/count/gates | Older3 | Newer4 |
|---|---|---|---|---|
|1|014B63B3|1/2/19|flags3B, intent4|flags28, unassigned|
|2|0157CF6D|1/2/19|flags3B, intent4|flags28, unassigned|
|admitted|016314DD|0/2/01|flags3B, intent4|flags3B, intent10|

Flags28 mean reference flow and QRTR-done, without publication/remote assignment. Flags3B add started/fully published/remote assignment; GLINK ownership is still outstanding. Gates19combine multiple predecessors1, unpublished8 and unassigned remote10hex. Unassigned does not establish that no fitting remote intent existed. Transaction3 was already fully published at the failed checks. Once4publishes, the existing third-reply allowance admits ELF while both earlier GLINK owners remain; no fabricated completion or premature retirement is needed.

TX4 receive0140CD42/queue01457682/pub015F48AC/done0178B8A5. Its queue→pub1692.202ms crosses ELF arrival. First→second failed check814.010ms; second→TX4pub489.791ms; TX4pub→admitted248.881ms; admitted→Owner queue7us. The first check follows ELF arrival73.753ms. These partition1626.442ms. The late248.881ms is an additional eligibility-retry/service interval, not proof TX4 stayed unpublished until admission. This repeats the causal pattern of9862 on the current boot rather than assuming the old boot's cause.

## Existing TX4 journal:31headers, but23not displayed

The typed queue→publication work window starts01457678and ends015F489D, ten us before the queue observation and15us before the publication observation. RX13/TX18, producer omissions0, display omissions23. Eight headers shown plus23undisplayed equals31; RX+TX31 also implies no unparsed callback in this finite nonsaturated window. The middle23are still absent from the photo and cannot be reconstructed.

| Retained index | Time | Direction/GLINK | Parameter | Bytes | Meaning |
|---|---|---|---|---|---|
|1|0146C636|TX5|1|16|receive intent advertisement|
|2|01473293|RX9|46|72|QRTR NEW_SERVER4, envelope control portsFFFFFFFE|
|3|01482249|TX8|1|8|positive intent ACK|
|4|01488773|RX7|3C|8|60-byte request|
|28|015CA885|RX7|6C|8|108-byte request|
|29|015D984C|TX6|46|8|receive return|
|30|015E7D25|TX6|50|8|receive return|
|31|015F489C|TX9|10|240|QRTR DATA1, local4003→peer9, transaction4/message21|

No ACK or advertisement is among the complete final four headers after the last108-byte request and before TX4DATA. This does not identify the request's relationship to a later same-sized grant across an unrendered gap. The parameters of nonreusable returns do not by themselves prove which request/context freed capacity. Source permits retained requests to keep ownership after their wire return. Do not discard repeated IDs or assume all received announcements were grant-eligible.

## After admission: three successful callbacks, then correct fresh-grant conversion

Writer count3/timed3/omitted0/finished1, total110561us/maxgap18449us. Recorded callbacks are TFTP DATA(remote6), ordinary RX_DONE(local51), exact registry DATA(transaction5,remote7). All committed, all fitting; exact selection flag set on the final callback. Their start/end pairs are0163F19F/01648198,0164C995/0165597F,0165A190/0166318F. The independently converted duration sum110562us differs by1us from aggregate. Queue→first56507us, gaps18429/18449us, final→Owner publication25us reconcile203972us.

The sole admitted/unpublished grant return is pass2/local51/requested6C. Flags43→03→04and statesControl6→Free0→Advertising1 record the actual fresh branch2, backing52, no reusable backing, zero revocations/omissions. No free physical receive slot and no eligible available announcement existed before return. Thus a real return safely supplied fresh backing. The three writer callbacks show no advertisement/ACK, and ACK-sent0agrees in this publication scope; this is not a permanently denied grant. ELF uses an already fitting remote buffer independently of the pending incoming grant. Advertisement-before-ACK and ordinary ownership checks remain unchanged.

The later accepted DATA uses local52, and a new52-byte intent request is subsequently accepted. Source rejects overlapping pending intent requests; with this retained window surviving, the earlier ACK state had cleared by processing that later request. Its exact ACK time is not shown. Do not identify every108-byte request as the same request solely by size.

## Receipt: all136bytes are identified in this boot

ELF read0166498Coccurs6116us after publication. Receipt last absent016B503A/first visible016B9A54; read→visible348360us. Normal Core017B1A92is1015870us after visibility; Owner follows18412us later. Arm0166319D/unread0/remote7/finished1. Twelve accepted RX records, no producer/display omissions, unparsed0, unknown clocks0.

Records1and2are128-byte QRTR DATA from peer49→local5000 and an8-byte52-byte intent request. Their cumulative end is136. Record3is a72-byte validated DEL_CLIENT payload node0/port49. Records4–11are eight8-byte RX_DONE_W_REUSE returns for IDs0,1,2,3,4,5,10,6. Record12is the exact ELF return7, final cumulative end280. Matching record starts272; subtract136ahead to locate prefix start136. The prefix is exactly DEL_CLIENT72 + eight returns64. The DATA filename/TFTP opcode is not rendered and must not be called WLAN firmware. The type6payload is decoded here; this is not the unknown-payload/envelope-port ambiguity fixed before delivery.

DEL sample016BD6B0is15452us after first-visible time; matching record sample017B0273is6175us before normal Core completion. SampleSTART is not decode entry or tail commit. These spans include validation, service interleaving and writes, not solely the cost of a return or permission to skip the prefix.

IO snapshots to matching Core: status198758us, cursor198988, reads83672, controls522205; exact displayed sum1003623us. Checked barrier count193. The1.004-second operation sum is not the prequeue1.626-second wait, not bare-fence latency, and not an exclusive timing partition. No check may be removed based on it.

IPA complete1/currentflags1F/reg1/driver1/commits4/responses1/no pending message,37live services, PD7FFFFFFF, ELF complete1. **WLAN RRQ0/WLFW0**: no WLAN milestone moved.

## Next offline work

The current boot confirms transaction4's queue-to-publication wait as the earlier blocker and an additional249ms retry/service interval after its publication. The existing publication snapshot already counts its actual priority/grant eligibility gates, and the producer retained all31control headers; the compact combined view hid23of them. Check the source gates/replay first, then expose that already-recorded TX4 snapshot and complete40-header journal together if needed. This requires no new transport probe, clock or policy change, and avoids guessing the hidden middle from another boot. The receipt prefix and successful fresh conversion are resolved for this schedule; another generic ELF-fit/denial counter would not add evidence.
