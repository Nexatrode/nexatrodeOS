# REUSE ACK RX WINDOW

Profile: `native-reuse-ack-rx-window-v1`, default-off leaf `sunfish-reuse-ack-rx-window`, inheriting `sunfish-tx4-reuse-ack-turn`. Parent diagnosis: [IMG_9872](sunfish-tx4-reuse-ack-turn-IMG_9872.md). Nine blocked ACK callbacks did not identify RX veto versus lack of TX space. This image records that distinction rather than repeating aggregate gate counters.

The existing exact live TX4/returned reusable buffer predicate still permits at most one extra ordinary Owner writer selection. Shared `publish_next` remains single-attempt; guarded groups retain their existing stop decisions and budgets. The mandatory `publish_inner` entry sample still validates lifecycle and cursors. Only when Core then actually selects its positive reused ACK and those validated cursors prove RX nonempty does the optional callback return the ordinary RX-veto result without a duplicate writer sample. A peer cannot empty unread RX without a host tail advance. Credit, DATA, negative ACK, ordinary calls, unknown/empty RX and all actual writes retain their full checked path, including late-arrival veto. No cached state authorizes a write.

The watch records twelve opportunities, first four and latest eight, with saturating totals/omissions. It adds no hardware reads, peeks or clock calls. Existing timestamps and parsed physical headers are reused. Successful transport reset clears evidence; failed reset preserves it. Errors clear the active context and preserve the original failure/quarantine behavior. Uncertain writes are never retried by this feature.

## Panel decoding

Rows 2–5 show error and watch totals, TX4/ELF receipt→queue→publication→completion times and target publication counters. Rows 7–15 contain all twelve retained opportunities, each three consecutive mini-lines (nine full-width words each):

- A: ordinal, returned intent, existing return-commit time, outer result, pre RX tail/head/unread/early-queue count, extra committed count.
- B: actual selected channel/command, parameter, record length, callback status, cached-veto flag, post RX tail/head/unread/early count.
- C: header matching state, first subsequent normally parsed physical header time, channel/command, parameter, bytes, QRTR type, metadata A/B and packed QMI transaction/message.

Outer results: 1 Session commit, 2 Idle, 3 blocked without READ_NOTIF, 4 blocked with READ_NOTIF, 5 awaiting intent, 0x80 error. Callback: 0 no callback, 1 commit, 2 RX veto, 3 TX-space WouldBlock, 4 error. Matching: 0 pending, 1 matched exact tail, 2 mismatch permanently rejected, 3 exact but undecodable, 4 unknown snapshot length. `FFFFFFFF` means unknown. Channel/command packs channel in the high sixteen bits. QRTR type6 metadata is the decoded DEL_CLIENT node/port; missing payload remains unknown, never envelope control ports.

Rows16–26 retain the existing TX4 control-work summary and all forty headers (producer first16/latest24 with explicit omissions). Rows27–28 show WLAN/WLFW and live IPA state. The renderer borrows the arrays and clears every mini-line in both buffers, including sparse/unknown scenes.

The pre snapshot precedes the mandatory entry sample; post is the last validated cached pair, not a new peek. On error the post snapshot is unknown: a sample can assign cursors before its final acquire/lifecycle check fails, so those values cannot certify the old transport. Return time is an existing committed-header timestamp, not the precise start of the extra callback. Header matching binds once to the next normal physical acceptance at the recorded tail; mismatch cannot later rebind after wrap. If post RX was empty, a later matched header was future traffic and cannot explain the earlier veto. Existing capture scope can end before a header is accepted, leaving pending evidence; this feature does not extend the hardware observation window.

## Offline verification and limits

Actual Session/Adapter/FIFO replays compare the saved nonempty-RX path with the fully checked veto, including complete continuation bytes, credit/ownership arbitration and I/O sequence. Tests cover late RX, lifecycle faults at mandatory entry, TX pressure, head-write uncertainty, exact DEL payload/header matching, reset, wrap, retention/saturation and Owner/guarded-group publication accounting. These fixtures install a real logical prefix in a fresh Adapter; they are not a full device boot. Physical renderer tests check all12 records/all40 headers, full-width identifiers, missing metadata/clocks, sparse redraw and both framebuffer copies. Mutant controls prove the assertions reject deliberate faults.

The image must also pass native build, packed boot layout/payload validation, 304 capability counterexamples, reproducible SDK/actual NC archive audit, scoped stack analysis and a forced isolated root compile tied to its final source revision. Seven primitive producer/Core negative controls are inherited only because their complete baseline files remain byte-identical to the preserved parent. Current ACK controls and new model/renderer controls are rebuilt for this image. Named on/off parity fixtures are unchanged; this is not a claim that every boot's schedule or traffic is identical.

No handset speed improvement or working WLAN is established offline. Success on the next boot means fewer duplicate veto checks with preserved grants/credits and earlier completion; WLAN requests and WLFW announcements remain the hardware milestones.

## Manual cold boot

From a cold bootloader, run on the Mac:

```sh
"$HOME/Library/Android/sdk/platform-tools/fastboot" -s 02281FQC200058 boot \
  /Volumes/untitled/sel4-personal-os/.cache/sunfish-native-wifi/private/native-reuse-ack-rx-window-v1/fastboot.img
```

Expected title: **REUSE ACK RX WINDOW**. Send the settled screen, with both upper opportunities and lower headers/outcome visible. No automatic device action is part of the offline build.

Review: failed-sample cursors now render unknown and cannot bind a later header (regression changes RX during ACK staging and fails acquire with generation/identity changes). Deferred minor: the watch computes one ring distance on unrelated callbacks before its inactive check; this scalar overhead does not add I/O or weaken checks.

Offline suite results on the corrected source: **841 Owner +897 IRQ +362 Core =2100 passing tests**, with one preexisting private-input test ignored in each Owner/IRQ harness. Eight focused RX-watch tests pass, including the reviewed fault regression; five model mutants, five renderer mutants, two actual FIFO mutants, six current ACK-turn mutants and the second-buffer corruption control are rejected. Seven primitive producer/Core controls remain hash-bound inherited evidence, not fresh runs. Final image/SDK/archive/stack and revision proofs are recorded separately in the private profile manifest.

Final packed image verification: 69,042,176-byte `fastboot.img`, SHA-256 `ad254c0e798375e19d5d946b3f906b56a47a54b1081f0ba287de4e6ccf55112b`. Packed native ELF SHA-256 `3e78ecbae5f7ec1920f608f04c2effb230548361ec27213ec196e3355219d567`. Boot layout, ELF/payload inclusion, all304 capability rejections, SDK component/tool/loader reproduction and actual archive (24,579 objects, eight NC capabilities) pass. Selected nested-frame stack check leaves335,248 bytes against262,144 required; it excludes TLS, indirect calls and unenumerated descendants. A forced clean root compile in an isolated populated target matched the packed ELF byte for byte. The superseded pre-review package remains private and was never offered for handset boot.

Rulings retained: use the user's permanent `main` and existing integration authorization; retain input-hash-bound private audit evidence; preserve the mandatory entry sample and cancel only a redundant selected-ACK probe; inherit seven primitive controls only while their complete baseline sources remain byte-identical. The costs if these assumptions fail are, respectively, shared-branch coordination, local cache space, missed speed improvement (no write authorization is added), and invalidated inherited evidence (hash checks reject it). No handset result or deadline is inferred from offline replays.
