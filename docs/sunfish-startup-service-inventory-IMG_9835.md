# IMG_9835 — broader modem services are present

The settled MODEM SERVICE INVENTORY photograph has37 occupied slots (`LIVE=0x25`), not25 decimal. All37 service/packed-instance/node memberships match the saved Linux39-entry provider inventory. No native extras appear. Ports and slot order are deliberately excluded from the comparison. Slots25–3F are absent.

The two missing memberships are service51 decimal (`0x33`), packed instance`0x301`, node0, **CoreSight remote tracing**, and service69 decimal (`0x45`), packed instance1, node0, **WLFW**. Native already has IPA49/201hex and CoreSight51/201hex, plus the reference's remaining modem services. The earlier design note's prose incorrectly named51/301 as IPA49/301; its retained numeric reference table was correct. This result corrects that label.

This is evidence against a broad early modem startup stall. It narrows the missing progress to WLAN and the later tracing instance, without proving full modem functionality or a specific private WLAN-worker dependency. In the saved Linux trace, the first WLAN socket request is138.273848852s, CoreSight51/301 announces at138.452834s and WLFW at138.454084s. Both missing services appear after the firmware request; neither is established as a prerequisite for that request. The Android driver identifies CoreSight service0x33/version1; this comparison does not assign instance3 to a particular domain from unrelated board DTs.

All five locator requests queued; queued/completed name masks both equal0x75. Counts are one each for servreg, ELF, PDR, dump and AVS/audio, with no GPS or wlan/fw query. The reference also does not require a separate wlan/fw locator request before WLAN. Historical IPA completion is1; driver requests1 and pending ID unavailable. These fields do not indicate a missing queued IPA request.

The matching ELF reply has body-match1 and host-credit mask7. Native timing from the existing clocks:

| Interval | Microseconds |
| --- | ---: |
| ELF acceptance → queue | 2,602,691 |
| Queue → publication | 115,217 |
| Publication → modem FIFO read | 6,120 |
| Modem read → Core completion | 904,233 |
| Core → Owner completion | 18,422 |
| Acceptance → modem read | 2,724,028 |

Most of this reply's delay is before queueing, not transmission or modem consumption. Timing remains a candidate, not a proven proprietary timeout. The Linux ELF association uses sizes/order/intent identity and locator logs; its exact QMI request/reply body and transaction were not captured. `body-match` checks native encoding against the source-derived expected response, not a captured Linux payload.

The original final ACK completed at`00DA32E6`, before ELF acceptance`014A19C3`. Both EFS negative replies completed before their peer's close. The first TFTP request accepted after matching ELF completion is the73-byte MCFG read from peer0x4a. Four retained post-completion QRTR projections are RESUME_TX, DATA from0x4a to0x5000, DEL_CLIENT and DATA from0x4b to0x5000. The last DATA header alone cannot identify its path or TFTP operation. Global reads22, kind mask0x2e, committed MCFG length1; **WLAN RRQ0, WLFW0, PD state0x7fffffff**.

The next offline target is the exact ELF reply envelope and the acceptance-to-admission boundary in this current profile. Reuse the existing exact-request admission snapshots, receive/dispatch clocks and encoded response metadata together, so a future timing change has an identified gate. Do not infer a missing restart command, fabricate MCFG, bypass FIFO/grant/credit checks, or repeat a generic OACK/MCFG outcome probe. A new diagnostic should show the exact source/destination, transaction, length, confirm flag, offset/domain count and admission owners in one boot.

Private evidence is under`.cache/sunfish-native-wifi/private/native-startup-service-inventory-v1/device-result/`: original HEIC, readable image,64-slot transcription, numeric summary and machine comparison. All207 immutable delivered artifacts were rehashed unchanged; the original photo matches its archive. Association to the delivered image uses the command/title, not a measured handset image hash. No device commands were run during analysis.
