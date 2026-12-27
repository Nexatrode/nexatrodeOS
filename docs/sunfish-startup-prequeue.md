# Startup work before ELF queues

IMG_0113 / AUTH STARTUP GAP has a valid four-flag clock join. The auth-wait tick is `0000000210006D86`, runtime tick `0000000211173754` and frequency 19,200,000 Hz. Their difference is 951,597 microseconds. This starts after the accepted PAS-returned receipt, not at the exact SMC return instruction. It brackets ready waiting, ownership handoff and runtime construction; it does not measure the earlier loader. No proprietary deadline is established.

From that auth-wait origin the original WRQ was accepted at about 8.798 seconds, OACK published at 9.371 seconds and its final ACK completed at 9.971 seconds. ELF was accepted at 15.676 seconds and completed at 16.841 seconds. The runtime-relative ELF interval is 1,083,588 microseconds before queueing, 47,588 from queueing to publication and 33,079 from publication to Owner completion. Separately converted clocks can differ by one microsecond. The original transfer completed before ELF. IPA and ELF completed, with source-derived body match, exact host credit flags 7, 37 live services, no WLAN firmware request and no WLFW server. This is title/command association, not an independently measured handset image hash.

## Linux and saved native comparison

The successful Linux journal is `.wifi/evidence/sunfish-mobian-comparison/device-runs/cold-wifi-20261025T200752Z/journal-final.txt`. It records modem-up at 176.763187, four storage opens at 176.792222–176.801549, a 2 MiB allocation at 176.802770 and storage reads through 176.957187. The four reads are modemst1 sector 1/count 1, modemst2 sector 1/count 1, modemst1 sector 2/count 4094 and fsc sector 0/count 128. These are the already reconstructed successful nine-request sequence, with 19 bounded native copy chunks in the private-input replay. Neither journal timestamps nor reconstructed packets are captured Linux GLINK bodies.

Linux's first server-check WRQ is logged at 177.023110, followed by missing ruleset/modem_efs replies around 177.039–177.040 and the first WLAN firmware request at 178.730030. MCFG and digest traffic comes later. These journal clocks cannot be subtracted from native's raw auth/runtime epochs. The Linux modem-up event and native's constructor sample are also different boundaries. The ordering comparison is useful; an exact cross-system deadline is not supported.

The saved December 3 data review already matched the four EFS snapshots and modem/IPA/WLAN firmware inputs, and compared seven offset-zero locator replies with the original Linux C encoder. It did not capture the successful Linux ELF payload or prove modem application acceptance. The existing native sources preserve full checked I/O, the independent SMEM scans, exact buffer ownership, grant advertisement before ACK, and QRTR credit turns. Replacing unavailable MCFG/digest data or bypassing those checks is not justified by this boot.

Previous native notes distinguish TX4 still unpublished (reason 1, gates 0x19), ordinary transmit-pool pressure (reason 2), and single-attempt admission around 63–76 ms. The 952 ms earlier bracket in IMG_0113 does not identify the cause of its separate 1.084-second ELF admission wait. Nor does it identify what ran before the first native WRQ. Its selected view displaced the already retained storage ledger, registry pair and admission reasons. Reuse those captures together before another scheduling change.

## Next image: STARTUP BEFORE ELF

The default-off `sunfish-startup-prequeue` feature inherits the complete AUTH STARTUP GAP profile. Production changes are a Cargo feature, an earlier display selector and a read-only renderer. Removing the explicitly marked blocks restores every Rust input to the sealed parent. No collector, clock call, FIFO sample, receive/writer turn, queue allowance, timeout, grant/credit policy, lifecycle transition, mapping or capability changes. Rendering consumes CPU time; no speedup or zero perturbation is claimed.

Rows 2–6 retain journal status, ELF receive/queue/publication/completion, raw auth/runtime/frequency values with validity flags, joined auth-relative milestones, and the original write. Only row 5's joined times use the auth epoch; other event rows remain runtime-relative.

Rows 7–18 render all twelve retained storage records in the existing ledger order. Each row's four compact lines are:

1. Ordinal, node, peer, QMI transaction, message, partition, input file handle, phase flags.
2. Receive, dispatch entry, response-ready, queue, publication and exact GLINK completion times.
3. Allocation argument, QMI result/error, optional returned value low/high words, vector count and omitted-vector count.
4. Close time, direction, force-sync, successful chunk count low/high words, vector start and retained-vector count.

This retains the prior ledger's sentinel and field widths. Partition 0/1/2/3 means modemst1/modemst2/fsg/fsc. Vector contents remain captured but are displaced from this panel; vector totals and omissions must be read before drawing conclusions. A storage reply's GLINK return is not proof that modem application logic consumed its content. Row 19 shows total/omitted storage requests, total/omitted vectors and total/omitted ELF attempts.

Row 20 shows transaction 3 queue/publication/observed modem read/Owner completion/receipt visibility/bytes ahead. It is shown only for the exact retained pair 3→4, node 0/port 9, with any publication record belonging to transaction 4. Row 21 shows raw transaction 4 receive/queue/publication/completion and that guarded pair's grant advertisement/ACK. Raw transaction 4 times remain independent if the pair join is unavailable. Missing or wrong pair context cannot lend a grant or predecessor FIFO.

Rows 22–25 show eight retained attempts, two per row. Each attempt uses two lines: sequence/runtime age/reason/gates, then cumulative status/cursor/read/control checked-operation counts. These are the existing snapshots, not new delta measurements. Omitted middle attempts remain omitted. Missing entries/counters/clocks stay FFFFFFFF; valid zero stays zero. Reason and gates do not replace Core's admission authority.

Rows 26–28 retain ELF FIFO read/absence/visibility/Core/Owner, receipt coverage, IPA/PD/WLAN/WLFW/service/ELF state, body match, exact credit flags, pending IPA request and first post-ELF path. The earlier eight ruleset/EFS/digest rows, MCFG detail and 24 receipt pairs remain captured but are displaced. Those values cannot be reconstructed from this screen alone.

Offline delivery requires the selected real renderer and both physical framebuffer oracles, unknown/zero/missing/wrong-pair cases, all inherited protocol/source/actual Linux encoder replays, clean native byte identity, generated-code and selected-stack checks, actual eight NC table mappings, 304 negative capability cases, independent SDK/wrapper/image reproduction and separate cache-denied seal/verify. The stack audit is a selected regression bound, not whole-program worst-case certification. Preparation runs no Pixel command. This image distinguishes the startup ordering in one boot; it does not claim WLAN firmware startup or WiFi connectivity.
