# IMG_9873: all twelve extra ACK opportunities found unread RX

Settled **REUSE ACK RX WINDOW**, associated by requested command/title with source76ee4c29 and imageSHA256ad254c0e798375e19d5d946b3f906b56a47a54b1081f0ba287de4e6ccf55112b; no measured handset hash. Original HEIC, inspection JPEG, literal header transcription and scalar opportunity transcription are private under `native-reuse-ack-rx-window-v1/device-result`. The141 delivered top-level artifacts remain immutable.

## Direct result

Error0; opportunities12 (`C`), omitted0, cached RX veto12, fresh checked RX veto0, TX-space WouldBlock0. All twelve actual selections were positive intent ACKs (channel1/command8/parameter1/length8), callback2, cached flag1, outer result2 (Idle), extra commits0. Every match state is1: the next normally accepted physical header matched its recorded RX-tail position. There are no unidentified pending headers in these twelve snapshots.

Every pre snapshot was empty (tail=head, unread0, early0). This is the validated state retained after the original reusable return. The mandatory entry sample then found a new packet before the selected ACK callback: post unread72bytes on ten opportunities,80 on the fourth,136 on the twelfth. Each backlog equals the one matched header's complete record length. Thus these are newly observed packets in the mandatory entry sample, not a claim that the return's old empty snapshot remained current. The optimization cancelled only the duplicate writer sample; it did not authorize a write or omit entry validation.

- Intent44 returned four times: three subsequent QRTR NEW_SERVER announcements (72bytes each), then an80-byte QRTR DATA from peer9 to4003, packed transaction5/message21 (`00050021`), consistent with the ELF request.
- Intent3F returned eight times: seven NEW_SERVER announcements, then136-byte QRTR DATA from peer23 to5000. Its TFTP opcode/filename is not rendered; this is not evidence of a WLAN firmware request.

The existing committed-return timestamp→next accepted header spans33.727–33.906ms for eleven pairs and101.325ms for the first3F pair. These are timestamp bounds around normal parsing, not a measured modem reaction interval or the precise arrival time. Ordinary NEW_SERVER acceptance→next same-intent reusable return is about61.3ms. This repeated return/receive cycle is now a concrete offline replay target; another aggregate grant-fit probe would not add identity information.

## Complete work sequence

Work0143DA82..0160A9AE, RX15/TX19, all34headers retained/displayed, omitted0. Target transaction4 frozen1, calls31 (`1F`), mask63FAC, ACK commits1/blocked12. The19 committed TX headers plus12 cancelled ACK callbacks reconcile all31 writer calls.

RX0144BE7B requests60bytes. Twelve reusable returns and their twelve matched consuming packets follow, as above. The packet preceding the first returned44 lies outside this work window; do not infer its identity from the return opcode. There is no ACK committed between any of the twelve returns and the corresponding consuming packet.

After the136-byte DATA on3F at01574D44: non-reusable return3F015A9962; QRTR credit015B717A (local4003→peer9, remote4); fresh advertisement015C494F; decoded DEL_CLIENT node0/port23 at015CB5AB (local50); positive ACK015DA536. The60-byte request→ACK span is1631.931ms,231.667ms longer than9872's corresponding1400.264ms. A subsequent independent108-byte request arrives015E0A40; non-reusable returns44 and50 follow at015EE99A/015F017B. TX4's DATA header is0160A99F (remote10, transaction4/message21), followed by Owner publication0160A9BB.

## Timings and outcome

All values are runtime microseconds displayed in hexadecimal; phase differences can differ by1us from separately converted delta fields.

| Phase | IMG_9873 | IMG_9872 | Difference |
| --- | ---: | ---: | ---: |
| TX4 queue→publication | 1888.050ms | 1798.301ms | +89.749ms |
| ELF receive→queue | 1672.963ms | 1720.381ms | −47.418ms |
| ELF queue→publication | 203.804ms | 203.599ms | +0.205ms |
| ELF receive→Owner completion | 3128.004ms | 3309.862ms | −181.858ms |

TX4 receive0138F2B1/queue0143DA89/publication0160A9BB/completion0177FFC0. ELF receive014AEE37/queue0164753A/publication01679156/completion017AA8FB. ELF is completed, but the shorter total does not establish a causal or consistent speed improvement: this boot also has more announcement/reuse cycles and a longer TX4 queue wait.

IPA complete1, protocolflags1F, registration1/driver1/commits4/responses1/no pending message. Live services37, PD7FFFFFFF, ELF complete1. **WLAN firmware requests0 and WLFW servers0.** No new WLAN milestone was reached.

## Next offline question

The extra writer turn ran and hit the exact safety gate; transmit FIFO capacity was not its blocker. Repeating more optional ACK attempts against the same nonempty FIFO is not supported by this result. Replay the now fully identified return→mandatory sample→normal receive cycles against existing receive/validation cost notes, including the101ms outlier, to determine what work can move earlier without weakening FIFO validation, grant advertisement/ACK ordering or QRTR credit priority. This is a scheduling/validation question with concrete packet identities, not a reason to bypass the gate. No additional Pixel command is needed to perform that analysis.
