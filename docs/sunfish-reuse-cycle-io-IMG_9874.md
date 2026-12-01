# IMG_9874: the narrow cycle capture did not arm

Settled **REUSE CYCLE IO COSTS**, associated by requested command/title with sourceaf93ec2d and imageSHA256475d6cad9cd6af673eb7cb272bf8eace5b65fb336eaa8bf62537edb0fb294da7. No handset image hash was measured. The raw HEIC, inspection JPEG/crop, transcription and no-target replay output are private under the delivered profile's `device-result/`. All172delivered top-level artifacts remain immutable.

## What is directly established

Runtime error0. Cycle N0, omissions0, cached veto0, matched heads0 and consumed0. All four phase-valid counts are0; every phase/cycle value is unknown, not a measured zero duration. The separate TX4 work trace has unknown start/end and zero RX/TX/shown/omitted counts. Target publication calls/mask/ACK sent/blocked are unknown. Therefore the intended per-cycle cost breakdown was not exercised in this boot. A missing backend counter alone would not explain N0 and the absent work window: opportunity metadata would still have been retained.

IPA completed1, live flags1F, registration1, driver1, commitments4, responses1 and no pending message. ELF completed1. PD7FFFFFFF, live services24hex=36 (previous boot37). **WLAN firmware requests0 and WLFW servers0.** The absent inventory cannot identify which service differs. There is no new WLAN milestone.

## Startup order changed

TX4 receive01252160/queue016EE739/publication01798B4F/completion017E92CE. Displayed receive→queue0049C5D8 =4834.776ms; queue→publication000AA416 =697.366ms. Subtracting converted receive/queue stamps gives4834.777ms, the expected1us rounding difference. Compared with9873, the queue wait is shorter by1190.684ms, but the prequeue wait is longer by4120.064ms. It is not an overall TX4 speedup.

ELF queue0141A193/publication01539DB1. Displayed receive→queue00011EEA =73.450ms and queue→publication0011FC1E =1178.654ms. The latter is974.850ms longer than9873's203.804ms. The ELF receive/completion stamps' last byte is less crisp; no conclusion depends on inventing those digits. Completion is explicitly1.

ELF publication precedes TX4 admission by1788.296ms. On9873 TX4 published before ELF queued. This boot therefore did not repeat the same observed startup ordering, even though the image changes only observation.

## Why empty capture is possible

`Session::queue_reply` captures the narrow registry pair only when transaction4 is admitted to peer0/9 while its selected existing same-peer transmit owner is transaction3. A normal completed/admitted transaction4 alone does not guarantee that diagnostic pair. `registry_prearm_queue_matches` then requires that exact live pair; `arm_registry_work` uses it. `reusable_ack_after_tx4_return` additionally requires a pending positive ACK, the exact returned available reusable buffer and the matching unpublished target. Only that ordinary Owner opportunity creates the parent ACK watch and new cost record.

The absent work trace and unknown publication counters are consistent with the narrow pair not being captured under this different order. The screen does not show the prior transmit owner or every admission predicate, so it cannot prove whether transaction3 was already retired, ELF occupied the earlier slot, or another admission condition differed. Nor does N0 prove that no ordinary receive/return cycles occurred elsewhere.

The existing actual FIFO absent/frozen-target case was rerun and passed: it correctly makes the ordinary return without lending the extra ACK turn. That synthetic prefix validates the gate's behavior; it does not reconstruct this handset boot's unseen prior owners. Full source checks show both ordinary and third-ELF queue paths call the work-arm helper, so an omitted call on those two paths is not established as the cause.

## Next offline scope

The capture is too specialized to provide costs across all observed startup orders. Replay a nonoverlapping/staggered registry admission and ordinary receive/return cycles without the narrow3→4 pair. Define passive observation for those paths, with explicit arm/skip reason and original packet identity, while leaving the functional extra-ACK eligibility, all FIFO/generation/fault checks, grant advertisement/ACK ordering, QRTR credits and Owner/group budgets unchanged. Do not repeat the same image expecting N to become nonzero, infer zero-cost work, or weaken the gate to force a diagnostic hit. No additional Pixel command is needed for that offline work.
