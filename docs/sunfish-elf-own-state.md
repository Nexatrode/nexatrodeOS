# ELF own-return rejection and admission context

[IMG_9885](sunfish-elf-own-return-IMG_9885.md) completed ELF with TRY0 and one gate4 rejection. It contained three successful writer passes and one prepublication108byte grant request, not the repeated announcement cycles of9884. Queue→publication203.728ms, receive→queue1655.367ms. No change in WLAN/WLFW. Different traffic and TRY0 rule out attributing the shorter queue wait to the own-return experiment.

Feature sunfish-elf-own-return-state inherits the exact current scheduling behavior. Only passive observation and projection are added. At the first actual gate4 evaluation, capture the full operational request identity and original intent, receive slot/state, fourteen live predicate results, private free count, TX length/sent. Later evaluations, publication, reused slots and owners cannot replace it. Reset clears it. The record is never used by the arbiter. Fixed fourteen/two-element software scans add no device I/O, clocks, writer/receive/service loop or budget change.

ELF OWN RETURN STATE retains all software journals. It displays up to8writer records (first4/latest4), including producer plus display omissions in WR OMIT. All16physical prepublication RXand24postpublication entries, receipt/error/IPA/WLAN outcomes and base own-return status/gate counts remain. Writer gaps include work outside the callbacks and do not partition CPU time. Gate counts record the first matching gate per evaluation; missing state is not a measured zero.

ADMIT rows show the first and last existing retained admission snapshots: sequence, relative microseconds, reason, same-peer blocker count, combined blocker gates, first two blocker transactions and both producer ledger omissions (PROD) and total omitted attempts (OMIT), including retained middle entries hidden by this endpoint projection. If there is only one snapshot both endpoint rows refer to it; it contributes no hidden attempt. A present empty ledger keeps known zero counts while snapshot fields remain unknown. Missing QMI transactions display FFFFFFFF; genuine QMI transaction65535 displays0000FFFF. Existing kind3–5identifies QMI replies, so non-QMI predecessors cannot fabricate a transaction. These endpoints are not the complete admission history; the ledger itself retains first4/latest4. Missing snapshots/clock fields remain FFFFFFFF. Reason0means successful admission,1same-peer TX,2full TX slots,3legacy-flow capacity,4reference-flow blocked,5reference-flow capacity (existing producer values). Blocker gates are a union across retained live same-peer packets: bit0multiple,1wrongservice/type,2differentlocalendpoint,3unsent,4noassignedremote,5alreadyGLINKdone,6noQRTRresume,7noreferenceflow. A union does not assign each gate to a particular displayed transaction.

OWN fields: original ID, physical/private SLOT, diagnostic receive ST, PASS mask, MISS mask, free private spares, LEN, SENT. PASS all predicates is3FFF; MISS is its14bit complement. The sampled gates are:

| Bit | Required predicate |
|---|---|
|0|Receive slot is a physical wire slot|
|1|TX sent is zero|
|2|Return turn is due|
|3|Own-return loan unused|
|4|Grant loan unused|
|5|Credit loan unused|
|6|ELF credit not committed|
|7|Receive state ReplyQueued|
|8|Own RX_DONE pending|
|9|Reply service is ServiceRegistry|
|A|Source port is the expected local registry port|
|B|Destination is node0, port9|
|C|Retained context is ServiceRegistry|
|D|Live ticket resolves to the exact reply route|

The first false group may contain multiple missing predicates. Missing bit8can mean the ordinary return already happened; the snapshot alone does not timestamp that earlier return. Free0is capacity at this sample, not proof that gate5caused this rejection. No gate4means the record stays absent even after successful completion. All values are observational, not authorization.

A complete on/off checked replay covers an already-spent operational loan through normal control/grant/reply ordering, seven announcement cycles, exact reply bytes, full TX/RX results and I/O, both real owner completions and successful idle. Tests also exercise all14false predicates around a live admitted prefix, freeze/owner reuse/reset, default-off behavior and the original enabled own-return schedules. The private-slot/artificial predicate cases are counterexamples, not claims those combinations occurred on the handset.

After verified delivery, cold temporary-boot manually:

```sh
"$HOME/Library/Android/sdk/platform-tools/fastboot" -s 02281FQC200058 boot \
  /Volumes/untitled/sel4-personal-os/.cache/sunfish-native-wifi/private/native-elf-own-state-v1/fastboot.img
```

Capture settled ELF OWN RETURN STATE. This diagnoses the actual rejection and same-boot prequeue context while preserving checks; it does not predict WLAN startup or working WiFi.
