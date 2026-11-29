# IMG_9843: ELF EARLY SERVICE

The correct settled panel has runtime error zero and early-handoff flags 3:
enabled and consumed. Its four RX / six TX counts describe the entire owner
pass, including records preceding ELF acceptance; they do not claim one packet
was processed in that entire pass. Normal admission succeeded on the first try,
with no failure snapshot. The optional full-pool receive turn was not needed.
Private original, transcription and intervals are retained under
`.cache/sunfish-native-wifi/private/native-elf-early-service-v1/device-result/`.
All 263 immutable build artifacts were rehashed unchanged. Command/title
association is not an independent handset image hash.

| Interval | IMG_9842, µs | IMG_9843, µs |
| --- | ---: | ---: |
| Acceptance to receive-pass return | 868677 | 42981 |
| Acceptance to queue | 935737 | 73694 |
| Queue to publication | 170833 | 1176883 |
| Acceptance to publication | 1106570 | 1250577 |
| Publication to observed modem read | 6084 | 6113 |
| Acceptance to observed modem read | 1112654 | 1256690 |

The early receive handoff operated as intended, but total time to modem read
increased by 144036 µs. Do not describe this boot as faster delivery. The new
wait is after queue admission. Original absolute clocks are accepted 014DEE26,
receive end 014E960B, entered 014E9629, selected 014EC5F9, queued 014F0E04,
published 01610337, modem-read observation 01611B18. The displayed first phase
rounds to 42980 µs; separately converted timestamps can differ by one µs.

TX3 published at 0135CAFE and TX4 at 01499905, both before ELF acceptance.
Their owner completions were 0175896E and 01772631, both after ELF publication.
Thus neither earlier publication nor an unconditional wait for those completions
accounts for this queue-to-publication interval. This does not rule out later
transport traffic, grant ordering, credit priority, a missing fitting buffer,
FIFO backpressure or service scheduling.

The modem-read observation precedes matching RX_DONE visibility by 809188 µs.
Completion first appeared at 016D73FC with 120 bytes ahead; core completion was
01798763 and owner completion 0179CF43. The eight-byte receipt seen in the FIFO
and its later processing do not prove private modem application acceptance.

The response is the expected 88-byte transaction-5 ELF reply, source 1:4003 to
0:9, offset zero, one domain and row, body-match 1, host credit flags 7. ELF and
all five locator replies completed, masks 0x75. Original final ACK completed
at 00DA28B8, before ELF. IPA completed and live-service count is 37. PD state is
0x7fffffff; WLAN RRQ and WLFW server counts remain zero.

This photo does not contain the queued-turn entry/end, per-call writer records
or eligibility gate arrays that the current code already retains. It cannot
identify the actual writer condition behind 1176883 µs. Expose those existing
records before changing priority or granting another retry opportunity.
