# Storage gaps and transaction4

IMG_9937 measures3171.609ms from first through last large-read step:288.413ms inside steps and2883.195ms between them. Native writes into the modem buffer take166.656ms, with nineteen successful storage chunks across nine successful requests and no omissions. The difference does not establish idle time or identify every intervening service. The unchanged handler runs at most two bounded128KiB steps per burst, then the runtime can run receive/router, registry, IPA, TFTP and notification/display work.

ELF records five peer-reply admission failures. In those retained samples TX3 is fully published with QRTR credit satisfied and its GLINK return still pending; TX4 is queued, unsent and lacks a selected remote intent. TX4's queue-to-publication interval is2560.518ms. ELF admission follows35.354ms after that publication. The existing exact TX4 queue-to-full-publication transport history and prearm/writer-gate evidence already cover this alternate slow path; no new packet capture is needed.

`sunfish-storage-interburst-work` inherits `sunfish-startup-storage-costs`. It changes software measurement and presentation only: service and writer order, two-step burst,128KiB chunks, bytewise accesses, fences, lifecycle/FIFO checks, grants and credits are unchanged. It allocates no heap, changes no authority and adds no hardware-clock/status/FIFO/shared-memory read. Additional fixed metadata work can alter timing; no speedup or physical WiFi result follows from the offline tests.

## Scope of the five categories

The new cumulative software counters reuse existing timestamps:

- ROUTER: the normal outer router dispatch interval, including its existing readiness/report work. Nested router calls inside other timed services stay within their enclosing category.
- REG: the timed registry dispatch/handoff interval plus a second interval from its end to the already-existing next storage-burst start. The latter includes queued ELF/MCFG handoffs and their intervening bookkeeping. Thus REG can count two intervals per runtime pass; these are not QMI request counts.
- IPA: existing taken early/late IPA intervals and the first untaken early probe, using the existing schedule marker's clock. Other untimed false helpers stay in the residual.
- TFTP: the existing preparation-timing interval around the combined handler and bounded EFS/ruleset/writer handoffs, including its existing diagnostic work. The original end-clock call is reused.
- PAINT: completed progress/full-frame painting intervals. Early returns without an existing end timestamp are not completed timed paint intervals.

Runtime supplies a pure counter snapshot immediately before the ordinary storage burst. A supplied value is consumed by the next external burst or single-step call; a burst shares its local copy across both internal steps. A caller that omits the next setter supplies missing metadata, not a cached zero. Each authenticated live storage request accumulates adjacent-step snapshot differences. Work before the first step, after the last step and within a storage step is excluded from these phase deltas. Same-burst step pairs normally add zero phase work. Missing intermediate snapshots and counter resets cannot be bridged. Unsupported metadata stays absent. First response-ready freezes it; completion retires its opaque key and later reuse gets a new baseline. A failed validated begin retains its selected first step, while an unvalidated binding failure supplies no request identity. Terminal reentry cannot extend the capture.

Missing/MAX/regressed/overlapping phase timestamps produce unknown durations. Counts remain measured where valid. Checked unknown-event epochs allow later healthy intervals to remain usable, while accumulator overflow remains unknown. Saturated call/fault counters invalidate endpoints. SUM is the sum of known category durations. RESID is parent storage-gap duration minus SUM only when both are known and SUM<=gap; it is unattributed work, not idle time. Do not add category totals to the gap or add native copy time to the enclosing step total. CPU/metadata work outside the five completed intervals remains in RESID.

## STORAGE GAP AND TX4 panel

Values are hex; times are converted host microseconds. F digits mean unavailable. Rows are zero-based runtime display positions:

-2: error/detail and request/vector totals/omissions.
-3: match count and the selected request ordinal,node,port,QMI transaction,flags. Selection requires the retained one-vector storage READ for modem_fs1/handle0,sector2/count4094/PAfde01400. It does not use duration, success or transient port. Zero or multiple matches leave the selected fields unknown.
-4: parent first/last step stamps, window, summed steps and gap.
-5/6: ROUTER,REG,IPA,TFTP,PAINT durations and timed-interval counts.
-7: SUM,RESID,gap-step count,native unknown-duration mask,phase unknown-duration mask,and VALID. VALID means supported adjacent deltas with matching parent step count; it does not mean all durations or their sum are known. A missing frequency makes displayed durations unknown without changing measured counts.
-8: native observe/copy duration, successful native write bytes low/high32 and successful server chunks low/high32. Native write is host-private data copied into the shared modem buffer for a modem storage READ. Successful native bytes are not modem application acceptance.
-9/10: independent raw ELF and first transaction4 receive/queue/publication/completion clocks.
-11: exact retained transport-work peer,start/end,finish flag and retained-header count.
-12: guarded prearm queue/firstAdapter/firstCore/firstEnd/arm clocks and pass count. Prearm ends at first conversion arm, while transport history can continue until full publication.
-13: work omissions,unparsed/clockless records,total accepted RX/committed TX and guarded pair match.
-14 labels the four miniature lines in15: eight priority counters; six grant counters0–5; six grant counters6–B; then publication calls,mask,queuedFlags,firstFlags,firstGate,packed first transaction/command,parameter,result,and ACK-blocked count. All counters retain32bits. Gates count first failed predicates per eligible call, not elapsed time. Missing transaction within a present choice is the original16bitFFFF sentinel. Callback result0unrecorded/1committed/2WouldBlock/3uncertain/4entered-without-return.
-16 labels all40 retained headers in17–26. Each line is time,direction(TX1/RX0),GLINK command/channel/parameter/length,full32bit QRTR type/envelope source/destination,tag and two decoded values. Tags A=TFTP opcode/category, D=DEL_CLIENT payload node/port, QMI flags0/2/4=transaction/message, F=unavailable. QRTR type6 with no decoded payload shows two unknown payload values, never envelope ports in their place. Unknown/fragment metadata stays unknown. The unchanged producer preserves opening16/latest24 on overflow; its omitted middle is not reconstructed. RX is accepted decoding, TX follows the existing checked commit path; neither is remote application acceptance or exact FIFO arrival.
-27: live IPA flags/pending/failure,WLAN requests,WLFW servers and exact ELF credit completion. Historical IPA completion does not replace a missing/live state.
-28: original final ACK completion, actual first-post-ELF path/opcode/peer/bytes and PD state.

The prearm/publication/gate join requires3→4,node0,port9 and any publication transaction4. Wrong or missing context stays unknown. Raw work scope and raw TX4 clocks remain independently labeled, not silently joined. The prior per-request/vector/ELF admission detail remains retained but is displaced from this view; IMG_9937 supplies that boot's full storage-cost and admission comparison.

## Verification and use

Pure model and actual Owner fixtures exercise phase deltas, missing intermediates, zero/unknown distinctions, saturation/reset, selected/active handle failures, cached backpressure, freeze/reuse and stopped reentry. Actual service bodies compare operation and clock traces across early-taken/untaken/late IPA and faults, plus painting and router intervals. The real physical renderer covers forty headers, all gates, ambiguity, wrong joins, full widths, missing type6 payloads and both framebuffers. Source inverses recover3849d3f8 and compose older checks. Full parent/on/off normal and actual-storage streams, private input replay, fresh functional mutants, selected native stack and final packed identity gates remain required.

The selected stack proof retains the262144byte floor and expands direct paths to new measurement functions. It excludes TLS, indirect calls and unrelated descendants and is not whole-program WCS. Native SDK/loader/actual8NC archive,304capability mutations, boot envelope, clean committed ELF byte identity, parent/nested evidence and independent seal must pass before delivery. All device actions remain manual.
