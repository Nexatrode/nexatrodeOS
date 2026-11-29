# IMG_9847 — both EFS replies completed; a credit opened the ELF slot

The settled ELF RELEASE FIFO panel has runtime error zero. Raw photo, readable PNG, transcription, association and interval arithmetic are private under `native-elf-release-fifo-v1/device-result/`. The preceding delivered manifest is immutable and records source e093b7bd. Association is by expected title and the preceding supplied boot command, not an independent handset hash.

The first freed opening owner was slot0, cause1 (real GLINK RX_DONE), metadata01370007: QRTR RESUME_TX credit, flags37,52/52 bytes, source1:5000 to0:22, remote intent0. Its normal QRTR condition was already satisfied and its GLINK completion was pending at the opening snapshot. Credits have no reference-flow reservation. TOKEN/READIDX all-ones and UNKNOWN1 are therefore appropriate; this is not an EFS reservation match. The same intent0 previously used by the first EFS reply must not rebind that earlier reply.

Both EFS ERROR1 replies used source5002 to peer22 and completed before close010B2302. First record12 published00EC944B, modem-read tail00ECAC3B, completed00FBCB73; second record14 published00F75310, tail00F76AE8, completed01008021. Both receipt histories were last absent00F8CED9 and first visible00F9190E. Their distinct bytes-ahead are136 and56. They have no history eviction. The closed-state bounds are unknown because both watchers had already finished before close, not evidence that close was present at receipt.

| Interval | First EFS, ms | Second EFS, ms |
| --- | ---: | ---: |
| Publication to observed modem read | 6.128 | 6.104 |
| Read to last sample without receipt | 795.294 | 91.121 |
| Receipt visibility bracket | 18.997 | 18.997 |
| First visibility to processed completion | 176.741 | 485.139 |
| Completion before client close | 1005.455 | 697.057 |
| Completion before first full-pool attempt | 7185.065 | 6876.667 |

This rules these two retained EFS records out as outstanding owners of the later full pool in this boot. It does not identify every later packet or imply all EFS traffic ended. Both EFS-before-close success and no WLAN had also occurred in IMG_9797, as the saved review already noted.

ELF RX014E103C, queue01750F3D, publication0176C248, completion01840D49. First full01696E1C, last full017284F4, first free017378D1. Acceptance to queue2555.649ms splits into1793.504ms before the first full rejection,658.101ms until a real slot release, and104.044ms release to queue. Queue to publication111.371ms; modem read6126us later. ELF completion first visible259.276ms after read with168 bytes ahead; native processing then takes605.767ms to owner completion. Original final ACK00DEB51E precedes ELF. IPA1, PD7fffffff, live37, WLAN RRQ0, WLFW0.

Compared with IMG_9846, pool wait fell1723.730→658.101ms and queue-to-publication248.218→111.371ms. But pre-first-full increased73.754→1793.504ms, so total acceptance-to-queue worsened1901.903→2555.649ms. This is not an overall speed improvement. Five admission attempts with two full-pool failures imply two additional failed attempts before success; this panel does not display their individual reasons/times or service entry clocks.

The offline source/replay review distinguishes the earlier gates from ordinary slot capacity. `observe_elf_window_admission` already records reason/time and both same-peer owners on every attempt, but stores only first failure, last failure and admission. IMG_9838 had an unpublished transaction4 gate before capacity; IMG_9843 admitted first try; IMG_9845 moved the delay to capacity/publication. These are relevant alternatives, not this boot's reconstructed sequence. The existing replays cover unpublished older owners, independent reference-credit pressure, global capacity, real retirement, blocked/uncertain writes and reset. Preserve every bounded attempt and service-phase clocks before choosing another scheduling change. No additional Pixel command is needed to establish the observations above.
