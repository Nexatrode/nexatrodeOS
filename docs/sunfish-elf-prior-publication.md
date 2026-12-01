# Earlier registry publications beside ELF admission

[IMG_9886](sunfish-elf-own-state-IMG_9886.md) shows a1838.162ms ELF receive→queue wait, initial admission same-peer reason1/gates19with transactions3and4, and successful admission once both meet the existing third-reply requirements. It does not identify which predecessor was unpublished. Own-return MISS100only means RX_DONE was no longer pending, so another own-return scheduling change would not address that sample.

Saved IMG_9848already showed this gate pattern with transaction4unpublished. IMG_9813and the ready-handoff notes explain the implemented credit-first/own-return and ready-data opportunities, their bounded one-shot latches, full FIFO checks and deferred fallbacks. Those earlier timings are not evidence that current9886again waited for4or the same grant. The next image reuses existing traces to distinguish those paths in the same boot. No new transport probe, clock, observer, pool, writer turn or scheduling change is added.

Feature sunfish-elf-prior-publication inherits the current own-state leaf. ELF PRIOR PUBLICATIONS is a pure view of already retained getter data. All Core/Adapter/Owner/runtime protocol code is unchanged; source reversal verifies the parent Rust tree. The only native route change selects this display.

| Rows | Meaning |
|---|---|
|2–3|Existing error/trace completeness and ELF receive,queue,publication,Owner completion|
|4|First predecessor3queue,publication,modem read,Owner completion,receipt first visible,bytes ahead|
|5|FIRST3publication calls,mask,freeze flag,typed transaction,bytes,ACK sends/blocks/returns ahead|
|6|First mini-line priority gates0–7; second first converted grant ID,arm,advertisement,ACK times|
|7|FIRST3grant first-failure gates0–B,split into six fields per mini-line|
|8|FIRST SVC4: independently first service trace transaction4receive,queue,publication,completion|
|9|First mini-line: actual pair older/newer transactions,node,port,freeze,identity-scope match,publication transaction match. Second: validated pair queue,publication,older Core completion times|
|10–12|PAIR4publication/priority/first converted grant/grant gates,using only the validated3→4pair at0:9and typed4publication|
|13|First/last retained admission sequence,time,reason,count,combined gates,two typed transactions,producer omissions,total producer+projection omissions|
|14–15|Individual first/last admission owners: typed transaction,kind,flags,assigned remote intent,A then B|
|16–18|Existing ELF read/receipt and postpublication RXcount/completeness/omissions|
|19–23|Up to20postpublication records,first4/latest16,full physical header and typed QRTR/DEL identity|
|24–26|Previous exact own-rejection mask/state and own-return status/gates|
|27–28|Independent live IPA,PD,WLAN request,WLFW,service inventory,ELF lookup and pending-IPA outcomes|

Publication counters/masks freeze at their existing exact reply boundary; they count sampled arbiter choices and callbacks, not CPU milliseconds or continuous eligibility. Existing mask/gate semantics are documented in [publication notes](sunfish-elf-writer-publication.md) and [ready handoffs](sunfish-registry-ready-handoffs.md). Priority gates0–7are cooldown,TFTP,pendingACK,ownreturn,no candidate,different candidate,credit,selected. Grant gates0–Bare noACK,denial,no unadvertised backing,no yield,cooldown,TFTP,WRQreturn,ownreturn,used loan,no exact candidate,credit,selected. A first converted grant is historical and may not be the last grant before publication. Seeing its ACK is not proof that a new reply turn was eligible.

Individual admission flags retain the existing bits:1started,2fully published,4GLINK done,8QRTR condition satisfied,10assigned remote intent,20reference flow (hex). Combined gate19cannot assign failure to AorB. An unassigned intent does not prove no fitting buffer existed. Gate01only says multiple older owners remain; the selected third-reply policy can allow it once all other live checks pass. No old owner retires early.

FIRST3 is the first queued Core predecessor3record; FIRST SVC4 is the first received Owner lookup4at0:9. They are independent first-event scopes. After a completed lookup, a reused transaction number can create a later pair even at the same peer. Neither IDOK nor PUBOK joins opaque request identities to those first-event watches. Row9therefore displays the exact pair's own queue/publication/older-completion times; use its publication time with PAIR4counters, and do not subtract FIRST SVC4receive from it as one lookup unless request identity is otherwise established. FIRST3can likewise predate the older member of a later pair. FIRST SVC4queue/publication/completion are Owner observations; pair queue/publication/older-completion are Core observations. Boundaries can differ even for one lookup, so different timestamps alone do not establish reuse. The physical fixture deliberately diverges the first-service and pair times with both validity bits1.

PAIR identity scope requires older3/newer4/node0/port9. Bad/missing pair or a different typed publication cannot supply TX4masks/gates. The independent service trace4timestamps remain available and are not retagged to a mismatched pair. A non-QMI predecessor's transaction remains FFFFFFFF; a genuine QMI65535is0000FFFF. Missing snapshots and clocks are unknown, while independently available present-zero counters remain0. Missing pair IDOKisunknown; a present mismatched pair is0. First/last admission endpoints omit retained middle entries explicitly; a singleton duplicates its endpoint without adding hidden attempts.

All16writer/16prepublication RX/24postpublication software records remain recorded. This focused display omits the raw writer/prepublication lists and shows20of at most24postpublication records, preserving first4/latest16and adding hidden retained records to the displayed omission total. QRTR type6uses decoded DEL_CLIENT payload node/port or unknowns, never routing-port substitution. Physical consumption,GLINK completion and application acceptance remain different facts. No measured speedup,WLAN request or working WiFi is predicted.

After verified delivery, manually cold temporary-boot:

```sh
"$HOME/Library/Android/sdk/platform-tools/fastboot" -s 02281FQC200058 boot \
  /Volumes/untitled/sel4-personal-os/.cache/sunfish-native-wifi/private/native-elf-prior-publication-v1/fastboot.img
```

Capture the entire settled ELF PRIOR PUBLICATIONS panel. It should reveal which predecessor publication brackets the same-boot ELF wait, with the retained grant/credit and owner evidence to interpret it. A different arrival order or omitted middle can limit that conclusion.
