# Startup storage work under the current reader profile

IMG_0114 / STARTUP BEFORE ELF completes the original transfer, IPA and ELF, with 37 services, source-derived body match and exact host-credit flags 7. WLAN requests and WLFW servers remain zero. The valid auth join again shows roughly a second before the runtime origin. Command/title association identifies the candidate; no image hash was measured on the handset.

ELF receive/queue/publication/completion are E2E590/E3DBD7/E9B265/F5B675 on the runtime microsecond clock. Differences are 63,047 us admission, 382,606 us queue-to-publication and 787,472 us publication-to-completion. Only one retained admission attempt ran (reason 0, gates 1, checked counts 9/9/1/17). Transaction 4 had already published before ELF receipt. This boot's missing WLAN request therefore does not demonstrate an unpublished-transaction-4 admission blocker. Earlier slow boots had different conditions.

All nine retained storage requests have flags 7F, result/error 0, with no request/vector omissions. The records are four opens (partition 0/1/2/3), the 2 MiB allocation returning FDE01000, and four reads with four retained vectors. The large read reports 16 successful chunks; the other three reads report one each. Actual vector sector/count/address contents are retained but not displayed by this view, so do not infer every requested range from request count alone. Existing private-input replay reconstructs Linux's nine-request sequence and 19 chunks; it does not measure these physical requests' content.

The first native storage acceptance is 282AF7 (2,632,439 us); the ninth reply's matching GLINK completion is 677808 (6,780,936 us), a 4,148,497 us span. The original WRQ acceptance at 76E87F is another 1,011,831 us later. These spans include dispatch, storage steps, transport, protocol waits and intervening services. They are not storage copy time or modem application execution time. Small photo glyphs are transcribed host observations; separate tick conversion may round by a microsecond.

The saved Linux journal cold-wifi-20261025T200752Z records its first open at 176.792222, allocation at 176.802770, last initial read at 176.957187 and WRQ at 177.023110. The first WLAN request follows at 178.730030, before later MCFG/digest traffic. Its journal clocks and modem-up anchor differ from native's auth/runtime samples. The existing Linux data/locator comparisons found no input mismatch that licenses changing protocol behavior. Faster ELF admission alone has now repeatedly failed to start WLAN.

## Next discriminator

Reuse the existing per-request StepCosts and native observation/read/write counters under the current optimized metadata/reader profile. This is the older STORAGE COSTS AND ELF projection, explicitly selected through the current feature closure and labeled STARTUP STORAGE COSTS. It is not a new collector or evidence that the older handset's timing still applies. This boot joins request identity, measured time inside bounded steps, time between steps, native I/O durations/bytes and exact ELF prerequisites.

Rows 2–6 show storage totals/omissions, live IPA, ELF timestamps/body/credit and the original write. Rows 7–18 show twelve retained storage slots, four compact lines each:

1. Ordinal, node, port, QMI transaction/message, partition, input handle, phase flags, measured step count, successful chunks low/high.
2. First step start, last step end, enclosing window, summed step durations, and intervening gap (host microseconds).
3. Native observe/read/write calls, their failure counts and unknown-duration mask.
4. Native observe/read/write durations, completed read bytes low/high, completed write bytes low/high. Native writes copy storage content into modem shared memory for a modem storage READ; these are not filesystem writes.

The sum of native I/O is nested inside step time. Do not add it to the enclosing step window. Gap is unassigned intervening work, not idle time. Costs may be unavailable despite successful phase flags. Missing/reset/saturated/clockless measurements keep existing unknown semantics; zero remains zero. This view cannot identify the earlier work before the first retained storage acceptance or packet contents not displayed here.

Rows 19–24 retain ELF wait reasons, receive-end/registry-entry/selection times, eight exact admission snapshots with both older reply owners and guarded raw transaction 4 publication. Rows 25–28 show the latest RMTFS report, first post-ELF request, WLAN/PD/WLFW/IPA and the field legend. The auth raw join and detailed receipt pairs remain retained but are displaced by this projection.

Production changes are only the default-off feature sunfish-startup-storage-work, inheriting sunfish-startup-prequeue, and its read-only display selection. The existing renderer is unchanged. No new hardware/timer/FIFO read, capture, service/writer turn, queue allowance, grant/credit order, ownership rule, SMMU check, permission or capability is added. Painting has CPU cost; no speedup or WiFi connectivity is claimed.

The selected-route regression first fails when the earlier startup view hides costs. It then compiles the actual selector prefix and unchanged production renderer with the real StepCosts model, all twelve slots/eight attempts, full-width/64-bit values, missing/reset/clockless/unknown cases and both physical framebuffers. Exact tagged inverses bind all Rust inputs to the sealed parent. Full inherited protocol/source suites, original Linux C comparisons, clean native byte identity, generated code, selected stack budget, 304 capability fault cases, exact eight NC table mappings, independent SDK/image reproduction and separate cache-denied seal/verify remain required. No Pixel command runs in preparation.
