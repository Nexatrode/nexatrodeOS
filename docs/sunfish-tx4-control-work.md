# Exact transaction-4 receive/control work

[IMG_9854](sunfish-efs-receipt-cost-IMG_9854.md) shows657 checked native calls during transaction4's prearm interval versus129 in IMG_9851. Average cost stays2.020 versus2.032ms per call. The13 prearm passes,151 samples,13 committed writes and11 RX-tail stores account for far more validated work. EFS completes before close in this boot and a QRTR credit later opens ELF's slot, so repeating EFS overlap admission or retiring a published EFS reply at close is unsupported. Source and saved replay review retain all lifecycle/fault, FIFO consistency, cursor/readback, grant and credit boundaries.

The existing transaction3 wire history spans a broader interval, retaining opening40/latest39 headers. Its middle can be overwritten before the exact transaction4 window is displayed. Aggregate counters and the first prearm choice cannot identify every receive/control packet or writer gate. This new optional observation scopes the existing normal header projection to successful transaction4 reply queueing through that exact reply's full Core publication.

Feature `sunfish-tx4-control-work` inherits the delivered EFS receipt-cost profile. The Ring holds one bounded40-header trace, preserving its opening16 and latest24 entries on overflow. RX/TX totals and sixteen command counters continue independently of retained-header omissions. Unparsed and clockless events, out-of-range command counts, overflow and live/finished state stay explicit. Each record is the same scalar projection used by the older wire observer: GLINK command/channel/parameter/length, available QRTR routes/type, QMI transaction/message or TFTP/DEL_CLIENT IDs. No firmware, filename strings or packet payload is retained.

Arming requires the authoritative exact startup-pair request handle after successful normal queue admission. Ending requires equality with that same opaque target and its actual full-publication flag. Conversion arming, transaction3's receipt, a matching displayed transaction number, a timestamp or a reusable intent cannot end the window. Clockless capture still starts/ends correctly; unavailable times remain unknown. Transport reset clears it. Failed, blocked and uncertain writers do not become successful TX records: the hook follows the existing complete checked write/readback/head/notification path. A failed scope may remain incomplete alongside its normal error state.

RX records are observed after normal record decoding/control acceptance, before the existing tail consume path. They are accepted-record observations, not exact FIFO-arrival clocks or a proof that a later consume cannot fail. TX records follow the committed checked writer, before Core records the matching full reply publication. Last-fragment publication ends the capture even if GLINK completion is later. Fragment headers may lack QRTR/QMI metadata. This trace records intervening traffic from all peers because that is the competing work of interest; its lifetime is bound to one exact transaction4 request.

The existing older wire watch and the scoped watch share one header projection and CPU clock when both are active. While the older watch is inactive, the scoped watch extends that local projection and diagnostic CPU clock sampling until its own finish. Thus this image adds bounded storage, bookkeeping and some CPU-counter reads. It adds no FIFO/status sample, hardware readback, payload/cursor store, writer/receive turn, service scheduling change, grant reordering, credit borrowing, retirement condition or capability. Compiler/layout and observer overhead may affect physical timing. Existing prearm operation counters still stop at first converted arming; they are shown beside, rather than silently extended through, the longer work window.

The **TX4 RECEIVE CONTROL WORK** panel draws directly:

- START/END/FIN identify the scoped queue-to-publication capture; TX4/ELF clocks and current prearm I/O/call counts remain visible.
- WORK RX/TX/KEPT/OMIT/UNPARSED/NO_CLOCK describe coverage. Omitted middle entries are not a complete chronology.
- PRIORITY and GRANT arrays are the existing transaction4 publication-lifetime eligibility counters, not measured durations at each gate. ACK_SENT/BLOCK/DONE_AHEAD/ADS retain their existing meanings.
- RXHI/TXLO packs each command's saturated16-bit receive/transmit counts; command15 is distinct from OTHER out-of-range commands.
- Forty wire lines use `US D CMD CH PARAM LEN QT SRC DST TAG A B`. D1 is TX; D0 RX. TAG A selects raw TFTP opcode/number and category/length, D selects DEL_CLIENT node/port, QMI flags0/2/4 select transaction/message, and F marks unknown metadata. Each stored line is ordered by normal processing, not remote arrival.
- PREARM summaries retain the original queue-to-first-arm scope. Full publication can follow that arm; extra lines afterward are intentionally still captured.

Offline tests cover exact opaque target/foreign handle discrimination, capture through conversion arming, older-watch completion while the new scope remains live, actual Adapter RX and committed TX, no getter I/O, reset, clockless finish, frozen evidence, unknown commands, saturation and opening/tail overflow. The actual physical renderer tests40 lines, command direction histograms, all gate arrays, metadata priority, omissions, missing/clockless scope, high service slots and both framebuffers. Fresh functional mutations must compile and fail after positive baselines. Full actual wire/I/O replays match the verified parent; this is finite replay evidence, not an all-interleavings or hardware-deadline proof.

The native image receives fresh selected handoff-stack,304-case capability, actual packed Normal-NC mappings, complete SDK/loader/CapDL/report reproduction, boot layout and committed-source byte-identical verification. The selected stack audit excludes TLS, indirect calls and other descendants and is not whole-program worst-case stack. SDK components are pinned reuse. Private firmware and captures remain private. No on-device result or WLAN advancement is claimed before a manual boot.

A local external-volume disk-space failure interrupted the first ELF write. The entire shared Wi-Fi Cargo cache was preserved on the internal disk at `/Users/steve/.cache/codex-sunfish/preflight-target-tx4-control-work`, with its original `preflight-target` path retained as a symlink. Verified images and captured evidence were preserved. Subsequent full build and verification use that preserved cache; the failed partial write is not a delivery artifact.

When the private manifest reports verification complete, temporarily cold boot:

```sh
"$HOME/Library/Android/sdk/platform-tools/fastboot" -s 02281FQC200058 boot \
 /Volumes/untitled/sel4-personal-os/.cache/sunfish-native-wifi/private/native-tx4-control-work-v1/fastboot.img
```

Wait at least one minute and send the settled TX4 RECEIVE CONTROL WORK panel. No device command is run by the agent.
