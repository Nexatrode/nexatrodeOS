# ELF scheduling and receive outcome

`native-elf-scheduling-rx-v1` displays **ELF SCHEDULING RX**. It inherits the TFTP selection batch implementation. IMG_9882 still had a1.144second ELF queue-to-publication wait and no WLAN/WLFW milestone. Its last-five-return caller counts overlap, with four unattributed attempts; they cannot locate that elapsed wait.

Saved IMG_9845,9861and9868 show different sequences behind similar totals: admission pressure, QRTR credit, TFTP DATA, buffer returns, callback durations, gaps and delayed completion processing. They are historical examples, not reconstructions of9882. Earlier duplicate-lookup reductions and status/cursor pairing have saved fault-observation counterexamples. Those boundaries remain intact. This image joins the current runtime's existing exact ELF writer and receipt journals instead of making another scheduling or validation change.

The leaf only changes the selected display. It adds no transport observations, clocks, timing enables, metadata, scheduler turns, lifetime changes or native IO implementation. All FIFO checks, publication/readback, grant advertisement-before-ACK, QRTR credits, opaque token checks, client-close handling, budgets and quarantine remain. Full prior Rust sources are reconstructed by stripping the two view-entry blocks and Cargo feature block. The original paths remain available with the leaf disabled.

|Rows|Meaning|
|---|---|
|2|runtime error, reserve used, exact reserve/window match, ELF window flags, admission attempts and ledger omissions|
|3–4|transaction4andELF receive/queue/publication/Owner completion; ELF also shows receive→queue and queue→publication|
|5|receive-pass end, registry entry, selection, first admission attempt (which may succeed), last failure, admitted timestamp|
|6|first/last writer, accumulated timed callbacks, max inter-call gap, queue→first and last→publication|
|7|writer passes/timed/producer omissions, finished/active/regressed bits0/1/2, publication calls and mask|
|8|existing one-shot queued turn arm/entry/end, flags, RX and TX progress|
|9|all eight ordinary priority gate counters, indices0–7|
|10|all twelve borrowed/grant gate counters, indices0–5then6–B|
|11–13|legend followed by all eight retained writer records: start/end, full16-bit command, kind, flags, full16-bit transaction, full32-bit parameter, callback result|
|14|observed modem read, matching completion last absent/first visible, bytes ahead, exact Core completion, Owner completion|
|15–21|legend and all24retained accepted-RX records: ordinal, successful sample START, packed full16-bit channel/command, parameter, record size, QRTR type, metadata0/1, cumulative accepted bytes|
|22|four existing post-publication status/cursor/read/control durations and checked sum|
|23|four corresponding outer call counts, committed TX record count and TX header omissions|
|24|FIFO arm timestamp/unread bytes/remote intent/finished/history evictions; published ELF bytes|
|25|ACK sent/blocked/returns-ahead/advertisements-ahead/max age and publication transaction|
|26|RX producer count/omissions/finished/unparsed/clockless/overflow|
|27–28|IPA/PD/WLAN/WLFW/live-service/ELF outcomes and current IPA protocol flags/registration/driver/publications/responses/pending message|

Writer command0/result0is an existing synthetic no-callback marker. Callback result1means committed,2blocked,3uncertain; absent records areFFFFFFFF. Writer flags retain fitting1/exact-ELF2/blocked4/uncertain8. Records retain first4/latest4; the omission counter is independent. Ordinary priority and grant counters count predicate observations, not packet totals. They do not independently establish why a whole elapsed interval passed.

RX timestamps are successful cursor-sample START markers, not arrival or decode times. The journal starts at exact ELF publication and freezes only at its normally decoded generation/session/opaque-request-matched GLINK completion. It does not capture the queue-to-publication receive sequence. QRTR type6metadata uses the decoded DEL_CLIENT payload node/port; other QRTR types show header source/destination. No TFTP opcode or filename is inferred from those values. All24retained entries are displayed without additional projection loss; the producer retains first4/latest20and reports earlier eviction. A partial window, missing header, overflow or missing clock remains explicit. IDs alone are not completion identity.

The IO scope is publication through the last normally accepted record, before that record's successful RX-tail store and later Owner work. Timing categories are elapsed checked-operation scopes, can nest, may include runtime overhead, and exclude unprofiled work. They are not an exclusive boot budget or bare MMIO/fence latency. Unavailable, regressed or saturated endpoints stay unknown. Synthetic host clocks cannot establish Pixel deadlines. Display and code layout can affect timing even without added observations; this is not a claimed speed fix.

Verification gates cover the actual physical renderer (all records, full-width IDs, distinct gates, DEL_CLIENT identity, omissions, unknowns and sparse clearing in both framebuffers), source reversal, current full suites and complete leaf-on/off wire/ordered-IO/results/cursor/ownership parity. Five current display mutations must fail runtime assertions;93inherited counterexample origins remain labeled and rehashed. Native stack keeps the262144minimum; packed304capability, SDK/actual8NCarchive, one fresh review, clean committed rebuild byte identity and final independent source/artifact hashes gate delivery.

After verification, cold temporary-boot manually:

```sh
"$HOME/Library/Android/sdk/platform-tools/fastboot" -s 02281FQC200058 boot \
  /Volumes/untitled/sel4-personal-os/.cache/sunfish-native-wifi/private/native-elf-scheduling-rx-v1/fastboot.img
```

Send the settled **ELF SCHEDULING RX** panel, with close-ups of the small writer/RX rows if needed. No Pixel command is run by the offline workflow.

Fresh review found no protocol or scheduling change. The single fix pass distinguishes absent journals (FFFFFFFF) from present empty journals (zero), checks actual full-width pixels in both buffers with a width-only counterexample, and preserves the original reviewed input hashes separately from corrected-source proof. Missing DEL_CLIENT payload identity stays unknown even when routing ports are known. The guide now calls TRY1the first admission attempt, which may succeed. Deferred display minors: the initial full-row clear duplicates later clears (4,199,040extra volatile framebuffer stores per redraw); the short POST PUB captions rely on this guide for their partial RX-prefix scope. These can affect display cost/readability and prevent treating this observer as a controlled speed benchmark.
