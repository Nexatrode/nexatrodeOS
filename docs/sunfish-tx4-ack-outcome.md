# Exact TX4 ACK follow-up outcome

IMG9953 resolved the ELF admission lead: all five failed attempts retained transaction 3 already published and transaction 4 still unpublished, with a same-peer guard rejection. ELF queued 35.099 ms after transaction 4 published. Its total Owner intake-to-admission interval was 2495.777 ms; transaction 4 queued-to-publication was 2534.373 ms. Transaction 3 completed before transaction 4 published. This is a current-boot finding, not a timing comparison with another boot.

The transaction 4 snapshot recorded 35 writer calls, including 31 first-failure pending-ACK observations. Borrowed-gate counts include 15 denied ACKs and four no-yield observations. These are counts, not time spent at each gate. Its mask `008724AC` includes bit 23, proving the existing one-shot ACK follow-up was attempted. The saved [credit ACK turn notes](sunfish-tx4-credit-ack-turn.md) already state that an attempt marker does not establish publication. Reusing the old timeline alone cannot disambiguate that call's returned result.

The new feature `sunfish-tx4-ack-outcome` inherits the admission-and-RX profile. It records CPU-only evidence around the existing call; it lends no additional turn and changes no eligibility, scheduling, FIFO/domain/route validation, advertisement-before-ACK, QRTR credit, retirement, backpressure, notification ownership, error return or unwind boundary. It performs no new device access or clock read. A bounded field in the first retained 3→4 node 0/port 9 pair is diagnostic only. Capture uses the exact opaque request, including owner and generation, and cannot authorize protocol work. Rendering and observation bookkeeping can affect wall timing; no speedup is claimed.

The result codes are:

| Code | Existing call result |
| --- | --- |
| 0 | No completed observation; use START/FIN to distinguish no attempt from an interrupted attempt. |
| 1 | Idle. A fresh-RX veto is separately recorded; Idle alone does not establish why the writer stopped. |
| 2 | AwaitingIntent. |
| 3 | Blocked without a committed read notification. |
| 4 | Blocked with a committed read notification. The waiting reply did not thereby commit. |
| 5 | A Session record committed. PUB_AFTER independently says whether the exact retained reply was fully published. |
| 6 | Error returned unchanged; publication after the error is unknown. |

RX_VETO covers the entry sample, the checked DATA cancellation and the checked read-notification cancellation. Its cached byte/early counts are recorded at the existing decision; a completed non-veto is zero, while no attempt, error or interrupted observation is unknown. Notification cancellation is kept distinct from lack of TX room before the old boolean return combines them. An unwind leaves START=1/FIN=0 and preserves normal quarantine. The capture freezes after the first completed observation, so ordinary fallback cannot overwrite it with a later success. PUB_AFTER is full host publication, not modem receipt, application acceptance or Wi-Fi startup.

WORK_BEFORE/AFTER are existing control-window RX+TX callback counts bracketing the one-shot after its ordinary positive ACK. They are recorded only if the journal's opaque handle equals the retained target. Saturated or overflowed counts are unknown. CMD/PARAM come only from a newly recorded committed TX header in that exact window: the total and TX count must each increase by exactly one with unchanged unparsed count. A returned enum, old header, failed write or missing journal cannot fabricate a command. Real zero-valued fields remain zero. The full journal keeps its existing first16/latest24 retention; omissions and unparsed callbacks prevent treating every count as a displayed row number.

The settled **TX4 ACK FOLLOWUP OUTCOME** panel contains:

- Rows 2–6: exact pair scope, capture START/FIN/result, transaction 4 and ELF clocks/durations, ordinal bracket, committed header and exact publication before/after, fresh veto bytes and early queued-record count. Unknown values are all ones. A cached empty view is not permission to bypass the fresh FIFO checks.
- Row 7: the existing **first-only** converted grant arm/advertisement/ACK/backing/request/exit evidence. It may describe an earlier grant; it is not implicitly the later ACK that triggered this follow-up.
- Rows 8–10: all priority and borrowed gates, calls/mask/transaction/bytes and ACK counts. These are the exact first-pair publication counters, not ELF's counters or durations.
- Rows 11–13: existing work start/end/finished/counts/omissions/unparsed/no-clock flags and prearm/own-return evidence. The window is retained by the existing typed producer. View endpoint filters do not create an identity join.
- Rows 15–24: all 40 positional retained headers. Columns are age, direction (0 RX/1 TX; `F` unknown), channel/GLINK command packed in 32 bits, full parameter, record bytes, QRTR type, source/destination ports (DEL_CLIENT payload node/port for type 6), QMI transaction/message packed in 32 bits, and QMI flag. Missing QRTR/QMI/DEL fields remain unknown. Physical consumption is not application dispatch; a prefix does not identify unshown payloads.
- Rows 25–28: the retained exact ELF blocker, independent ELF read/completion FIFO evidence, IPA/WLAN/WLFW/live services and independent post-publication receipt intervals. Owner intake is not raw FIFO arrival.

The original IMG9953, readable preview, transcription and arithmetic are preserved separately in `.cache/sunfish-native-wifi/private/device-elf-admission-between-IMG9953-v1`; the previous sealed profile remains unchanged. That boot completed IPA/ELF, with zero WLAN firmware requests and zero WLFW servers. Its post-admission sequence was a local RX_DONE, a TFTP-kind DATA reply and ELF DATA; three physical RX prefixes do not identify the TFTP application peer.

Offline gates include real checked Session/Adapter success, veto, backpressure, fault/unwind, foreign-handle and clockless cases; complete enabled/disabled IO/wire streams; all 40 physical header positions, sparse/error/foreign/unknown/high-bit data and both buffers; exact feature-off source recovery; full Owner/IRQ/Core suites, parent-equal 16 full exchanges, selected native stack, SDK/native/loader/report/CapDL reproduction, eight Normal-NC mappings, 304 capability negatives, image/verifier/log-bound title negatives, complete frozen review coverage and clean committed native identity. Selected stack excludes TLS, indirect calls and unrelated paths; whole-program worst-case stack is not established. The final manifest records actual counts and hashes.

After the image is independently sealed, cold boot to the bootloader and temporarily boot:

```sh
"$HOME/Library/Android/sdk/platform-tools/fastboot" -s 02281FQC200058 boot \
  "/Volumes/untitled/sel4-personal-os/.cache/sunfish-native-wifi/private/native-tx4-ack-outcome-v1/fastboot.img"
```

Wait for **TX4 ACK FOLLOWUP OUTCOME** to settle; upper/lower photos can preserve small journal rows. No device action is performed during preparation, and working Wi-Fi remains unconfirmed.
