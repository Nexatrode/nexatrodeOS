# Ruleset reply admission and ordinary writer scheduling

IMG_9824 establishes fresh pre-acceptance waits of21.540/199.483ms for the second/third original ruleset requests, followed by967.172/428.681ms acceptance-to-publication waits. It does not display their dispatch, queue or admission-attempt clocks. The first ruleset completes at `00F846CC`,670.288ms after ruleset2 acceptance; ruleset2 publishes296.884ms after that completion. This is consistent with a retained same-peer predecessor followed by a writer wait, but the missing current queue boundary and first reply identity prevent assigning those phases solely from that panel. The new footer prints the first reply's peer, local port and original reservation for the same-boot comparison.

The earlier IMG_9821 does show a173.130ms dispatch-to-queue wait with one FlowBusy, followed by normal admission after the first reply's real return. That result establishes an existing mechanism, not the duration or cause of IMG_9824's larger wait. The existing reverse-arrival ruleset service/writer handoff is restricted to the first exact ruleset and the first admitted EFS error. It cannot give these later ruleset requests the same extra turn. No safe broader policy change follows from the missing phase information.

## Offline source and replay findings

`flush_peer_tftp_reply` retains each immutable response, performs normal adapter revalidation and calls `queue_traced_tftp_response`. Core validates route, address conflicts and packet length, then refuses another live transmit to the same destination unless the existing narrow overlap proof applies. FlowBusy and NoCapacity retain the response for a later ordinary attempt. Published buffers remain live until the actual matching transport/QRTR conditions permit retirement. The new actual Owner replay demonstrates that a second same-peer ruleset remains unqueued while its predecessor is live, then queues and publishes after a real predecessor return. It does not fabricate a completion or broaden the EFS-only overlap rule.

The ordinary writer maintains its established grant, receive-return, credit, priority and fitting-remote-buffer selectors. A queued reply is not necessarily selected on the next call, and a selected record can still block or yield at the real checked Adapter callback. New instrumentation must distinguish those states instead of treating every GLINK DATA as the target or every writer call as a successful publication.

The pinned Linux `tqftpserv.c` sends ERROR1 and returns when the requested read-only file cannot be opened. There is no OACK/DATA exchange to finish for these missing-file replies. Mainline/Android GLINK retains the advertisement-before-positive-ACK and actual RX_DONE ownership boundaries; QRTR RESUME_TX is a separate flow-credit mechanism. Existing source and notes do not justify releasing a native published predecessor on client close or bypassing those checks. This task stays offline; no new web or device action is needed for that source comparison.

## Observation boundary

Feature `sunfish-ruleset-reply-schedule` inherits the delivered ingress profile. It changes observation and display only. There is no new service call, queue admission, writer opportunity, shared FIFO read, native validation, mapping, capability, file content, buffer-retirement or protocol-policy change.

Two bounded records are indexed by the existing immutable ruleset slots1/6. The observer binds the original full opaque TFTP handle. When a reservation exists, target selection additionally requires the actual transmit slot, full reference-flow reservation, source/destination, QRTR type and reply length through the existing `matches_tx` predicate. Equal numeric peer, intent or reservation sequence alone cannot identify the target. The public rendering checks the full original handle and any captured reservation sequence; a pre-queue report can remain visible without inventing a reservation.

At the existing selection point in Core `publish_inner`, after the normal prelude and before selecting an outbound intent request or ordinary commit, one optional CPU-clock sample records active unpublished target states. This is **not Adapter callback entry**, and does not include an earlier fallible prelude that never reaches selection. State flags are observational only. No arbiter branch consumes diagnostic state, clocks or counters.

Each report keeps the first four and last four selection-point records, with explicit middle omission, totals and incomplete-result count. The result hook covers outbound intent requests, idle/no-ready-work, follow-up rejection and the real writer callback outcomes. A callback returning success increments the successful-command category; blocked or uncertain callbacks never count as successful target commits. This does not assert remote receipt, application acceptance or subsequent Core completion. An interrupted selection has result0 in its retained row; beginning another selection also increments incomplete. Saturating counters do not certify an exact count beyond their maximum. Fresh successful transport reset clears reports; failed/stale resets preserve ordinary containment.

Snapshots inspect existing in-memory transmit/remote/control state and pure selectors. There are no new FIFO or native-domain operations. One optional clock read per active selection, metadata writes and changed painting may perturb real elapsed time. Report state stays below768bytes per target. The selected stack and full native package/capability checks gate readiness.

## RULESET REPLY SCHEDULING

All values are hexadecimal. All-ones means unknown/unavailable; zero can be a known count or absent flag. Rows3–11 and12–20 show ruleset2/3 respectively:

1. Peer, original sequence low/high, actual published remote intent, StartupRead flags and actual timeout option.
2. Accepted, dispatched, normally queued, published, observed modem read and processed close clocks.
3. Admission attempts, FlowBusy count, NoCapacity count, selection-point passes, fitting-buffer passes and ready passes.
4. First selection, first ready selection, last selection, first state mask, omitted middle selections and earlier incomplete results.
5. Successful callback counts for advertisement, grant ACK, RX_DONE, QRTR credit, other operation and exact target DATA.
6. Callback success, WouldBlock, uncertain, follow-up rejection, idle/no-ready-work and outbound intent-request counts. The last is an overlapping command count, not another mutually exclusive outcome.
7. Caption followed by eight bounded turn rows: selection clock, state mask, selected GLINK command, result, selected transmit kind, destination port and selected reservation low/high. The displayed selected record may belong to another transaction.

State bits0–11: exact bound transmit exists; queued; unsent bytes remain; fitting remote buffer exists; existing readiness selector accepts it; pending grant ACK; ready QRTR credit; outbound-intent wait; unsent same-flow predecessor; restricted follow-up call; matching close known; selected DATA is the exact original target. Fit/ready use the existing selectors and are sampled before the choice. They do not include later RX arrival, capacity or validation outcomes at the Adapter callback. First-ready may occur after first selection and is not a request arrival clock.

Result0 is unfinished;1 successful callback;2 WouldBlock;3 uncertain;4 follow-up choice rejected before callback;5 idle/no-ready-work without callback. WouldBlock does not itself distinguish FIFO capacity from a fresh-RX yield at the Adapter. No new speculative writer call is made to learn that distinction. A selected outbound intent request has command7 and no selected transmit identity.

Selected kinds follow `TxKind::diagnostic_kind`:1 credit,2 control,3 RMTFS reply,4 registry reply,5 other QMI reply,6 TFTP reply,7 IPA,8 other. Unknown selection fields are all-ones. Turns omitted from the middle cannot be reconstructed from equal commands or peer IDs.

Rows21–28 retain fresh request-visible-to-acceptance elapsed, later ruleset completions, first ruleset and both EFS completion/close clocks, ELF queue/publication/read/completion/body/credit, live IPA, original DATA/final ACK, RAM MCFG, PD/WLAN/WLFW, receipt visibility and first ruleset identity. The original final ACK and EFS outcomes remain visible so a regression is not mistaken for an untested earlier step.

## Verification and use

Tests exercise actual Owner dispatch, same-peer FlowBusy until a real predecessor return, exact target selection, late-report freeze, clockless and uncertain callbacks. Actual Core tests exercise reused slots with a distinct full reservation, wrong handle generation, busy/fitting remote buffers, WouldBlock, fresh reset, first-four/last-four retention and incomplete results. Parent/child committed bytes and complete ordered Fake I/O must match for the saved ruleset/grant/credit/close replay. This replay proves protocol/I/O equivalence, not physical latency or a modem timeout.

The actual physical renderer is tested on both framebuffers, every phase/count/turn field, reservation mismatch suppression, absent state and clockless state, then visually checked. Parent/source boundary guards, inherited ownership/backpressure/fault tests and functional removal controls remain required. The native image uses the pinned SDK and memory policy, with a fresh stack audit,304 capability-mutation rejections, actual packed NC archive inspection, complete loader/report/CapDL reproduction and committed-source byte-identical rebuild.

Private profile: `.cache/sunfish-native-wifi/private/native-ruleset-reply-schedule-v1`. The parent image/manifest remain immutable. After readiness, manually cold temporary boot its `fastboot.img`, wait at least one minute and photograph the complete **RULESET REPLY SCHEDULING** panel. This measures the missing admission and writer phases; it is not a claimed WLAN fix or a promise that firmware startup will advance.

Candidate temporary image: **69,021,696 bytes**, SHA256 `0b94753fbaf3dd08f41fdf8182e7e95e4bcf49caa281ba3b00197342e057bda0`. The private final manifest is the readiness authority; the candidate is not ready merely because a packed file exists. The native selected-stack audit leaves576,704bytes above the262,144byte required headroom, within a five-MiB mapping. This selected audit excludes TLS, indirect calls and other descendants and is not whole-program worst-case certification.

After the final verification manifest is complete, fully power off and enter bootloader fastboot, then run:

```sh
cd /Volumes/untitled/sel4-personal-os &&
"$HOME/Library/Android/sdk/platform-tools/fastboot" -s 02281FQC200058 boot \
  .cache/sunfish-native-wifi/private/native-ruleset-reply-schedule-v1/fastboot.img
```

Wait at least one minute for **RULESET REPLY SCHEDULING** to settle, then photograph the entire panel, including both small turn blocks and the bottom first-ruleset identity/WLAN/WLFW rows. No device command is run automatically.

## Settled device result

[IMG_9827](sunfish-ruleset-reply-scheduling-IMG_9827.md) separates admission and publication: ruleset2 has two FlowBusy failures and328.317ms dispatch→queue, then310.473ms queue→publication; ruleset3 queues first try and waits389.127ms after queueing. Every sampled queued target is fitting/ready. Credit/receive-return/control publications take the earlier turns; no blocked or uncertain callbacks, no omitted or incomplete turns. Both later receipts remain late, both EFS completions precede close in this boot, and WLAN/WLFW remain0. Original delivery artifacts remain immutable.
