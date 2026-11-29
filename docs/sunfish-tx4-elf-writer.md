# Transaction4 transport work and the queued ELF writer in one boot

[IMG_9855](sunfish-tx4-control-work-IMG_9855.md) captured a complete short transaction4 window: one52-byte GLINK grant request, one real RX_DONE for local intent3C and the exact QMI transaction4 response. It published173.597ms after queueing. The pending grant ACK prevented ordinary selection on two passes; the existing converted opportunity became eligible after the real return. No advertisement, ACK or QRTR credit was emitted ahead of the reply in that exact scope. This is the short traffic pattern, not a reconstruction of IMG_9854's11-RX/13-TX,657-call window.

ELF then admitted in70.465ms but waited1182.733ms from queue to publication. The earlier IMG_9843 has the same fast-admission/1176.883ms publication-wait pattern; switching to the queued-writer-only panel in IMG_9845 instead caught a slow-admission/247ms queued interval. Separate boots can move the visible bottleneck. The useful next presentation keeps both the exact transaction4 history and the already-active ElfWriterTrace/gates/turn/admission evidence in the same boot.

`sunfish-tx4-elf-writer` inherits the delivered control-work profile. **TX4 AND ELF WRITER** is a direct read-only renderer. It adds no capture hook, storage, clock sampling, FIFO/status read, service or writer turn, validation grouping, grant reorder, credit rule, retirement change or capability. Every original protocol and capture Rust source remains byte-identical; only feature-gated display dispatch and the new renderer change. Rendering cost can still affect physical timing, and no speed improvement is claimed.

Both display modes retain every stored transaction4 header:

- MODE1: the exact work window finished, has no capture omissions and contains at most8 retained headers. Rows16–17 show all those headers; rows18–25 show all eight retained ELF writer records.
- MODE0: the window is longer, omitted records, remains live or is absent. Rows16–25 show all up-to40 retained headers. ELF writer timing, flags, publication/gate arrays, queued-turn state and admission evidence remain in rows5–14; per-call record detail is not shown in this mode. WRITER_N reports retained record count, not a claim all are displayed.

MODE, WORK_N, UNPARSED and NOCLK remain visible. Capture omissions are separately shown in the top row. The opening16/latest24 storage policy and counters are unchanged. A capture with lost/unparsed/clockless evidence must be interpreted accordingly; mode selection never repairs missing data or changes capture lifetime. The8/9 boundary is exercised with the actual physical display to ensure no header is overwritten by a writer row.

ELF CALLS/MASK/TXN/BYTES and all ordinary/borrowed-grant gates come from the exact ELF writer's frozen publication, not transaction4's publication. Gate counters record the first failed condition per eligible call, not time at a gate. WRITER FIRST/LAST/N/TIMED/OMIT/FLAGS and WRITER_US/MAXGAP/Q_FIRST/LAST_PUB retain the original bounded observation semantics. The flags encode finished, active and regressed in bits0–2. The final successful ELF write can freeze the trace before its completed writer record is retained, so finished+active is possible. Timed totals and omitted records do not constitute complete CPU accounting; LAST_PUB can include the final write and an unrecorded gap. Do not assign the difference to a specific function.

Writer records show START/END, packed command-kind-flags-transaction, parameter and callback result. Command occupies bits24–31, kind20–23, low flag bits16–19 and transaction0–15. Flags are fitting buffer, exact ELF selection, blocked and uncertain. Fit is observed at record finalization. Result0 is no recorded callback,1 success,2 WouldBlock,3 uncertain. Command0/parameter0 can be a synthetic yield marker rather than an on-wire packet. Missing clocks remain unknown. The existing queued-turn, first admission reason/gates, pool release and receive/registry/selection clocks stay beside the writer rather than inferred from another boot.

Offline verification restores all parent Rust/Cargo source outside the display addition. The real renderer runs complete40, compact8 and boundary9 histories, live/omitted capture fallbacks, distinct transaction4 versus ELF publication values, all ELF records/gates, unknown clocks, absent evidence and both framebuffers. Seven fresh compileable functional mutations must fail after a green baseline. Protocol/capture source and actual compiler dependencies are unchanged: verified parent Owner803/IRQ856/Core345 binaries,63 policy negatives and7 scoped-capture negatives are hash/cfg/source verified and rerun. These are reused binaries, not fresh protocol compilations. SDK components are pinned reuse. The native ELF is built afresh and receives selected-stack,304-case capability, actual Normal-NC authority, complete SDK/loader/CapDL/report reproduction, boot envelope and committed-source byte-identical verification. Selected stack coverage excludes TLS, indirect calls and other descendants and is not whole-program worst-case stack.

No WLAN advancement is claimed. Current evidence still has IPA complete and37 live services, with WLAN RRQ0/WLFW0. The next screen identifies where the queued ELF reply spent the time while retaining the alternate slow transaction4 path. All device actions remain manual.

After the immutable private manifest reports verification complete, temporarily cold boot:

```sh
"$HOME/Library/Android/sdk/platform-tools/fastboot" -s 02281FQC200058 boot \
 /Volumes/untitled/sel4-personal-os/.cache/sunfish-native-wifi/private/native-tx4-elf-writer-v1/fastboot.img
```

Wait at least one minute and send the settled TX4 AND ELF WRITER panel. No device command is run by the agent.
