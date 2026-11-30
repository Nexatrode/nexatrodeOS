# IMG_9867: queued returns and checked barrier costs

Settled **ELF QUEUE AND IO COSTS**, runtime error0. Associated by title and preceding manual command with source `b342bc876fd8798ad91dfeb905cea8ef2260b16d`, private profile `native-elf-queue-io-costs-v1`, image SHA256 `9054c899a2bc752103bef0a8f8f443e2d84a30c29e10b782830d7fb55b56970d`; the handset image hash was not independently measured. The raw HEIC, full-resolution PNG/crops, transcription and arithmetic are in that profile's `device-result/`. All105delivered top-level artifacts rehash unchanged; the manifest is preserved.

ELF and IPA completed. Live IPA flags1F, registration1, driver1, publications4, accepted responses1, no pending message. Live services25hex=37, PD7FFFFFFF, **WLAN RRQ0/WLFW0**. Reserve used0, exact reserve/window match1, window finished1: this boot used ordinary admission, not the separate reserve slot.

## Before ELF publication

| Phase | Runtime microseconds, hex |
|---|---|
|ELF receive / queue|014BAB09 / 014CCAB3|
|Publication / Owner completion|015CD597 / 017A0DDC|
|First / last writer|014DA6EE / 015CD57F|

Receive-to-queue73.642ms. Queue-to-publication1,051.364ms, versus1,172.406ms in IMG_9863. Twelve writer passes are all timed; four individual middle records omitted. Writer finished1/active0/regressed0. Aggregate writer time441.287ms. Queue-to-first56.379ms + timed441.287ms + aggregate inter-call gaps553.674ms + final24us reconciles the1,051.364ms. The independently displayed queue-first duration is56.378ms. One-us differences are expected from separately converted ages/durations.

The retained first4/latest4 choices are:

| Pass | Start / end | Command and parameter | Kind / transaction | Flags / callback |
|---|---|---|---|---|
|1|014DA6EE / 014E3671|RX_DONE6, local47|0 / FFFF|fit1 / committed1|
|2|014E7E55 / 014F0E08|RX_DONE_W_REUSE E, local46|0 / FFFF|fit1 / committed1|
|3|014FD9C4 / 01506959|RX_DONE_W_REUSE E, local46|0 / FFFF|fit1 / committed1|
|4|01513540 / 0151C4C3|RX_DONE_W_REUSE E, local46|0 / FFFF|fit1 / committed1|
|9|0157FE12 / 01588D9B|RX_DONE_W_REUSE E, local46|0 / FFFF|fit1 / committed1|
|10|015A95F3 / 015B25DE|RX_DONE6, local30|0 / FFFF|fit1 / committed1|
|11|015B6DE9 / 015BFDB7|DATA9, remote5|Resume1 / FFFF|fit1 / committed1|
|12|015C458F / 015CD57F|DATA9, remote6|registry4 / transaction5|fit+exact3 / committed1|

Source `TxKind::diagnostic_kind` identifies kind1 as QRTR Resume credit, distinct from generic control kind2. `0000FFFF` is the retained non-QMI transaction sentinel, not an absent record. All eight shown callbacks succeeded and had a fitting intent at their end-of-pass checks. The maximum displayed gap133.207ms is consistent with the133.208ms endpoint gap between passes9and10. The four missing records' individual IDs/timestamps cannot be recovered from this display.

Publication calls12, mask001E27AC. Ordinary priority gates `[0,0,12,0,0,0,0,0]` mean the pending intent-ACK state excluded the ordinary registry preference on every observed selection. Borrowed/grant gates `[0,10,0,0,0,0,0,0,0,0,1,1]` mean ten pending-denial (`Some(false)`) observations, then a candidate whose priority was another packet, then exact selection. ACK statistics sent0/blocked0/returns-ahead10/advertisements-ahead0; maximum ACK age unknown.

The source increments `DoneAhead` only for a successful `Commit::Done` while an ACK is pending. Thus the aggregate confirms ten successful receive-buffer returns ahead of the pending ACK in this reply's scope. Together with the final credit and ELF callbacks, this consistently accounts for the12writer passes. It does not provide missing per-return identities, or establish eligibility throughout the gaps. Ten denial gates are **not ten negative ACK packets**. Mask bits17/18 and19/20 mark the consumed/committed borrowed credit and ready registry turns. This boot eventually used both; ELF was not simply unable to write its packet.

Repeated returns of wire intent46 must not be discarded as duplicates. Reusable intents can carry new per-datagram identities. The panel does not render the incoming class, size or payload behind each pre-publication return.

## After publication: barriers dominate the measured control cost

The counters start at exact ELF publication and end at the accepted matching Core RX, before that record's tail store and later Owner work. They do not measure the earlier1.051-second queue wait.

| Detail | Elapsed us | Calls |
|---|---:|---:|
|RX length|0|0|
|TX payload writes|31721|17|
|TX head stores|31617|17|
|RX tail stores|26015|14|
|Checked barriers / paired observations|670835|293|
|Notifications|31591|17|
|Displayed six-detail sum|791779|358|
|Outer control category|791780|358|

The1us sum difference is independent rounding. Checked barriers account for84.7%of the control-category elapsed time. These are full checked backend calls, including validation/observation; this is not the latency of a bare ARM fence instruction. Before/after barrier-domain portions are189879us and189829us, each293calls, total379708us. They are nested subsets already inside barrier/control times, not extra elapsed time to add.

The other outer categories are status305928us/165calls, cursor306433us/165calls, and FIFO reads122391us/66calls. The read category includes TX readback. All four categories sum to1,526,532us across754calls, compared with1,254,476us/621calls in IMG_9863. There are17committed writes in the retained TX watch, nine individual headers omitted;358control operations are not358packets.

The current normal checked call graph is consistent with every293barrier calls:

- 165validated cursor samples ×1acquire observation =165.
- 15stable RX-copy checks ×1acquire =15.
- 14consumed RX records ×release/complete =28. The final matching15threcord has not been consumed at the snapshot.
- 17committed writes ×5barriers =85: payload release, checked head-release observation, head completion, and two notification boundaries.

Total165+15+28+85=293. This is source-consistent accounting, not a unique trace of every low-level call site. It explains the count without assuming accidental packet retransmissions or an unexplained extra barrier loop. It does **not** authorize removing any FIFO, epoch, cursor, release/acquire or notification check.

## Receipt and outcome

FIFO arm015CD58D, unread0, exact remote intent6, finished1, history evictions0. Modem consumption observed015CED83, about6.124ms after publication. Matching receipt last absent016B5742 and first visible016BA166; read-to-first-visible963.555ms. Core0179C605 follows visibility by926.879ms; Owner017A0DDC follows Core by18.391ms. Full publication-to-Owner1,914.949ms; acceptance-to-Owner3,039.955ms,175.845ms longer overall than9863 despite the shorter queued wait. This observation-only image demonstrates no startup speed improvement.

RX count15, omissions0. First retained DEL_CLIENT sample015E012E is node0/port23,72bytes, ordinal1. It occurred well before the completion's appearance. Only that first retained close is rendered: the128bytes ahead of the matching receipt are not identified by this panel and must not be assumed to be that close plus seven returns. Other later closes/requests are not excluded.

The next useful offline replay is the denied-intent lifecycle while local46is repeatedly reused, followed by the non-reusable local30return and successful credit/ELF turns. Source permits different promotion paths for a freed receive slot and an eligible reusable announcement; the photo lacks the class/size/reuse flags needed to prove which condition held here. Separately, examine the cost of preserving the current checked-operation boundaries. Do not conflate post-publication barrier counters with pre-publication writer time, or skip required returns/checks based on repeated wire IDs. No additional Pixel command is required to interpret this result.
