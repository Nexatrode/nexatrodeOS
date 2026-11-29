# IMG_9850 — pre-arm delay is overwhelmingly inside measured transport I/O

The exact3/4 pair is frozen, peer0:9, error0. Raw photo, full-resolution I/O crop, transcript, arithmetic and command/title association are private under `native-tx4-publication-window-v1/device-result/`. Built source dee6932a; association is not an independent handset image hash. No device action was run by the agent.

Transaction4 RX/Q/P/D:014014FE/0146EFC3/01613B50/017A594E. Receive→queue449.221ms, queue→publication1723.277ms. Queue observation0146EFC2→first Adapter0148143C is74.874ms; first pre-arm Core entry01482C1B. Queue observation→first arming observation015B2C26 is1326.180ms. The measured I/O interval is1309.909ms (98.77%); only16.271ms is outside those calls. Before first Adapter entry, measured I/O is74.805ms. This is the I/O-dominated state already distinguished from the old pre-writer repaint gap; repeating the paint fix is not justified.

| Disjoint queue-to-arm I/O category | ms |
| --- | ---: |
| Status/observation | 274.553 |
| Cursor/descriptor | 274.739 |
| FIFO read | 109.435 |
| Other: writes, cursor stores, barriers, notify | 651.181 |

Individual converted categories sum1309.908ms,1us below the directly converted1309.909ms total. The full-resolution crop resolves STAT00043079 and OTHER0009EFAD; a low-resolution reading that substitutes43879 or9EFA0 gives a false discrepancy. Each outer operation includes the complete native retained-domain wrapper, controller action and post-check; these totals alone do not partition validation versus body time.

Twelve pre-arm Core passes are retained. Queue flags1202 show a fitting buffer, queued reply and current receive identity; its own return was already complete (bit0 clear). First flags1206 add a pending negative grant ACK. First borrowed eligibility gate1 means denial. The first actual writer commits GLINK RX_DONE command6 for intent44, result1. Missing OWN_DONE time does not mean a pending own return: that transition preceded queueing.

Frozen publication counts18 calls, mask63fac. All18 ordinary-priority observations see a pending grant ACK. Borrowed-grant first-failure counters are denial14, no backing1, no yield1, credit1 and selected1; other gates0. ACK sent1/blocked0, receive-done controls ahead14, advertisements ahead1. These are aggregate observations over the publication lifetime, not timings or proof all14 returns happened before first arming.

There are two converted opportunities; only the first lifetime is retained. First backing55/request3b has224 bytes/sent0, consistency1. Arming015B2C1C, entry015B742E, choice015B7441, exit015B7442, cause5 and gate10 record the existing bounded ready-credit turn. Choice is command9, transactionFFFF, intent5, committed result1, QRTR credit source1:4003→0:9. Advertisement015CDB7E follows91.965ms after that choice, ACK015E372D another89.007ms later. Transaction4 publishes197.667ms after that ACK. With a second converted opportunity and only first-choice retention, the final197.667ms is not assigned exclusively to one grant. Advertisement-before-ACK and the credit's actual turn are preserved; no failed callback or skipped credit is demonstrated.

ELF RX014C3F3A/Q0170AF88/P017263D6/D01808965. First two failures remain same-peer gate19 with unstarted transaction4 flags28; subsequent capacity begins016509DF. A real QRTR credit RX_DONE frees slot0 at016F183F, then the normal retry queues ELF104.265ms later. Acceptance→queue2388.046ms, queue→publication111.694ms, publication→modem read6.169ms. This is about180ms less acceptance→queue than IMG_9848, but separate boots and changed display work do not isolate a protocol speed improvement. Transaction3 receipt has104 bytes ahead and is processed696.465ms after visibility; one history eviction is explicit. Both EFS replies finish before close. Original final ACK precedes ELF. IPA1/live37/ELF completed1, PD7fffffff, WLAN RRQ0/WLFW0.

Source review confirms combined cursor sampling, barrier/observe pairing, retained expected table images and Normal-NC paired table comparisons are already active. Full domain checks and their fault boundaries must stay intact. The native pre-arm WindowTiming currently retains only four category totals; the remaining eight array entries are zero, not recorded detailed operations. The smallest next measurement splits OTHER into the existing operation tags using the already-measured elapsed time, with per-operation counts and explicit unclassified/saturation handling. It needs optional counter storage/bookkeeping but no extra clock, shared read, validation, writer or scheduling opportunity. Disjoint subcategories partition OTHER and must not be added to it. Review existing fault/order replays before selecting an actual validation optimization.
