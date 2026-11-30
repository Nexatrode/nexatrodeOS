# ELF startup chain

This default-off renderer follows [IMG_9868](sunfish-elf-denied-return-path-IMG_9868.md). That boot demonstrated a safe denial-to-fresh-grant conversion, then ELF completion, with WLAN/WLFW still0. A1.695-second prequeue wait and965ms of visible receipt processing remain. Earlier boots expose different individual windows; their causes cannot be assigned to this boot. This view joins existing observations on one settled screen so the next observed schedule can be assessed together.

`sunfish-elf-startup-chain` inherits the complete denied-return profile. It adds only a native renderer and default-off dispatch/configuration. No producer, Session, Owner, FIFO/backend, clock, grant eligibility/order, credit, queue admission or retirement change is made. The already-enabled bounded ELF reserve and all prior safeguards remain. Host protocol sources/old Rust fixtures recover exactly by stripping only the new native feature/dispatch blocks. Existing trace storage and lifecycle are reused.

## Panel fields

The title is **ELF STARTUP CHAIN**. All values are hexadecimal. Times are runtime-relative microseconds converted from existing clocks. `FFFFFFFF` is unavailable/overflow/saturation; in full-width IDs it can be ambiguous with a real maximum. Retained non-QMI writer transactionFFFF renders `0000FFFF`, distinct from an absent record's `FFFFFFFF`. No clock is read by the view. SampleSTART is not decoder entry time; writer start is not commit time.

| Rows | Meaning |
|---|---|
|2|error, reserve used, exact bounded-target/Core-window match, Core window flags, admission attempts, ledger omissions|
|3|ELF receive, queue, publication, Owner completion, receive→queue, queue→publication|
|4|transaction4 receive, queue, publication, completion|
|5|ELF receive-pass end, first registry entry, first selection, first retained admission check, last failed check, admitted check|
|6–7|eight admission records, in existing first4/latest4 retention order|
|8|writer passes, timed passes, omitted individual records, flags(finished1/active2/regressed4), summed timed duration, maximum gap|
|9–10|all eight stored writer records, existing first4/latest4 retention|
|11|borrowed grant gate1(negative ACK), gateA(other priority), gateB(selected), committed returns ahead, ACKs sent, ordinary gate2(pending ACK)|
|12|grant-return count, producer omissions, revocations, view flags, RX producer count, RX display omissions|
|13–18|grant returns, or short-grant/TX4 mode described below|
|19|latest revoked intent, command, fragment bytes, remaining bytes, already-entered writer-pass ordinal; then RX producer omissions|
|20|observed ELF read, matching receipt last absent/first visible, bytes ahead, normal Core completion, Owner completion|
|21|receipt arm, unread bytes at arm, exact remote intent, FIFO watch finished, RX unparsed count, RX unknown-sample count|
|22–25|sixteen projected accepted-RX records: first4/latest12 of retained producer records|
|26|post-publication IO durations(status,cursor,reads,control), their checked sum, checked barrier call count|
|27|IPA historical complete, PD state, WLAN firmware requests, WLFW servers, live service count, ELF complete|
|28|live IPA flags, registrations, driver requests, commits, accepted responses, pending message ID|

Admission miniature line: `[time,sequence,reason,count,gates,A_TXFL,A_remote,B_TXFL,B_remote]`. TXFL packs transaction in bits16–31, flags in8–15 and kind in0–7. Flags preserve started1/fully published2/GLINK done4/QRTR done8/remote assigned10hex/reference flow20hex. Reason1means same-peer eligibility,2transmit capacity,3legacy-flow capacity,4reference credit,5reference-flow table capacity,0admitted. Gates are multiple predecessors1, nonregistry2, other endpoint4, unpublished8, no remote10hex, GLINK done20hex, QRTR pending40hex and no reference flow80hex. Gates can describe more than one condition; count2/gate1 can still be admitted by the existing third-reply allowance. The ledger retains at most two predecessor entries per snapshot, not the eight ordinary transmit owners. Reserve USED1 identifies fallback allocation at admission, not continuous prior capacity rejection. MATCH0 means retained Core evidence must not be attributed to the newly reserved Owner target.

Writer miniature line: `[start,end,full command,kind,flags,full transaction,parameter,callback result]`. Flags: fit1, exact selected2, blocked4, uncertain8. Callback results1committed/2WouldBlock/3uncertain; command0/result0 may be a synthetic no-callback yield. Kind1is QRTR Resume,4registry,6TFTP. This is the existing scoped writer observation, not an unrestricted trace of every wire operation. Do not identify an unrendered TFTP filename or peer from kind alone.

Grant-return records retain their two-line layout from the [denied-return guide](sunfish-elf-denied-return-path.md): lineA pass/start/local-ID/requested-size/pre/returned/final flags/promotion/prior-revocations; lineB free/eligible/next-ID/fresh-backing-before/fresh-backing-after/reused-after/pre/returned/final receive states. All twelve stored records are available when the count exceeds4. Pre flagsbit4andbit5remain the WRQ exception and actual wire reuse; ACK states are shifted by one, negative2/positive4. Promotion0none/1reused-announcement/2fresh reservation. Returned and final state distinguish Free0, Advertising1 and Available2. Latest revocation is fragment-start backing consumption, not full QRTR acceptance.

When count<=4, every real stored grant return fits in rows13–14. Row12FLAGS bit8(100hex) identifies **TX4 mode**; bit0 remains grant counter overflow. Rows15–18 then display the existing transaction4 control window: row15start/end/RX/TX/producer omissions/display omissions; row16legend; rows17–18first4/latest4 of up to40retained headers. Each header is `[existing time,direction,full channel<<16|command,parameter,bytes,QRTR type,source port,destination port,transaction<<16|message]`. Direction has its own0RX/1TX field and cannot overlap the high channel bit. TX4 RX/TX counts include unparsed callbacks, while omission counts describe stored parsed headers; zero omissions alone does not certify a complete parsed history. Existing unparsed/unknown-time counters remain stored but are not separately rendered in this compact mode. This window has its own typed request binding and starts at its queue observation, ending at publication; it is not the whole ELF prequeue interval. A longer grant history uses all rows13–18 for all twelve grant records instead. No grant event is sacrificed to show TX4. An absent denied trace uses the long layout with unknown entries.

Accepted-RX miniature line: `[ordinal,sampleSTART,channel<<16|command,parameter,size,QRTR type,metaA,metaB,cumulative byte end]`. Normally metaA/B are QRTR source/destination ports. For QRTR type6 they are its decoded **payload node and port**, distinct from control portsFFFFFFFE. If that payload is unavailable, both meta fields stay unknown; envelope ports are never substituted for a missing type6payload. Cumulative byte ends above u32range or unavailable render unknown, never wrap. This view omits packet payload and TFTP filename/opcode details. An absent header can leave ordinal/size/byte end known while metadata is unknown.

The RX producer retains first4/latest20of24records. The screen projects first4/latest12of the retained set. Row19producer omissions and row12display omissions are separate; their sum accounts for undisplayed records when no other unknowns are present. The physical tests exercise real producer eviction, the resulting ordinal gap, sparse/empty redraws and both framebuffers. Admission, writer, grant, RX and TX4 omission counts describe independent windows. Absence of a field/clock/watch does not establish absence of traffic.

IO snapshots still cover exact ELF publication through normal matching Core acceptance, before final tail/Owner work. They do not measure prequeue time. The control bucket includes checked barriers/observations and notifications; counts are operations, not packets or bare-fence latencies. No check is skipped. All rows are cleared through their existing header/lane-zero methods; the view avoids an additional full-row clearing pass.

## Delivery and limits

Private profile: `.cache/sunfish-native-wifi/private/native-elf-startup-chain-v1`. The original command path is retained as an alias to internal cache because the external volume is full. The previous112top-level artifacts and manifest remain immutable. Physical hardware observations are stored separately under device-result.

Verification binds selected host suites, full callback/wire/IO parity with only the new feature disabled, exact source recovery, the actual two-buffer renderer, five compiled wrong-renderer controls, fresh native/boot/capability/SDK/archive checks and committed-source rebuild. No new transport producer is introduced; its seven parent counterexamples remain input/hash-bound, not claimed as newly rerun mutants. The selected native stack audit does not certify TLS, indirect calls or unenumerated descendants.

If a comparable schedule recurs, the retained same-boot fields can distinguish admission pressure, queued arbitration and receipt backlog. Omissions or another schedule can leave a question unresolved. This is an observation-only image; no startup acceleration, private-firmware deadline, WLAN progress or working WiFi is established by building it. The Pixel remains manual: only use the delivered temporary `fastboot boot` command after all verification finishes.

## Review checkpoint

One Important review finding was fixed before delivery: an undecoded type6payload could previously fall back to envelope ports and falsely identify a client. The actual framebuffer counterexample failed withFFFFFFFE/FFFFFFFE versus expectedFFFFFFFF/FFFFFFFF, then passed after explicit type6selection. Valid decoded DEL, undecoded DEL and ordinary non6envelope cases all pass, along with the five compiled wrong-renderer controls. No transport rule changed. IMG_9868used the preceding panel's separately decoded DEL fields and is unaffected by this new-view issue.

Two nonblocking notes remain recorded. First, interpret the IO endpoint conditionally: when row21FIN0, available totals end at the last observed accepted RX record and are partial; FIN1ends at matching Core acceptance. Second, the mode-switch test checks values and equality of both buffers, while a separate clean-render pixel comparison for rows15–18is deferred. Source paths currently clear those rows through header/lane-zero methods.

All2072selected host tests passed with the new feature. Their exact dependencies are unchanged by the renderer-only Important fix and remain hash-bound. Native stack, boot/payload,304mutation and complete SDK/archive verification are repeated on the corrected image; the old pre-review image proofs are archived as superseded. Final source commit, byte-identical rebuild and all artifact hashes are bound by the private manifest before the manual boot command is delivered.

Final corrected native checkpoint: selected stack headroom348352bytes against262144; all304capability mutations rejected;8NC capabilities among24580actual archived objects; whole loader/CapDL/report and SDK components/tool reproduce. The private manifest records the final main revision and image hash. No physical boot was performed by this task.
