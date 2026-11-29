# IMG_9851 — checked operation count dominates the pre-arm interval

Settled **TX4 PREARM OPERATIONS**, runtime error0, exact older3/newer4 peer0:9, frozen snapshot2. Association is to the supplied command/title and source3407ded2, imageSHA256 da62880761f69bee7a1b7ccf42547af70fc136e71172d4fd8aace8bb32b41d00; the handset image hash is not independently measured. Original HEIC, readable crops, all27 rows, arithmetic and association are private under `native-tx4-prearm-ops-v1/device-result/`. The delivery manifest remains immutable. No agent device action occurred.

Queue observation014533BD to first-arm observation01493507 is262.474ms, including262.146ms measured I/O and328us outside those calls. There are129 checked operations:29 status,29 cursor,10 reads and61 OTHER. The first arm is the existing measurement boundary; later converted-grant work is outside these totals.

| Category | Calls | Total ms | Displayed average us |
| --- | ---: | ---: | ---: |
| Status | 29 | 53.867 | 1857 |
| Cursor | 29 | 53.910 | 1858 |
| Reads | 10 | 18.587 | 1858 |
| OTHER, enclosing total | 61 | 135.781 | 2225 |
| RX length, within OTHER | 0 | 0 | unknown |
| TX writes, within OTHER | 3 | 5.585 | 1861 |
| TX-head stores, within OTHER | 3 | 5.614 | 1871 |
| RX-tail stores, within OTHER | 2 | 3.722 | 1861 |
| Barriers, within OTHER | 50 | 115.257 | 2305 |
| Notifications, within OTHER | 3 | 5.601 | 1867 |
| Unclassified, within OTHER | 0 | 0 | unknown |

Barriers account for43.97% of measured outer I/O and84.88% of OTHER. They include full native pre/post retained-domain validation and controller live-peer/ownership checks; `barrier_observe` also includes its existing observation. This does not assign115ms to a hardware barrier instruction. The four independently converted outer totals sum262.145ms,1us below the combined total; the seven OTHER subtotals sum135.779ms,2us below OTHER. Raw-tick MATCH1 establishes exact partitioning before conversion. STATUS isD26B, notD268; OTHER average is08B1, not0881.

The first-entry counter span is42.956ms while subtraction of displayed queue/entry timestamps yields42.953ms. Counter snapshots and clock stamps are separate observations; retain this3us boundary discrepancy and do not infer negative idle time from it or label it solely four-category rounding. It is immaterial to the much larger measured enclosing interval and exact raw-tick OTHER partition.

Three prearm passes, first eligibility gate3, queue/first flags121F and first writerFFFF0005/parameter1/result1 are retained. The source gate is lack of the borrowed-grant yield/converted-target entitlement, not no-fitting-intent. Own RX_DONE is observed01493405. One converted opportunity arms014934FF; its advertisement014AE566 and ACK014C59AE retain advertisement-before-ACK. Transaction4 publishes014A0D78, before that later advertisement; the full converted handshake is therefore not a prerequisite that kept this reply unsent. Publication calls4/mask3fa4, ACKsent1/doneAhead1 are lifetime aggregates rather than prearm-only counters.

Transaction4 RX014413A8/Q014533BE/P014A0D78/D0172C6E9. Receive→queue73.750ms; queue→publication317.882ms, versus1723.277ms in IMG_9850. This observer-only image did not add a scheduling optimization. Prearm passes fell12→3 and grant opportunities2→1; changed traffic and separate boots prevent attributing the whole difference to code speed.

ELF RX014BB100/Q016A0DA9/P016DD775/D017B2EB2. Receive→queue1989.801ms; first full-pool snapshot014CD1C0→first free0168758F is1811.407ms; free→queue104.474ms. Queue→publication248.268ms, publication→modem-read016DEFAB6.198ms, first-visible completion01771051→processed completion269.921ms with136bytes ahead. Four admission attempts are retained without omissions. The first opening owner to free is slot1 through a real RX_DONE: metadata06770005,52/52bytes, source5003→peer21, intent0. Its release is7us after the EFS2 completion below, consistent with that reply; this panel omits its exact reservation key, so timing/intent agreement alone is not an independent identity proof.

EFS1 pub00EC3E6C/done00F92FEC precedes close0103DFD8 by700.396ms. EFS2 pub00FA1FD3/done01687588 follows that close by6591.920ms and follows its publication by7230.901ms. This is a processed transport-completion observation, not a measured modem-read or FIFO-arrival time. Unlike IMG_9847/9848/9850, both EFS replies did not finish before close in this boot. Do not retire a published packet at client close to force the slot free. The original final ACK00DA409B precedes ELF. IPA1/live37/ELFcompleted1; WLAN RRQ0/WLFW0, PD7fffffff.

Offline source and saved-note review reconfirm combined cursor samples, barrier/observe pairs, adjacent boundary pairs and full Normal-NC table-pair validation already exist. `Ring::sample` uses status/cursor/acquire+observation; read consistency, consumption, write readback/head publication and doorbell boundaries add required barriers. The29 samples,3 committed writes/head stores/notifications and2 receive-tail stores are compatible with40 paired and10 plain barriers:29 sample acquires,3 pre-head releases,2 pre-tail releases,6 doorbell pairs; plus2 receive-read acquires,2 post-tail completions and6 write release/completions. This accounts for50 by source arithmetic, not a uniquely recorded per-call chronology. It is not evidence of50 removable duplicate barriers.

Earlier fault-order tests reject removing or moving the late cursor/doorbell checks and sharing status/cursor authorization. The existing complete I/O parity, native pre/post corruption cases and saved notes remain relevant. The result supports reviewing repeated complete checked operations and the EFS/ELF receipt backlog offline, while preserving those boundaries. Another ordinary advertisement or priority-only probe would repeat already demonstrated mechanisms. No additional Pixel command is needed to interpret this panel or perform that review. No new image is claimed ready by this evidence note.
