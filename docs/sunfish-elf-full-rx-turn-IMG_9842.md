# IMG_9842: ELF FULL RX TURN

The settled panel identifies the expected full-RX profile. Private originals,
transcription, intervals and parent-artifact rehashes are retained under
`.cache/sunfish-native-wifi/private/native-elf-full-rx-turn-v1/device-result/`.
Association rests on the supplied command/title, not a handset image hash.

ELF admitted on its first attempt: the full-pool turn's five outcome words are
all zero because its live full-pool predicate was never satisfied. The third
reply overlap admitted normally before the earlier completions. Do not credit
the optional full-RX turn with this boot's improved timing.

| Milestone | Hex timestamp | Interval from ELF acceptance, µs |
| --- | --- | ---: |
| Accepted ELF | 014A8A7A | 0 |
| Receive pass returned | 0157CBBF | 868677 |
| Registry entered | 01585A8D | 905235 |
| ELF selected | 01588A2F | 917429 |
| Queued | 0158D1B3 | 935737 |
| Published | 015B6D04 | 1106570 |
| Modem FIFO consumption observed | 015B84C8 | 1112654 |
| Matching RX_DONE visible | 01649BE1 | 1708391 |
| Core completion | 0175028B | 2783249 |
| Owner completion | 01754A05 | 2801547 |

The displayed phase counter rounds the first interval to 868676 µs; separate
clock conversions can differ by one microsecond. The RX glyph is **014A8A7A**,
confirmed by the enlarged photograph and phase arithmetic.

The serialized 88-byte ELF response has the expected route, transaction 5,
offset zero, one domain, one returned row and body-match flag. Its host QRTR
credit reached the complete state 7. All five locator queries queued/completed
(mask 0x75), original final ACK completed before ELF, and IPA completed. WLAN
RRQ and WLFW remain zero, PD state 0x7fffffff. The live-service count is 37;
this panel is not a new membership-table capture.

The remaining 935.737 ms before queueing is predominantly inside the receive
pass, not repeated full-pool checks. A bounded first-ELF receive handoff is a
separate hypothesis from retrying a full transmit pool. No proprietary ELF
one-second timeout has been demonstrated; the original TFTP deadline cannot
be applied to this lookup without evidence.
