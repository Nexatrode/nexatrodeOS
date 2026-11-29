# First-release FIFO review after IMG_9846

This is an offline comparison, not a new diagnostic image or a scheduling fix.
The settled ELF ADMISSION POOL result retains raw evidence under
`.cache/sunfish-native-wifi/private/native-elf-admission-pool-v1/device-result/`.
Its six published/two unsent owners match the broad pressure class previously
seen in IMG_9726: three TFTP ERROR replies, two registry replies, two QRTR credits
and one unsent IPA DRIVER_INIT_COMPLETE response. The exact first release is
slot1, GLINK RX_DONE, opening owner host1:5003 to modem0:22, remote intent0,
opcode5, aligned length52. ELF uses the same slot104.419ms after release.
First full to release takes1723.730ms. Ownership at the full snapshot is not a
final-delivery inventory, and opcode/route alone do not identify a file.

## What the saved observations establish

- IMG_9775's exact first modem_efs reply was consumed6.200ms after publication,
  but its matching receipt stayed absent until more than7.65s after observed
  consumption. Only164.275ms of that run's receipt interval followed visibility.
  That specific old run was not an eight-second host receive backlog.
- IMG_9776 shortened the first exchange and completed it before close; its second
  reply still completed late. Peer-port roles swapped relative to the prior boot.
- IMG_9797 admitted the exact second EFS overlap and completed both replies before
  close. WLAN RRQ/WLFW remained zero. This is an established result, not an
  unresolved overlap experiment to repeat as a WiFi prerequisite.
- IMG_9846 confirms the existing capacity retry again works. Its screenshot has
  no first-freed reply publication, modem-tail or matching RX_DONE visibility
  bounds, so the1723.730ms cannot be assigned to modem return or host processing.

## Current observer coverage explains the missing evidence

`qcom_fifo_efs_reply::watched_index` selects startup entry3 when EFS overlap is
enabled, and entry2 otherwise. Native enables overlap; its sole EFS FIFO watcher
therefore follows the **second** EFS reply. `efs_overlap_owner_pair_keeps_independent_matching_receipts`
explicitly checks that binding. First-EFS lifecycle clocks remain in entry2, but
its independent modem-read/receipt-visibility window is not retained alongside
entry3. Ruleset FIFO watchers similarly cover selected actual records, not any
packet merely because its peer is0x22. Ports are not stable path identities.

The current full-pool slot projection has route, operation, length, QMI metadata
and remote intent, but not the opaque QRTR reservation sequence. That sequence
is retained in StartupRead and the existing FIFO watcher. A future correlation
must use the actual reservation/lifecycle and reject ambiguity or a missing
match. A same-port or reused-intent guess would not establish the current target.

The smallest useful next measurement is to retain the first EFS FIFO observation
alongside the existing second-reply watcher, and correlate the freed slot with
its exact record identity. If the freed packet is a different request/path, show
that mismatch instead of relabelling it EFS. The needed milestones are checked
publication, observed modem TX-tail crossing, matching receipt last-absent/
first-visible bounds and actual completion/retirement. No new priority, extra
credit, speculative buffer retirement or weakened FIFO validation is justified.

## Source and replay check

The delivered current-profile Owner binary was hash-verified and five relevant
cases rerun: independent EFS receipt orders, foreign-receipt/close isolation,
late-visibility history, both published buffers surviving close, and original-
reservation protection across slot reuse. All passed. This reuses the verified
binary, not a fresh compilation or handset timing reconstruction; logs are in
`device-result/IMG_9846-offline-review/`.

The saved Linux journal shows a missing modem_efs rejection at177.040307s,
followed by the first WLAN firmware RRQ at178.730030s. The saved tqftpserv source
sends ERROR1 on failed open and returns. That supports the negative-reply policy;
it neither supplies the closed modem's receipt schedule nor proves that faster
EFS alone launches WLAN.

References: [first EFS FIFO result](sunfish-efs-reply-fifo-IMG_9775.md),
[first service handoff](sunfish-efs-service-handoff-IMG_9776.md),
[completed overlap](sunfish-efs-reply-overlap-IMG_9797.md),
[prior capacity retry](sunfish-elf-capacity-retry-IMG_9726.md).
Local primary files: `.cache/sunfish-mobian-comparison/device-runs/cold-wifi-20261025T200752Z/journal-final.txt`,
`.cache/sunfish-mobian-comparison/wifi-preparation/source/tqftpserv/tqftpserv.c`,
`rust/src/qcom_fifo_efs_reply.rs`, `rust/src/qcom_startup_prerequisites.rs` and
`rust/src/qcom_glink_fifo.rs`.
