# ELF receipt cost ledger

IMG_9989 confirms the bounded second return on the Pixel. Writer passes fell from 13 to 7, and ELF's queue-to-publication wait fell from 996.157 ms to 433.241 ms. The modem read ELF 5.763 ms after publication. Completion took longer this boot: it was last absent 453.613 ms after the read and first visible 525.147 ms after the read, followed by 717.131 ms to Core acceptance and 17.734 ms to Owner completion. Publication to Owner completion was 1,265.775 ms; request to Owner completion was 1,775.913 ms. Earlier publication did not improve overall completion this boot. WLAN and WLFW remained zero.

All 15 post-publication receive records were retained. The 128 bytes ahead of the matching completion were a 72-byte `DEL_CLIENT` (node 0, port 0x23), followed by seven 8-byte `RX_DONE_W_REUSE` records for intents 0, 1, 2, 3, 4, 0x10 and 5. The exact ELF completion used intent 6. The incoming DATA parameter 0x49 is a receive intent, distinct from the later MCFG request's source port 0x49. NEW_SERVER header prefixes do not identify the advertised services.

The new **ELF RECEIPT COST LEDGER** panel displays measurements already collected by the parent image. It adds no collector, clock reads, receive opportunities or writer turns. It retains the parent's bounded second-grant behavior and all FIFO, grant and credit checks. Direct rendering avoids drawing the entire parent panel underneath it, although layout and compiler changes can still perturb timing.

| Rows | Fields |
| --- | --- |
| 2–3 | Error/health and ELF receive, queue, publication and completion times |
| 4 | Earlier writer/receive counts; small final lane: router, service, gap, total, router calls, service calls, invalid |
| 5 | Small lane 2: post-TX count, omitted, unparsed, clockless, overflow, byte count low/high; lane 3: four coarse I/O call deltas, then service eligible/open/already/error counters |
| 6–11 | All 24 retained RX entries: ordinal, four cumulative I/O times, four adjacent-ordinal deltas |
| 12–15 | Eight retained TX entries, each header followed by four cumulative I/O times, four call deltas and operation kind |
| 16–17 | Exact modem-read/receipt bounds and post-RX completeness |
| 18–24 | RX header legend and all 24 retained raw headers, aligned by ordinal with the costs above |
| 25–26 | Existing grant/normal-return state and eight detailed I/O times/call counts |
| 27–28 | IPA, WLAN, WLFW, ELF, live protocol state, host credit and first post-ELF request |

The four coarse I/O bins are status, cursor, read and control, in the existing collector's order. READ includes both receive reads and transmit readback. CONTROL includes RX-length queries, TX payload writes, TX-head stores, RX-tail stores, barriers and peer notifications. Those are the first six detailed bins, in that order. Detailed bins six and seven are the nested barrier-domain timings before and after the operation. Nested durations must not be added twice. Cumulative and delta intervals may include intervening TX/service work and cover only enabled profiling intervals. They are not exclusive CPU time for one packet. The final accepted RX sample precedes its tail store and notification. The outer phase gap includes unmeasured work and scheduling; incomplete or invalid summaries remain unknown.

RX retention is first four plus latest twenty; TX retention is first two plus latest six. Omission counters remain explicit. A delta requires adjacent retained ordinals, with ordinal 1 compared against the arm sample. Missing, saturated or regressed counters, ordinal gaps and zero clock frequency render as `FFFFFFFF`. Known zero stays zero. Source-derived ELF body matching does not assert equality to a captured Linux payload.

Earlier completion-work, sample-callers, peer-snapshot, service-I/O and runtime-phase notes already cover this class of backlog. Unsafe validation merges have fault/order counterexamples, and unchanged peer bookkeeping is already skipped. This image exposes hidden cost measurements so the next boot can distinguish checked receive/control work from gaps between service passes. It does not establish working WiFi or an application deadline.

## Review and decisions

The fresh whole-change review found no critical transport defect. Its five important findings were addressed together: clean-background pixel comparisons (with a retained extra-glyph mutation), persistent compiled fixture dependencies, mandatory positive fixture execution in both release gates, exact sealed-parent comparison of all sixteen second-grant exchanges, and accurate CONTROL-bin terminology. Original review snapshots are preserved.

Decisions made during preparation:

- Display existing measurements directly, retaining the parent's transport policy. A different repaint/layout can still perturb wall time.
- Include final coarse call counts and align costs and headers through missing retained entries. This consumes eight small fields on row 5.
- Preserve all profiles and workspaces on the user's requested `main` branch. This uses additional disk space.
- Stage the added Rust source before running the ancestor scope test, which enumerates `git diff` and excludes untracked files. This changes no production behavior.
- Require a subsequent manual boot for timing, WLAN and WLFW outcomes. Those outcomes remain unproven for this image.
- Complete the remaining build, package, rebuild, push and independent verification gates before reporting readiness. This adds preparation time.

Deferred minor: the two RX display loops rescan at most 24 retained entries. A future single-pass iterator could reduce repaint work; no such optimization is included here.
