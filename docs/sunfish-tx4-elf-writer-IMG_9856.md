# IMG_9856 — ELF admission waits for ordinary transmit capacity

The TX4 AND ELF WRITER photo is associated with the immediately preceding manual boot command, source3a6330bc and imageSHA2563fe101e0ac0e16ea8448a5e1438024cd169b19aea34fef0186e19dcf63a8f948. It is not an independently measured handset image hash. The original HEIC, readable PNG, checked summary, arithmetic and association are private under `native-tx4-elf-writer-v1/device-result/`. The delivery manifest is unchanged. No device action ran during analysis.

Runtime error0; transaction4's complete work window contains2 RX/3 TX headers,5 retained,0 omitted/unparsed/clockless, finished1. Transaction4 RX0141AE61/Q0143A66C/P0147A840/D0171BD5A: queue-to-publication262.612ms. Both transaction4 and ELF completed. IPA1/live37/ELFdone1; PD7fffffff, WLAN RRQ0/WLFW0.

ELF RX014BFE2A/Q01690404/P016CCDF8/D017A2435. Receive-to-queue1902.042ms, queue-to-publication248.308ms, publication-to-Core-completion874.045ms. The directly converted displayed queue/publication span is248.307ms,1us below timestamp subtraction through independent conversion. No overall timing improvement is attributed to this renderer-only image.

| Boundary | Clock | Elapsed from previous boundary |
| --- | --- | ---: |
| ELF accepted | 014BFE2A | — |
| Receive pass end | 014CA611 | 42.983ms |
| Registry entry | 014CA631 | 0.032ms |
| Reply selected | 014CD639 | 12.296ms |
| First ordinary TX-pool-full snapshot | 014D1E25 | 18.412ms |
| First observed real slot release | 01676C24 | 1723.903ms |
| Owner reply queued | 01690404 | 104.416ms |

The first admission observation follows the first full snapshot by10us at014D1E2F: reason2, gates01. Source review identifies reason2 as no ordinary transmit slot, after same-peer eligibility. Gate01 describes the remaining multiple same-peer owners; it is not a universal requirement to wait for their returns. Transaction4 had already published before ELF acceptance. The existing third-reply policy is therefore not the first rejected condition in this boot. These three enclosing intervals reconcile exactly:73.723+1723.903+104.416=1902.042ms. They are elapsed observations, not an exclusive CPU breakdown.

Two writer callbacks are retained, finished1/active0/omitted0. The first packed choice0911FFFF is kind1 QRTR RESUME_TX, followed by09430005, the exact transaction5 ELF reply. Both recorded success. The writer summary and gates do not identify the earlier full-pool owner or classify all service work before it freed. The photo also does not show later admission attempts, first-release cause/identity or EFS receipt windows, although those are already captured in this feature closure.

Saved evidence already covers both alternatives. IMG_9847/9848 and9854 freed a QRTR RESUME_TX owner after both EFS replies had completed. IMG_9851 instead freed a slot close to a delayed EFS2 completion; that panel lacked an independent exact-reservation identity. The later release matcher was specifically designed to resolve that ambiguity without reusing an intent number as an identity. The present1723.903ms cannot be assigned to either old packet from duration alone.

The normal retirement predicate still requires actual GLINK completion and the corresponding QRTR condition. The saved Linux/Lineage GLINK handlers release the exact completed remote intent, while QRTR flow control is per destination. Linux has no direct equivalent of this fixed native eight-record pool. Neither source nor this timing warrants freeing a published packet at client close, growing capacity or bypassing credits. Existing Core/Owner/Router replays already exercise real RX_DONE release, QRTR-still-pending retention, correct later RESUME, first-free competition, single capacity retry, close handoff and faults.

The next step is presentation of the already-retained opening/latest eight owners, all admission attempts, first-release reservation, both EFS read/receipt/close histories, registry receipt clocks and capacity retry in one boot. This avoids another new transport probe and preserves a writer summary if delay shifts back after queueing. The exact current owner remains a hardware observation to collect; no new retirement or scheduling change is justified by this photo alone.
