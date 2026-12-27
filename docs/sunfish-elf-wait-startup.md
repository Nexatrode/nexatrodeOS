# ELF prerequisites and post-ELF startup

IMG_0120 / STORAGE REPLY FOLLOWUP confirms TRY/RET9/9 and FOLLOW8/NREQ9; initial storage, original DATA/final ACK, IPA, ELF and its credit completed. WLAN requests and WLFW servers remained zero. The second OPEN recovered to about185ms before its first service step. ELF completion16.334435s is close to the pre-experiment IMG0117 baseline16.221346s; the previous44.544448s slowdown was recovered, not a new WLAN milestone. All times here use host observations relative to the native runtime origin, not bootloader start or exclusive CPU execution.

## Current wait chain

ELF arrived14987050us, receive pass ended15024109, registry entered15024183, exact selection15061256, first rejection15077146. Transaction4 queued15050646 and published16157180; ELF admitted16183716 and Owner recorded queue16183724. Transaction4 Owner completion16222021 came later. ELF publication16289036 and completion16334435 followed. Thus the1196674-us prequeue wait overlaps transaction4's1106534-us queue-to-publication wait. ELF queued26544us after transaction4 publication and38305us before its Owner completion.

The first failed snapshot has reason1/count2/gates0x19, transaction3 flags0x3b with intent3 and transaction4 flags0x28 without an intent. Transaction4 was unpublished and lacked a remote buffer; the ordinary same-peer rule rejected that attempt. The later successful snapshot has one earlier transaction4, flags0x3b, assigned intent0x10, gates0. Native already admits ELF before that earlier reply's GLINK completion under its existing bounded window. The source can allow the exact bounded third reply only when both retained owners meet its full publication/identity/credit conditions; count2 alone is not a complete rejection explanation. No widening, retirement shortcut or credit bypass is justified.

The two snapshots do not partition all elapsed work. In particular the current panel omitted transaction3's exact publication/receipt clocks and the frozen transaction4 writer counters. Those existing captures can distinguish predecessor ownership from later scheduling/control work without another capture hook. The first post-ELF accepted request is MCFG TMP, opcode1, peer0x49,73bytes; its actual server reply/client ending were displaced by the storage panel.

## Linux and existing notes

The saved successful Linux journal shows initial server-check at177.023110s, negative ruleset/modem_efs reads around177.039s, WLAN firmware requests beginning178.730030s and the first MCFG read only187.027163s, explicitly reporting the file absent. This rules out treating a pre-existing MCFG file as an established initial-WLAN prerequisite for that reference. The saved six-domain locator topology already maps kernel/elf_loader and wlan/fw to msm/modem/wlan_pd, instance180. It is a locator response, not a command to launch that domain. The exact successful Linux ELF payload is not independently captured; source-derived body matching is not substituted for a captured Linux packet. Different boot/clock anchors cannot establish a private modem deadline.

Current source has bounded RAM MCFG writes, reads and close cleanup, plus a combined firmware provider. No new evidence supports fabricated MCFG/digest contents, a PD restart, relaxed FIFO/table validation or altered grant/credit order. The next image therefore exposes the retained prerequisites and ending on the faster startup path instead of applying an unproven scheduling change.

## Read-only projection

The default-off sunfish-elf-wait-startup feature inherits sunfish-storage-reply-followup. Only Cargo selection, the existing retry-view selector and an appended renderer change. Runtime/service/transport/provider/capture code is byte-identical to the sealed parent. No new hardware/timer reads, state, queue allowance or capture hooks are added. Existing software metadata getters and pure checked time conversions are reused. Rendering has CPU cost; no speedup or WiFi connection is claimed.

ELF WAIT AND STARTUP rows:

-2: error, exact3/4-peer0:9 pair guard, TRY/RET/FOLLOW/NREQ.
-3: ELF receive/queue/publication/Owner completion.
-4: receive-end, registry-enter, exact selection, attempts, ledger omissions, peer rejects. Its small last lane joins receive-to-first-failure, first-failure-to-exact3-Core-receipt, that receipt-to4-publication,4-publication-to-admission, admission-to-ELF-publication and publication-to-completion. These are ordered same-boot joins with invalid/MAX/missing times left unknown; they are not an exclusive CPU partition. The queue stamp and admission stamp are distinct sites.
-5: guarded3 queue/publication/peer-tail/Core-receipt/FIFO-visibility/bytes ahead. Core receipt differs from later Owner receipt boundaries.
-6–13: unchanged original transfer, eight startup reads with exact response identities, first post-ELF path and captured MCFG result/record/transfer identity, completion/cancel and client endings. Global startup reads are not labeled post-ELF reads. MCFG capture starts at ELF request acceptance, so its selected request may precede ELF completion; row9's first-post request has its separate meaning.
-14: raw transaction4 receive/queue/publication/Owner completion, queue-to-publication duration and guard flag. Raw scalar clocks remain visible when a guarded join is unavailable.
-15–17: frozen/live4 publication calls/mask/priority gates; matching grant reservation/advertisement/ACK and first writer flags/choice; guarded3 publication calls/mask/priority gates. State1 is live,2 frozen. They are diagnostics, never admission controls.
-18–20: first/last failed and admitted snapshots, each timestamp/sequence/reason/count/gates plus both packed transaction/flags/kind and remote intent owners.
-21: four retained exact receipts: sequence/time/transaction/intent/owners remaining/matched-failure/ELF-target/receipt omissions.
-22–25: all16 retained MCFG journal slots, time/direction/kind/source/destination/tag/A/B. Existing head/tail omission rules remain; unretained middle events are not reconstructed. Kind254/tag14 is the exact ELF completion marker. TFTP tag10 packs opcode/number in A, path category/body length in B.
-26: original request options then reply options, each presence/parse-flags followed by blksize/timeoutms/wsize/tsize/rsize/seek/unlink. Unknown values are not negotiated defaults. Labels occupy lane0; numeric options use lanes2/3 to avoid overlap.
-27: historical IPA, PD, WLAN count, WLFW count, ELF complete and host-credit flags. Last lane carries request/reply unknown-option count/key, actual reply opcode/number/body length and file-before.
-28: MCFG journal total/omitted/bad, RAM writes/file bytes/read completions; last lane shows the captured other path kind/peer/body length/opcode.

The focused regression fails first when the selected path still renders the older panel. It then compiles the actual selected pipeline and original startup-row helper, tests literal independent identities/gates/clocks, invalid pairs and mismatched transaction owners, all16 journal slots, distinct request/reply options, missing captures and clock failures, both real framebuffer halves and dirty viewport clearing. Exact tagged inverses bind every Rust input to the sealed immediate parent. Full composed host suites and source contracts, original Linux C loader-byte comparisons, clean byte identity, selected stack/codegen, packaged capability faults, exact eight NC mappings, independent SDK/loader/image reproduction and separate cache-denied seal/verify gate release.

No device command is run while preparing the image. Inputs and verification evidence remain under .wifi; .cache holds disposable build outputs.
