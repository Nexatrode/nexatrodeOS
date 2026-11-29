# IMG_9845: queue delay was admission pressure, then credit and ELF

Settled **ELF QUEUED WRITER**, runtime error zero. Private raw photograph,
transcription and interval arithmetic are under
`.cache/sunfish-native-wifi/private/native-elf-queued-writer-v1/device-result/`.
All 273 delivered artifacts were rehashed unchanged. Title/command association
is not an independent handset image hash.

ELF acceptance/queue/publication/owner completion are
`014E477E / 016B25BA / 016EEAF2 / 017C30B1`. Acceptance to queue is 1891900 µs;
queue to publication is 247096 µs. The early receive handoff ran (flags3), with
42820 µs in the displayed acceptance-to-receive-end phase. Selection to eventual
queue is 1836839 µs. Four admission attempts were recorded. Full-RX flags7 mean
its one-shot ordinary pass ran and retry was considered; this photo does not
show the retry result or transmit owners. Do not infer all three failure reasons
or a particular freed slot from those aggregate flags.

The queued writer turn entered `016BB4E8`, returned `016D2033`, flags0f, RX1/TX1.
Two complete writer records were retained; none omitted:

| Packet | Start/end | Callback | Duration, µs |
| --- | --- | --- | ---: |
| QRTR RESUME_TX credit, kind1 | 016C90E0 / 016D201F | success | 36671 |
| Exact ELF reply, kind4, transaction5 | 016E5B85 / 016EEAE0 | success | 36699 |

Queue to first writer is 92966 µs; the gap between calls is 80742 µs; final
writer end to publication is 18 µs. Their sum with both call durations is exactly
247096 µs. Displayed independently converted gap/first-call figures differ by
one µs. First record packed0911ffff has fitting-buffer flag but not exact-ELF;
second09430005 has fitting and exact-selection flags. Both use GLINK DATA
command9. Publication maska8 and ordinary gates6/7 each1 match other-data credit
then selected ELF. Borrowed-grant gate0 counted2 (no ACK); ACK sent/blocked/work-
ahead counts are zero. No missing-fit or blocked/uncertain callback is recorded
in this two-call window. The source of runtime work inside the inter-call gap
is not identified by this panel.

The modem read was observed at016F02CA, 6104 µs after publication. RX_DONE was
visible at0178179A with136 bytes ahead; core completed017BE91C and owner017C30B1.
All five locator replies and ELF completed, masks75. The expected88-byte response
has body-match1 and host credit flags7. Original final ACK00DC1484 precedes ELF.
IPA complete1, live-service count37, PD7fffffff, WLAN RRQ0 and WLFW0.

IMG_9843 instead admitted first try in73.694ms but took1176.883ms after queue.
This image only changed display selection, so different timing is not a proven
policy improvement. Admission pressure and publication scheduling vary across
boots. Retain both summaries when exposing the existing pool snapshots.
