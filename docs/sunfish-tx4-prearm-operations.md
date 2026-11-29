# Transaction 4 pre-arm operation attribution

IMG_9850 measures 1,309.909 ms in checked transport calls during the 1,326.180 ms queue-to-first-conversion interval: status 274.553 ms, cursor 274.739 ms, reads 109.435 ms and OTHER 651.181 ms. The 1 µs category/total difference is conversion rounding. This is measured I/O time, not evidence for a display scheduling gap. Both EFS replies completed before their client closed; WLAN requests and WLFW servers remain zero. See [the exact physical transcription](sunfish-tx4-publication-window-IMG_9850.md).

The next feature, `sunfish-tx4-prearm-ops`, partitions existing OTHER elapsed observations into RX length, TX bytes, TX head, RX tail, barriers, notifications and unclassified operations. It counts calls in the four existing outer categories and the seven OTHER subcategories. It uses the elapsed value already read around each native checked operation, without another clock read, device sample, callback, writer turn, capability, credit or ownership change. The retained first-arm boundary and existing pre/post full-domain checks remain intact. The source-boundary test restores every previous Rust file exactly after removing the marked optional profiling insertions.

`TX4 PREARM OPERATIONS` shows totals, call counts and average elapsed time per call. The categories partition OTHER: do not add their times to OTHER again. The SUM/MATCH row compares raw ticks before microsecond rounding. Counters freeze when the matching window finishes, and a new window resets them. Missing clock/window/arm, malformed category, saturated counts, saturated totals or regressed snapshots do not produce an apparently valid completed operation breakdown. The Adapter getter requires a retained matching arm, so native counters left after session reset cannot masquerade as a new capture. Unsupported backends return unknown counts; the renderer suppresses their operation breakdown. Zero calls has an unknown average, not zero measured cost.

The boundary is queue to the first converted-grant arm, not the whole transaction-4 publication lifetime. A no-conversion path leaves this completed breakdown unavailable. The first conversion and surrounding TX4/ELF/EFS observations remain visible; later conversion opportunities are not reconstructed. Average calculation divides raw ticks by count before converting to microseconds. Display and CPU-only counter bookkeeping can affect physical timing. This is a measurement change, not a performance fix or a claim that WLAN startup has advanced.

Linux and the saved native notes establish required ordering and the already implemented full-table comparison optimizations. They cannot tell us which checked calls consumed this physical boot's combined 651 ms. This image resolves that remaining attribution using the current capture window, before choosing an optimization that preserves validation boundaries.

Verification includes fresh current-feature Owner and IRQ suites, current Core tests, operation-window partition/freeze/reset/overflow tests, source restoration, real renderer attribution/absence/clock/width/double-buffer checks, functional mutation controls and complete wire/I/O comparison with the verified parent. Existing negative protocol binaries can be reused only after validating their exact source/cfg equivalence; such runs are labeled reused. The native image receives fresh target, selected handoff stack, capability, SDK/loader/CapDL/archive and committed-source reproducibility verification. The stack audit is bounded selected-path evidence, not whole-program worst-case stack.

After the delivery manifest reports complete, temporarily boot from cold fastboot:

```sh
"$HOME/Library/Android/sdk/platform-tools/fastboot" -s 02281FQC200058 boot \
 /Volumes/untitled/sel4-personal-os/.cache/sunfish-native-wifi/private/native-tx4-prearm-ops-v1/fastboot.img
```

Wait at least one minute and photograph the settled TX4 PREARM OPERATIONS panel. No device command is run by the agent.
