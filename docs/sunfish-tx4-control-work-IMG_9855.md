# IMG_9855 — exact short transaction4 path, then an ELF publication wait

Settled TX4 RECEIVE CONTROL WORK, runtime error0. Association is to sourceb2a3871e/imagea7c8169e4f5398666152e7a0b02b277d49f2f0b0194976adcd373485ca7b5f5c through the supplied command/title, not an independent handset hash. Original HEIC, readable views, all displayed summary fields and three exact wire records, arithmetic and association are private under `native-tx4-control-work-v1/device-result/`. The delivery manifest remains immutable. No device command ran during analysis.

The window starts01469FDC, ends014945F5, FIN1. It contains exactly one accepted RX and two committed TX records: retained3, omitted0, unparsed0, unknown clocks0. No middle loss or missing-header qualification is needed for this short interval.

| Observed event | Clock | Relative to window start |
| --- | --- | ---: |
| Modem GLINK intent request7, channel2,52bytes | 01477CF6 | 56.602ms |
| Host GLINK RX_DONE6, channel1, local intent3C | 01486D32 | 118.102ms |
| Host GLINK DATA9, channel1, remote intent10,240wire bytes | 014945E7 | 173.579ms |

The DATA is QRTR type1, source4003→peer9, QMI response flags2/transaction4/message21. It is the expected registry response identity, not a QRTR credit or TFTP packet. No advertisement5, grant ACK8, QRTR credit, other service reply or repeated request went out ahead of it within this exact complete window. The return ID is3C, not25C; the full-resolution crop resolves it.

The two ordinary priority observations both encounter a pending intent ACK. Borrowed eligibility first records denial gate1 once, then selected gateB once. All other grant gates are zero. ACK sent/blocked0, receive-done ahead1, advertisements ahead0. Source review follows Commit::ReceiveDone: only after the real returned-buffer write commits may a pending full-pool denial reserve newly free backing, become positive and arm the exact converted registry opportunity. That existing bounded opportunity can publish transaction4 before the later grant advertisement/ACK. Neither latter packet occurred inside this scope, so do not claim their handshake completed here. The gate counts do not independently identify the new backing ID or assign every microsecond to denial. There is no recorded credit preemption or blocked/uncertain callback in these summary observations.

Transaction4 RX01434ACB/Q01469FE5/P01494602/D0176EBEC. Queue→publication173.597ms. Direct work span173.592ms differs from displayed-stamp subtraction by1us through independent conversion. Prearm contains58 checked calls/117.994ms in118.164ms, leaving170us outside measured I/O;14 samples,4 reads,1write and1RX-tail store. There are22 barriers/51.006ms, one prearm Core pass and two publication calls. Average checked-call cost2.034ms remains near the2.020/2.032ms in IMG_9854/9851.

The large11-RX/13-TX,657-call pattern from IMG_9854 did not recur. This boot identifies the complete short path; it does not retrospectively name the omitted older boot's extra packets. This observer did not introduce a scheduling fix. The stable per-call cost and varying amount of work remain the useful comparison.

ELF receive014D9CDF→queue014EB020 is70.465ms, while queue→publication0160BC2D is1182.733ms. Completion01799691 follows another1628.772ms. Original final ACK00D993AD and both EFS completions00F93440/00FA89A4 precede ELF. IPA1/live37/ELFdone1, PD7fffffff; WLAN RRQ0/WLFW0. Faster transaction4 and prompt ELF admission have not produced WLAN startup in this boot.

Saved notes already contain this alternate fast-admission/slow-publication pattern: IMG_9843 admitted in73.694ms then waited1176.883ms to publish; the subsequent renderer-only IMG_9845 instead moved the wait into admission and showed only a247ms queued interval. Switching panels between boots could therefore hide whichever phase happens to be slow. The existing exact ElfWriterTrace, full eligibility arrays, queued-turn record and admission ledger are already active in this profile. The next display should show that stored writer evidence alongside the scoped transaction4 history, adapting the detail space to a short versus long transaction4 capture. Do not add another priority or validation shortcut merely to move the delay again. The final successful ELF write may lack a completed retained writer record; active/finished/omitted flags must remain visible, as the existing queued-writer notes explain.
