# IMG_9832: both post-admission groups stop at pending RX

Settled **RULESET QUEUED WRITER**, associated by the delivered command/title with source `5410bce2a7891daa26af1fc5c7114a7b08e002db` and image SHA256 `a0c53744c86d4d3d98c05517133b7090b05bcf1ab9a8e60629b723bdf07f02ec`. This is not an independently measured handset image hash. The original HEIC, readable copies, all summary words, ten selection records and executable arithmetic are retained separately under `native-ruleset-queued-writer-v1/device-result/`. All229 delivery artifacts were reverified unchanged. No device command was executed for this analysis.

Both group footers are `0000001F / 00000000 / 02000100`: enabled, exact request captured, opportunity spent, helper entered and matching close eventually observed; **zero Session writes, one RX veto, zero blocked results, stop2=pending RX**. The close flag describes settled state, not group-entry chronology. Both ordinary replies later publish before their processed closes. Neither group obtained the intended consecutive control/reply writes, so improvements in individual timings cannot be credited to that mechanism.

The guard can return at Adapter level before a Core selection observation. The separate group veto therefore does not contradict the inherited selection history's zero idle/yield counts. No packet type or exact header at the veto is printed by this image. It cannot identify whether the pending RX was a grant, return, request or close; adjacent later selections are insufficient to infer that identity.

| Interval | Ruleset2 | Ruleset3 |
| --- | ---: | ---: |
| Accepted → dispatched | 54.996ms | 54.943ms |
| Dispatched → queued | 532.123ms | 18.301ms |
| Admission attempts / FlowBusy / NoCapacity | 3 / 2 / 0 | 1 / 0 / 0 |
| Queued → published | 321.375ms | 317.094ms |
| Accepted → published | 908.494ms | 390.338ms |
| Published → observed read | 6.110ms | 6.118ms |
| Publication before processed close | 550.046ms | 5,167.375ms |
| Read → receipt first visible | 6,897.917ms | 5,868.839ms |
| Receipt visible → matching completion | 353.733ms | 612.759ms |
| Matching completion after processed close | 6,707.714ms | 1,320.341ms |

Compared with IMG_9827, queue→publication changes310.473→321.375ms for R2 and389.127→317.094ms for R3. This is a separate boot with different pending work; it does not isolate a causal speedup. R2 retains two normal FlowBusy failures. R1 is peer21/reservation12 this time, and its real completion precedes R2 queueing by73.368ms. R2 remains peer21/reservation15; R3 is peer23/reservation16. Do not import the prior boot's reservation identities.

R2's seven complete successful selection records are ACK→RX_DONE→advertisement→ACK before admission, then other TFTP DATA (kind6, peer22/reservation14), advertisement and exact target DATA. All three sampled queued selections are fitting/ready. The kind6 DATA is not a QRTR credit despite a credit-ready mask bit; the credit-selection count is zero. R3 has three complete fitting/ready successful selections: advertisement→ACK→exact target DATA. Neither history has blocked/uncertain/idle/yield/intent-request outcomes or omitted/incomplete entries. These are selection-point clocks, not exclusive CPU measurements. The printed fields do not bind grant IDs or ACK parameters to one incoming request.

EFS1 completes696.020ms before close, but **EFS2 completes6,624.151ms after close** in this boot. The prior boot's both-before-close success does not carry over. The original write still sends DATA and completes its final ACK88.525ms before close. ELF queue→publication129.486ms, read6.097ms later, matching completion980.005ms after read; body match1 and eventual credit mask7. IPA complete1, registration1/driver1/publications4/response1/no pending ID. MCFG write1/file1. **PD7FFFFFFF, WLAN RRQ0, WLFW0**, no unparsed control or ruleset omission.

The next offline target is the RX present at actual post-admission group entry and its ordinary receive processing, rather than another attempt to force an otherwise ready transmit. Keep the validated RX guard, normal queue admission, advertisement-before-ACK and QRTR credit handling. A diagnostic should reuse already-copied normal receive headers, retain exact window/cursor/early-queue information and bounded omission accounting, and distinguish visibility from ingestion/completion. This panel supplies no reason to remove a FIFO check or retry the same unchanged image.
