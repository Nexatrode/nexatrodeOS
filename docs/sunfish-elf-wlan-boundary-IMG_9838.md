# IMG_9838 — ELF envelope agrees; admission hits an unpublished owner, then a full pool

The settled **WLAN ELF BOUNDARY** photograph is associated with the delivered`native-elf-wlan-boundary-v1` command/title, source`64cfe47685b6b69d11a88f0f3a351f38b5ada756`, image SHA256`8f5193e53f5466412724b534f7f810e71e5d5179ad6c07adfcd9765b6149aea0`. This is not an independently measured handset image hash. All218 immutable delivery artifacts rehash unchanged. Original HEIC, readable image, all numeric rows, arithmetic and verification are retained separately under the profile's`device-result/`. No device command ran during analysis.

## Current admission path

Five admission attempts comprise four failures and success. Wait counters are`0 / 1 / 3 / 0 / 0 / 0`: one same-peer ownership rejection and three ordinary transmit-capacity rejections. The latter source path is precisely`free_tx_slot()==None`, before reference-credit reservation. These observations do not prove that credits or fitting intents were available at each unsuccessful check.

The first failure at`015888D3`, sequence1/reason1, has two older registry owners and gates0x19. Transaction3 is fully published, owns remote intent4, flags0x3b. Transaction4 has flags0x28: unstarted, no remote slot, local reference retirement condition set and reference-flow token retained. It cannot satisfy the bounded overlap requirement until publication. Transaction4 subsequently publishes at`015F6708`.

The last failure at`016DDD42`, sequence4/reason2, has both transactions fully published with flags0x3b and distinct intents4/0x10. Gate1 records two owners; this is permitted by the existing selected third-ELF reply policy. That check failed for ordinary TX capacity, not the old same-peer two-reply bound. The other six transmit owners are not printed, so their identities cannot be copied from older boots.

Exact admission at`017066F0`, sequence5, still has both older owners and gate1, with no prior matched registry receipt. Owner queue time`017066F6` follows6us later. Their exact Core receipts occur later: transaction3 at`01771AAC`, transaction4 at`0179C1B7`; ELF transaction5 at`017FED1C`. No receipts were omitted. Thus ELF admitted and published before either older GLINK completion; it did not wait for either old intent to retire. The separate completion-slot lifetime Boolean is0, consistent with those late receipts; it does not describe the separate capacity-retry trace, which this panel omits.

## Where time went

| Interval | Microseconds |
| --- | ---: |
| ELF acceptance → receive-pass end | 958,869 |
| Receive-pass end → registry entry | 36,712 |
| Registry entry → first ELF selection | 12,171 |
| Selection → queue | 1,584,584 |
| Acceptance → queue | 2,592,336 |
| Queue → publication | 111,360 |
| Publication → modem FIFO read | 6,091 |
| Acceptance → modem FIFO read | 2,709,787 |
| Last capacity rejection → exact admission | 166,318 |

The displayed first phase is958,868us,1us lower than subtraction of separately converted timestamps; this is normal conversion rounding, not a matching inconsistency. First/last checks plus counters do not assign all selection-to-queue time to remote waiting or reconstruct intermediate service turns.

Importantly, transaction3's exact completion was already FIFO-visible at`016C828F`, **88,755us before the last full-pool rejection** and255,073us before admission. It had104bytes ahead at that visibility sample. The validated consumer reaches the matching completion694,301us after first visibility. That is a concrete receive-processing opportunity: reaching the real completion through normal FIFO processing could release an occupied record sooner. It does not authorize treating producer visibility as completion, skipping the104bytes, bypassing checks, or claiming a matching free slot continuously existed before consumption. TX3's first-visible bound survives one history eviction; omitted older samples prevent inferring a complete earlier history.

For ELF itself, the modem reads at`017231C1`; its matching completion is first visible at`017626F3` with168bytes ahead,259,378us after read, and Core consumes it640,553us later. Owner records it18,331us after Core. Modem FIFO consumption is a transport observation, not proof that the private WLAN worker accepted the locator result.

## Envelope and startup outcome

The actual queued ELF datagram is host node1/port0x4003 → modem node0/port9, transaction5,88bytes, confirm1. Request offset0, total domains1, returned rows1; body match1 and host-credit mask7. This agrees with the expected route/transaction/one-domain response shape. Body match is checked against the source-derived QMI success/revision/`msm/modem/wlan_pd` instance180 encoding, not an exact captured Linux QMI body. No obvious envelope mismatch is exposed.

Original final ACK`00D97E2A` completes7,297,660us before ELF acceptance`0148D8A6`. All five locator requests queue and queued/completed name masks both equal0x75. Historical IPA complete1, current remote service count37, PD state0x7fffffff, **WLAN firmware RRQ0 / WLFW0**. The live count is consistent with IMG_9835, but this panel does not reprint all memberships and cannot establish that every entry is unchanged. ELF completed without a WLAN milestone.

## Avoid repeating old fixes

[IMG_9725](sunfish-elf-tx-slots-IMG_9725.md) already identified a full-pool mix of published owners and unstarted packets; [IMG_9726](sunfish-elf-capacity-retry-IMG_9726.md) verified the bounded first-free retry; [IMG_9803](sunfish-elf-pool-release-IMG_9803.md) showed why an unpublished-reply path needs different evidence. Those mechanisms remain in the current profile. Do not reimplement the third-reply allowance, early-retire an owned buffer, infer today's unseen six owners from IMG_9725, or assume the capacity retry did not run merely because the other completion-slot Boolean is0.

The next offline target is normal receive progress while an actual full-pool ELF wait exists: compare the already-visible transaction3 completion and its104 preceding bytes with the existing first-free retry/handoff replays and source. Determine whether an earlier bounded receive opportunity can reach that real completion before another admission check while preserving all FIFO checks, grant advertisement/ACK order and QRTR credit turns. The current photo is sufficient for this analysis; no repeat boot of this image is needed. A further diagnostic should only be requested if existing retained traces/replays cannot distinguish the specific scheduling boundary. Neither the observed2.71second acceptance-to-read interval nor Linux's much shorter reference interval proves a private timeout or guarantees that faster ELF delivery alone starts WLAN.
