# IMG_9834: returned EFS buffers and ordinary startup RX at the vetoes

Settled **RULESET QUEUED RX**, associated by the delivered command/title with source `39e1e69adba9b04f9119ef4f4ebdb37b993cf4ec` and temporary image SHA256 `5c0eeb85149a8890517c4ae19b10869c960a65ec9cead2f5b3d8fc48e65454a6`. This is not an independently measured handset image hash. Original HEIC, readable crops, all summary words and retained two-line RX records, executable arithmetic and result hashes are stored separately in `native-ruleset-queued-rx-v1/device-result/`. All237 delivery artifacts were reverified unchanged. No device command or new build was performed for this analysis.

Both original groups again show flags1F, commands0, result02000100: helper entered, opportunity spent, zero Session writes, one pending-RX veto. Both veto tags are1, the initial sampled-RX gate. Both observation windows end at a normal receive idle (stop1, active0), rather than a fault or the64-observation limit. The settled close flag does not establish a close at group entry.

## Ruleset2: EFS returns first, with other channel OPENs already behind them

Peer21/reservation15 queues at `00F6452E`. Veto `00F65D23` is6.133ms later, with120 unread bytes, no staged early records, tail11D0/head1248. The first four normal receive observations are:

| Clock | Tail | Copied GLINK record |
| --- | --- | --- |
| `00F7985A` | 11D0 | RX_DONE_W_REUSE14, channel2, intent1,8bytes |
| `00F8EBC8` | 11D8 | RX_DONE_W_REUSE14, channel2, intent2,8bytes |
| `00FA3F39` | 11E0 | OPEN2, channel7, parameter3,16bytes |
| `00FB9273` | 11F0 | OPEN2, channel8, parameter6,16bytes |

The first return is80.695ms after the veto. The two return observations line up with EFS1/EFS2's normal matched completions7/6microseconds later (`00F79861 / 00F8EBCE`). The source's completion observer requires the original handle/transmit identity and remote intent; these are returned transmit buffers, not grant acknowledgements or QRTR credits. No channel names were captured for the OPEN records.

R2 has17 receive observations, five omitted by the opening4/tail8 retention rule. The first four records cover48 of the initial120bytes. The72bytes between1200 and1248 lie in the omitted portion; their exact record identities are unknown. Do not reconstruct them from an unrelated boot or assume the five omitted observations are necessarily five complete physical records.

The first retained later record is DEL_CLIENT node0/port22, tail1248, at `01038D71`: its start is exactly the initial head, outside the original unread span. It was not part of the initial veto window. Next comes exact DEL_CLIENT node0/port21 at `0104E826`, with R2's matched processed close7microseconds later. A later retained DATA request from peer23 to5000 precedes R3's admission. The source decodes QRTR type6 as DEL_CLIENT and type4 as NEW_SERVER.

The normal writer publishes R2 at `00F9DA88`, after the two EFS returns and before the first retained OPEN observation. Queue→publication234.842ms, observed read6.172ms later,724.389ms before processed close. Thus the strict group stops, but the normal writer continues while ordinary receive work remains. The first observed receive idle occurs1,533.550ms after the veto, well after this reply was already read. A blind extra retry after that idle would be too late to improve this reply and must not duplicate it.

## Ruleset3: the entire initial80-byte window is visible

Peer23/reservation16 queues at `01076122`; veto `01077916` follows6.132ms later. Its80 unread bytes span1360→13B0, with early0. All five later observations are retained:

| Clock | Tail | Record |
| --- | --- | --- |
| `01089C71` | 1360 | GLINK intent request7, channel2, requested size34hex=52bytes,8bytes |
| `0109F6FE` | 1368 | GLINK DATA9,72bytes, QRTR NEW_SERVER4 |
| `010B51A9` | 13B0 | Another72-byte NEW_SERVER, outside the original span |
| `010CA525` | 13F8 | Another8-byte request for52bytes, outside the original span |
| `010DC391` | 1400 | Normal receive idle, unread0/early0 |

The initial request and first announcement account for all80 initial bytes. These are **52-byte**, not108-byte, requests. The announcement bodies/service IDs and the outbound advertisement/ACK identities are not printed; do not call either announcement WLFW or bind it to a particular grant. There is no initial DEL_CLIENT in this complete window. The first receive observation follows the veto74.587ms later; idle follows412.283ms later.

The normal writer publishes R3 at `010C406F`:319.309ms after queueing, read6.179ms later,5,248.317ms before processed close. Again it is read before the later receive idle. The reported observation clocks precede normal ingestion; they are not exclusive callback CPU costs or proof of application acceptance.

## Outcome and next useful work

Both EFS replies complete before their client closes in this boot, by783.639/696.746ms. The late EFS2 result from IMG_9832 does not apply here. Original DATA is received; its final ACK completes88.743ms before close and8,579.403ms before ELF publication. ELF queues/publishes/completes, body match1 and credit mask7; queue→publication171.234ms, publication→completion1,780.707ms.

R2/R3 receipts first become visible together at `016A4FA4`,7,363.840/6,158.098ms after their observed reads. Matching completions occur120.607/392.055ms later,6,766.230/1,308.015ms after processed close. The delayed remote returns remain separate from prompt consumption of the replies.

IPA complete1, MCFG write1/file1, receipt mask3, unparsed0/ruleset omission0. **PD7FFFFFFF, WLAN RRQ0, WLFW0.** No WLAN milestone advanced. The pinned Linux `tqftpserv.c` also returns ERROR1 for missing read files; a client closing after a missing-file ERROR is not by itself evidence of a failed OACK/DATA transfer or the cause of absent WLAN startup.

This captures real work at both earlier vetoes and shows normal forward progress. It does not prove that either veto or the later RX_DONE delay prevents WLAN. Use the existing replays/source/notes to evaluate the observed return/grant/announcement ordering and compare the subsequent startup with Linux. Account for R2's missing72bytes explicitly; do not remove the RX guard, force a target around credits, or schedule an unconditional post-idle duplicate. No unchanged rerun or additional Pixel command is needed to analyze these results.
