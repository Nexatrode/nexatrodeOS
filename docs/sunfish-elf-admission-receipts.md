# ELF admission owners and receipts in one boot

[IMG_9856](sunfish-tx4-elf-writer-IMG_9856.md) already identifies the first admission failure as ordinary TX capacity, with1723.903ms until first release and104.416ms release-to-queue. Earlier notes contain both credit-owned and EFS-owned pressure, so assigning the current release from timing or a reused intent would be ambiguous. The complete ownership, attempt and receipt captures already exist.

`sunfish-elf-admission-receipts` inherits the delivered TX4 AND ELF WRITER profile. **ELF ADMISSION RECEIPTS** is a direct read-only view. It changes only feature selection, display dispatch and renderer code. Every existing protocol/capture Rust source is byte-identical. No new capture hook/storage, clock, hardware read, validation grouping, writer/service turn, grant order, credit condition, cancellation/retirement rule or capability is added. Rendering CPU cost can still change physical timing; this is not a performance fix.

The screen keeps these existing observations together:

- Rows2–4: every attempt/receipt count and omission, ELF timing and receive/selection/admission boundaries.
- Rows5–9: opening/latest full-pool clocks, first actual release, **opening** owner, opaque reservation sequence, exact read-index match and capacity/full-RX retry. First freed and eventually admitted slot remain distinct.
- Rows11–14: all eight opening owners (`SN0`) and all eight latest owners (`SN1`), with full32-bit node/port/intent/QRTR identities. META packs kind<<24, flags<<16 and opcode; LEN_SENT and QMI preserve both16-bit fields. Opening and latest are snapshots, not a complete intermediate packet ledger. CHG compares all stored fields.
- Rows16–17: every retained admission attempt, its full sequence/reason/count/gates, both predecessor transaction/flag/kind values and full intent IDs. The opening4/latest4 policy and omission counters remain unchanged.
- Rows18–21: both EFS publication, modem-read, last-absent/first-visible receipt, Core completion and close clocks. Their independent bytes-ahead and unread-at-arm/close, FIFO finish and eviction fields remain visible. FIFO data joins only through a present, exact opaque reservation; matching displayed sequence, port or intent alone is insufficient. VIS_FIN is visible-at-close in the high byte (FF unknown), finished in the low byte.
- Rows22–26: registry predecessor receipt clocks, transaction4 publication/completion, ELF writer summary, all four retained registry receipts and ELF receipt visibility. First-release-to-owner-queue is explicit. Writer totals retain their bounded observation semantics and are not full CPU accounting.
- Rows27–28: independent IPA/PD/WLAN/WLFW/live/ELF outcomes and window/pool/writer finish flags. WORK_N/OMIT reports the retained transaction4 capture's size; this view does not display those transport headers. No claim is made that all captures in the feature closure appear on this screen.

All values are hexadecimal. Missing clocks/identities remainFFFFFFFF; unavailable history must not be interpreted as empty capacity. FREE SLOT_CAUSE_EMPTY packs slot<<16, cause<<8 and empty mask. RETRY SLOT_RESULT packs slot<<8 and result. ADMIT_SLOT_EMPTY packs slot<<8 and post-admission empty mask. The FREE READIDX is the existing full-reservation matcher, not a match computed from printed low/high sequence fields. Owner flags, release causes and admission reasons retain [their existing definitions](sunfish-elf-admission-pool.md). A real GLINK return does not free a packet whose QRTR retirement condition remains outstanding.

Offline checks compile the actual renderer against both physical framebuffers and distinguish every opening/latest owner, all eight attempts/four receipts, freed versus admitted slot, high node IDs, two EFS identities, foreign/missing reservations, unknown clocks, missing evidence and explicit omissions. Seven fresh functional mapping/removal mutations must fail after a green baseline. Source recovery proves all parent protocol/capture files unchanged. Hash/cfg/dependency-bound parent Owner803/IRQ856/Core345 suites and70 policy/capture negative binaries are rerun; these are reused binaries, not fresh protocol compilations. The actual native ELF is built afresh, receives selected-stack,304-case capability, actual Normal-NC authority, SDK/loader/CapDL/report reproduction, boot-envelope and committed-source byte-identical checks. Selected stack coverage excludes TLS, indirect calls and other descendants; it is not whole-program worst-case stack. SDK components are pinned reuse.

This image does not claim WLAN advancement. After its private manifest reports complete verification, cold boot temporarily:

```sh
"$HOME/Library/Android/sdk/platform-tools/fastboot" -s 02281FQC200058 boot \
 /Volumes/untitled/sel4-personal-os/.cache/sunfish-native-wifi/private/native-elf-admission-receipts-v1/fastboot.img
```

Wait at least one minute and photograph the settled ELF ADMISSION RECEIPTS panel. All device actions remain manual.
