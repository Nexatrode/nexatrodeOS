# IMG_9872: nine blocked ACK writes; no reused ACK commit between returns and consumption

Settled **TX4 REUSE ACK TURN**, associated by command/title with main6d5748d5 and imageSHA256a52d0508fbc2972e0d1ba517109d09bd7ebe9e178b3cb275b63c6dfecb8bd593, not a measured handset hash. Original HEIC, inspection JPEGs and literal transcription are private in the delivered profile's device-result. All128 delivered top-level artifacts remain hash-identical.

## What changed in the observed writer window

Error0, reserve-used1, exact target match1, ELFflags1F, admission attempts3, omissions0. Target is older3/newer4 at peer0/9, publication frozen1. Calls27(1Bhex), mask63FAC, reply224bytes. Ordinary gates `[0,0,27,0,0,0,0,0]`: all27 observed priority checks stop at pending intent ACK. Borrowed gates `[0,12,11,2,0,0,0,0,0,0,1,1]`: negative12, no unadvertised backing11, no yield2, credit/other exclusion1, selected1. These are first-failing conjunctions, not time partitions.

ACKs committed2, blocked9, local returns ahead12, advertisements2. The previous boot had1/0/11/1 respectively and15 writer calls. Here18 committed TX headers plus9 blocked ACK writes reconcile all27 calls. This establishes actual blocked ACK callbacks. The aggregate does **not** distinguish checked-RX veto from TX-space WouldBlock or prove every blocked callback came from the new Owner opportunity. It does not justify weakening the empty-FIFO check.

TX4 receive01401E6F/queue0144C50A/pub016035A7/done017997E2. Queued→published1798.301ms (separate display1798.300ms),378.379ms longer than9871. ELF receive0149BF66/queue0163FFA3/pub01671AF2/Owner017C408C: prequeue1720.381ms, queued203.599ms, total3309.862ms. Total is40.167ms shorter than9871, without a WLAN milestone or demonstrated consistent improvement. The first two admission checks at014B0EE0/0158C057 still see transaction3 fully published(remote4), transaction4 unpublished/unassigned; admission0163FF9C sees both fully published and4assigned10. TX4 publication→admission248.309ms, then7us to queue. A missing assignment is not a buffer-fit diagnosis.

## Complete31-header sequence

Work0144C503..0160359B, RX13/TX18, all31retained/displayed, zero producer/display omission, unparsed or clockless callbacks. No accepted header has to be guessed from another boot.

- TX014613FF advertisement; RX01467FF6 NEW_SERVER(type4) on local46; TX01476F5E positive ACK. The original grant request precedes this window; do not assign it the previous boot's52-byte size.
- RX0147D44C requests60bytes(3Chex).
- TX0148C375 reusable return46; RX01495FC1 reuses46 for an80-byte registry DATA packet, peer9→local4003, **transaction5/message21**, consistent with this boot's ELF request. It is not transaction3. Its eventual non-reusable return occurs later at015E8636.
- TX014A6709 reusable return45; the preceding packet on45 is outside this window. Seven NEW_SERVER messages subsequently consume45, each followed by a reusable return. Do not infer the first outside-window packet's announcement eligibility from the return opcode.
- RX01572948 consumes45 for128-byte QRTR DATA, peer23→local5000. Filename/opcode is not rendered; this is not evidence of a WLAN firmware request.
- TX015A2745 non-reusable return45; TX015AFF1E QRTR RESUME_TX credit(local4003→peer9, remote5); TX015BD691 advertisement.
- RX015C4204 decoded DEL_CLIENT node0/port23 on local50; TX015D3214 positive ACK.
- RX015D9710 requests108bytes; TX015E8636 returns46, TX015F5DA4 returns50, both non-reusable. TX0160358B publishes transaction4/message21 on remote10, with Owner publication28us later.

Nine reusable returns are visible (46once,45eight times), with no committed ACK between those returns and their later consuming records. The two committed ACKs bracket that interval. This is consistent with the protected reused-backing lifecycle and nine failed ACK attempts; the photo has no per-opportunity RX state/result to bind each failure to a specific return or classify why it was blocked. The60-byte request→later ACK is1400.264ms; independent maximum ACK age is1400.280ms. Do not label the later108-byte request as the same grant.

## Completion and next offline work

ELF read016732CD, completion last absent016C369A/first visible016C8099,136bytes ahead, Core017BF8B3/Owner017C408C. Read→visible347.596ms, visible→Core1013.786ms. This panel does not identify those136bytes; a same-sized prefix from an older boot is not identity evidence.

IPA1/protocolflags1F/reg1/driver1/commits4/responses1/no pending message; ELF complete1;37live services; PD7FFFFFFF. **WLAN RRQ0/WLFW0.**

The next targeted observation should record each exact ordinary Owner reuse opportunity's already-validated RX cursor state, actual ordinary follow-up result and ACK counter changes, correlating the next normally accepted RX header by its original tail position. No extra FIFO peek is needed. In addition, an optional extra attempt can be skipped when the already-validated hardware RX cursors are nonempty: without host RX-tail advancement, that FIFO cannot become empty in a valid generation before the next attempted ACK. This skips only the extra opportunity; ordinary polls/writes retain all checks and an empty/unknown cached state must still take the full fresh staging/head checks. Late-arrival, pressure, uncertainty, generation/reset, accounting and guarded-loop bounds need offline tests. This is a specific refinement of the failed ACK turn, not another generic grant-fit probe. User requested preparation through the next verified image; no Pixel command is needed during that work.
