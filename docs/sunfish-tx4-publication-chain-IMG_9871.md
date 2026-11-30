# IMG_9871: pending grant, repeated announcement reuse, then TX4 publication

Settled **TX4 PUBLICATION CHAIN**, associated by preceding command/title with main539f11fa and imageSHA2560c5071dc57a916927a3c7720a340873076490bf975bfde6c9648324ef9e40efa. This is not an independently measured handset image hash. Original HEIC, JPEG inspection crops, transcription and fresh targeted replay logs are under the delivered profile's `device-result/`; all94 top-level delivered artifacts were rehashed unchanged.

## Earlier admission remains blocked by unpublished TX4

Error0/reserve-used1/exact-match1/windowflags1F/attempts3/ledger omissions0. TX4 received01009990, queued01079797, published011D4229, done0134CE93. Queue→publication1419.922ms. ELF received0106763B, queued01205213, published01252547, Owner01399448. Receive→queue1694.680ms (separate duration1694.679ms), queued→publication316.212ms, publication→Owner1339.137ms.

| Admission check | Time | Reason/count/gates | Transaction3 | Transaction4 |
| --- | --- | --- | --- | --- |
| First | 01081024 | 1/2/19 | flags3B, remote2 | flags28, unassigned |
| Second | 01168066 | 1/2/19 | flags3B, remote2 | flags28, unassigned |
| Admitted | 0120520C | 0/2/01 | flags3B, remote2 | flags3B, remote10 |

TX4 is unpublished at the two failed checks. TX4 publication→ELF admission200.675ms; admission→queue7us. Unassigned does not establish no fitting remote buffer. Reserve-used does not identify earlier capacity failures. The missing own-return prearm time is unknown, not proof the return never occurred.

## Exact TX4 snapshot: grant/ACK dominates observed turns

Target older3/newer4, peer node0/port9; publication frozen1, transaction4,224 reply bytes. Calls15, mask63FAC. Ordinary gates `[0,0,15,0,0,0,0,0]`: all15 observed ordinary priority checks stopped at pending intent ACK. Borrowed gates `[0,11,1,1,0,0,0,0,0,0,1,1]`: eleven negative-ACK observations, one no-unadvertised-backing, one no-yield, one credit/other-priority exclusion, one selected. These are first-failing conjunctions, not independent conditions or elapsed-time partitions.

ACK counters: one committed, zero callback blocks, eleven local returns ahead, one advertisement ahead; maximum age1176.555ms. Counters span the entire TX4 publication window, including the later108-byte request, and must not all be attributed to one request. Prearm first01097E99, queueflags1222, firstflags1226, first borrowed gate1, passes10hex, own-return time unknown. Mask includes successful converted-credit and borrowed reply paths; no blocked-selected-write bit. No evidence of an uncertain transmit callback here.

## Complete26-header journal

Work start0107978D/end011D421C, peer0/9, finished1, RX11/TX15,26retained/shown, zero omissions/unparsed/unknown times/other commands. The producer and display are complete for this bounded interval. This does not expose time spent between accepted/committed headers or RX visibility before acceptance.

1. RX01091E24: request52bytes (34hex).
2. TX010A0F24: reusable return local3B. Its preceding packet is outside this window; do not label it announcement-eligible from the reusable opcode alone.
3. TX010AE827: reusable return local3A; its preceding packet is likewise not shown.
4. Seven accepted QRTR NEW_SERVER(type4) packets use local3A, each followed by a reusable local3A return. RX times010B552B/010CB2EF/010E10DC/010F6ED8/0110CCB0/01122AC0/01138893. The prior packet's return plus these seven gives eight reusable local3A returns. NEW_SERVER payload identities are not rendered; FFFFFFFE is an envelope control port, not a server ID.
5. RX0114E66F:176-byte QRTR DATA from peer21→local5000 on local3A. Filename/TFTP opcode is not rendered, so do not call it WLAN firmware.
6. TX011801CE: **non-reusable** local3A return.
7. TX0118DB14: QRTR RESUME_TX(type7) credit, local4003→peer9, remote intent3.
8. TX0119B3FF: one intent advertisement.
9. RX011A20FA: decoded DEL_CLIENT payload node0/port21 on local44.
10. TX011B11FD: positive intent ACK.
11. RX011B77AB: new108-byte request (6Chex).
12. TX011C68A7: non-reusable local44 return.
13. TX011D420C:240-byte wire DATA, remote10, local4003→peer9, transaction4/message21. Owner publication follows29us later.

The returned3A, credit, advertisement, positive ACK, next request, returned44, and TX4 order is now visible in the same boot. The first52-byte request→advertisement1086.939ms, →positiveACK1176.537ms. The aggregate ACK age differs18us because it uses its own observation endpoints. Return3A→advertisement111.153ms; credit→advertisement55.531ms; ACK→Owner TX4 publication143.404ms; last local return→publication55.682ms. One middle reusable-return timestamp has a visually uncertain last glyph in the literal transcription; no duration/inference uses it.

## What source and previous notes explain

This is related to the already documented [announcement-reuse lifecycle](sunfish-registry-announcement-reuse.md), not a newly invented protocol rule. The actual Session allows a committed, available announcement buffer to back a pending grant. Starting new DATA on that same reused backing **withdraws an unpublished positive ACK**, because promising consumed backing would be unsafe. Subsequent accepted NEW_SERVER control can qualify for reuse again. The Adapter also keeps the validated empty-RX gate before staging and committing that reusable positive ACK.

The journal shows repeated consumption between those reusable returns and no committed ACK until after the non-reusable return/fresh advertisement. Combined with the actual source predicates and the live transaction3 ownership shown at admission, this explains a recurring promotion/consumption/revocation mechanism that can keep the grant pending. The panel does not store every earlier promotion/revocation state; do not invent their exact count or times, treat all eleven negative observations as uninterrupted denial, or assume an earlier empty-RX window existed. The first3A/3B returns' eligibility is not identified by their opcode alone.

Fresh targeted runs of nine actual Session announcement-reuse tests and five denied-return cases pass. The actual Adapter FIFO reusable-ACK test also passes its six ordinary/wrapping, already-visible/late/fragment schedules: no head commit with pending RX; consumption revokes backing. These replays verify safety predicates, not reproduction of this boot's opaque starting state or a hardware deadline. Existing tests cover the mechanism; another identical generic grant probe adds no value.

The next offline question is whether a bounded ACK handoff after an eligible reusable return can reach the same validated empty-RX gate before the next packet is visible. If the FIFO is already nonempty, receive servicing and revocation must win. The existing QRTR credit turn and fresh advertisement-before-ACK order must remain. No guard relaxation or positive ACK for consumed backing is justified by this photo.

## Completion and WLAN outcome

ELF peer read01253D4A, completion last absent012A4A0C/first visible012A948E,128bytes ahead, Core013948F8/Owner01399448. Read→visible350.020ms; visible→Core963.690ms. This view does not identify those128prefix bytes; do not reuse the previous boot's136-byte decomposition.

IPA1/currentflags1F/reg1/driver1/commits4/responses1/no pending message, ELF complete1,37live services, PD7FFFFFFF. **WLAN RRQ0/WLFW0**. TX4 queued interval is272.280ms shorter than9869, but ELF acceptance→Owner completion is3350.029ms versus3219.172ms,130.857ms longer. Renderer-only change establishes neither overall acceleration nor a new WLAN milestone. No additional Pixel command is needed to interpret this result; no replacement image has been built during this photo analysis.
