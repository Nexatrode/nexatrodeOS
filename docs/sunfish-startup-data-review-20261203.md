# Startup, locator and storage comparison after IMG_9920

Offline review on December 3, 2026, against the delivered FAST STARTUP OUTCOME image, source revision `e052333ecc2d5b9bf7d5f2785ec08fff99595019`. No driver, scheduling, FIFO, grant, credit, mapping or file policy changed. No handset command ran and no new boot image was built. Private checks and reproducible scripts are under `.cache/sunfish-native-wifi/private/startup-data-review-20261203-v1/`; `check.py` binds hashed inputs and successful fresh encoder/storage replay logs in `review.json`. Original/readable copies of IMG_9920 are archived there. Image association uses the user's supplied panel/title, not a measured handset image hash.

## What the latest boot establishes

IMG_9920 shows live IPA flags `0x1f`, no pending IPA request, no failure or timeout, ELF body-match/completion and all three exact ELF host-credit milestones set. Original peer `0x1f` sent DATA and its final ACK completed before its close. The first TFTP request accepted after matching ELF completion is a 73-byte MCFG RRQ from peer `0x49`. The retained MCFG ERROR1 completed before its close. WLAN RRQs and WLFW servers remain zero; PD state is `0x7fffffff`.

These observations establish completed host protocol stages in this boot. They do not prove every modem application deadline or application-level acceptance. Body-match compares a source-derived fixture, not captured Linux QMI bytes. The first-post-ELF observation is host acceptance order, not remote generation time. Independent MCFG/global-file observations are not joined merely by port equality.

## Input bytes agree with the successful Linux boot

The archived successful October 25 cold boot's `efs-before.sha256` agrees with all four prepared native EFS files: modemst1, modemst2, fsg and fsc. Their sizes and complete hashes were freshly checked. The archived after-start source checks report all four unchanged. Exact complete copies of all four blobs are present in the delivered native ELF, SHA-256 `de4a93a08813ab7f6305a95bdab9c75745ff061806d1e18c4808946d7c8fe2ea`.

The complete packed modem, IPA firmware and 3,751,004-byte WLAN firmware likewise match that Linux boot's input manifest and are embedded byte-for-byte in the same ELF. Thus seven selected input blobs match. This checks build inputs and embedding; it does not establish which bytes the modem loaded or received in the native boot. It also does not establish that October's EFS snapshots represent today's persistent Lineage state.

## Locator data agrees; an actual payload capture is still absent

Fresh compilation of the saved Linux C encoder, original descriptors and SM7150 topology agrees with native encoding for seven offset-zero replies: servreg, PDR-enabled, dump-disabled, AVS/audio, ELF, WLAN and GPS. The ELF expected-body constant also matches. This is one fresh test covering seven replies, not seven separately captured device exchanges.

The encoder test's mapper file is byte-identical to the saved working-kernel mapper source. The verified modemr/modemuw JSON manifests agree on the modem domains; `kernel/elf_loader` and `wlan/fw` map to `msm/modem/wlan_pd`, instance 180, with no service data. The successful Linux locator log lists the same six servreg domains, the empty PDR/dump maps, AVS/audio and ELF. There is no demonstrated missing extra `wlan/fw` query before firmware loading.

The [pinned Linux mapper](https://github.com/miromraz/linux/blob/2267e248204e7e051e0f7355298949a6440de579/drivers/soc/qcom/qcom_pd_mapper.c) returns locator data; it does not issue a command to start WLAN. The saved successful trace does not contain raw ELF QMI request/reply bodies, so the source comparison cannot supply that missing device evidence.

IPA request `0x23` is also not a newly discovered omission: the pinned Linux IPA server registers only `0x20` and `0x35`. The native unmatched-request policy and earlier physical `0x23` observations were already documented in `sunfish-mpss-9222-investigation.md`. Ignoring it does not install filters or prove universal firmware compatibility; no new handler is justified by this boot.

## Fresh replay of Linux's storage startup

The original successful journal identifies four opens, one allocation of `0x200000` bytes at `0xfde01000`, and these four reads before the initial TFTP write:

| Partition / returned handle | Starting sector | Sectors | Shared destination |
| --- | ---: | ---: | --- |
| modemst1 / 0 | 1 | 1 | `0xfde01200` |
| modemst2 / 1 | 1 | 1 | `0xfde01200` |
| modemst1 / 0 | 2 | 4094 | `0xfde01400` |
| fsc / 3 | 0 | 128 | `0xfde01000` |

A newly compiled replay uses the delivered feature closure, production Owner/FIFO/QMI server code and verified RAM-shadow provider, with the actual private snapshot bytes and simulated shared memory. It reconstructs those nine journal-derived requests and nine client closes, including the original returned handle values. All requested bytes match their exact source sectors; all four shadows and source files remain unchanged. Nineteen bounded copy chunks complete per replay.

The replay passes three modes: immediate receipts, delayed receipts with GLINK completion first, and delayed receipts with the QRTR side first. Retrying a retained reply does not repeat storage effects. The compiled fixture reports one test containing all three modes. These are reconstructed requests, not captured raw Linux QMI packets, native handset scheduling or a model of the private modem worker.

## What remains unresolved and the next discriminator

The latest panel does not identify the native storage requests' partition, sector, count, shared destination, copied-byte evidence or every reply's exact receipt. Existing storage reporting retains aggregate counts/current work and the first 4094-sector reply milestones; it is not a full data ledger. Earlier nine-request/nine-reply photos cannot fill those fields for IMG_9920. Matching snapshots and a passing replay therefore do not prove an identical physical startup storage exchange.

The successful Linux boot requests WLAN before MCFG exists and accepts unavailable ruleset/modem_efs files. Those already-reviewed negative replies are not a demonstrated initial-WLAN prerequisite. No source/data mismatch found here justifies fabricating MCFG, inventing a restart operation, changing grant/credit order or adding another generic ELF writer turn.

The next useful hardware discriminator is an exact native startup storage record: partition binding, each vector's sector/count/shared range, result and matching reply publication/completion, tied to the existing original-write, IPA, locator and WLAN outcomes. Reuse retained fields where available and keep additional observation bounded; any new data digest or sample must explicitly account for its timing cost. This is a proposed diagnostic, not an already prepared image or a proven storage root cause. Do not rerun the unchanged image expecting it to supply these missing fields.
