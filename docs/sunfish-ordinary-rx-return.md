# Ordinary receive/return observation

`native-ordinary-rx-return-v1` displays **ORDINARY RX RETURN**. This passive leaf addresses IMG_9874's missed transaction-overlap trigger. It starts at every ordinary physical receive poll, including startup orders in which transaction 3 has completed before transaction 4. It adds no writer eligibility, checked writer calls, FIFO operations or clocks. The parent empty-FIFO veto, grant ordering, QRTR credits and publication accounting remain unchanged.

The existing cost matrix is reused to preserve stack headroom. Under this leaf only, its old overlap-specific hooks are disabled. The parent ACK selection and observation remain enabled. Removing the new marked additions restores the preceding production sources exactly.

The three phases are:

- 0: after the poll entry's lifecycle check through the existing validated private FIFO copy. This includes intervening ordinary work and validation; it is not a pure memory-copy benchmark.
- 1: that validated copy through successful consumption of its exact FIFO position and byte count, including Core ingestion and the existing tail checks.
- 2: successful consumption through the fully checked Session writer callback committing that final DATA buffer's RX_DONE or RX_DONE_W_REUSE. It includes intervening receive/writer work and may overlap other records' phase 2. Sums are not an exclusive boot-time budget.

A passive CPU epoch advances whenever a transport operation runs without the existing owner profiling scope or clock. A phase needs covered endpoints and an unchanged, non-saturated epoch; otherwise it remains unknown. This detects unprofiled work between two profiled endpoints without enabling timing or reading a clock.

Counters copy the native implementation's existing outer status, combined cursor, read/readback and control totals/counts. No new timing enable or observation occurs. Missing, regressed, saturated or overflowed evidence remains `FFFFFFFF`. The CPU metadata/parser overhead has no new direct timer and is not independently measured.

Only the normal physical path produces records. Early boot queue and deferred dispatch are counted separately, as are idle and partial-record polls. A per-poll copy token prevents those paths from binding a stale physical tail. Raw copied headers can be present even if Core later rejects the record; a successful-tail flag is separate. Only a final DATA fragment on the configured remote channel expects one return. Non-DATA and non-final fragments have no individual phase 2. Returns require the configured local channel, exact ID and a successful checked callback. A new use of an unreturned ID invalidates the old correlation conservatively. Unknown/failed tails, uncertain writes and saturated ordinals cannot create completion evidence.

The bounded journal retains first 4/latest 8 records. COPY_N, OMIT, TAILS, RETURNS, polls and invalidations are lifetime counters; retained FINAL, WAIT, NO_HDR and valid phase counts describe retained records. An evicted final record may return later and be counted as an unmatched return; the panel cannot recover omitted history. All displayed numbers are hexadecimal.

Rows 3–4 retain transaction 4 and ELF timings. Row 6 gives category totals/counts for phases 0–2 plus valid counts. Rows 9–14 show all 12 raw records as paired lines. Raw fields are full ordinal, FIFO position, packed 16-bit channel/command, parameter/intent, physical byte count, QRTR type, metadata pair and packed QMI transaction/message. DEL_CLIENT metadata uses its decoded payload; absent payload remains unknown. The paired line gives ordinal, flags, return command and each phase's total microseconds/calls. Flags: 1 copied, 2 final DATA, 4 successful tail, 8 matching return, 16 invalidated reuse, 32 unavailable parsed header, 64 saturated ordinal. Rows 17–25 give each record's three phases in order, with four category times and four counts. No event timestamp is inferred for raw records. The lower outcome rows retain IPA, WLAN and WLFW state.

Offline validation covers the no-overlap and completed-3-before-4 startup orders, wrapped records, fragments, partial/idle reads, faults, reset, unavailable counters, token/ID reuse, omission and saturation. Full leaf-on/off transcripts compare results, full wire bytes, ordered I/O, cursor state and quarantine. They cover 24 ordinary scenarios and the separate early queue; they do not include completed deferred retry or reset transcripts. Reset has a separate actual boundary test, and the deferred count lacks a dedicated assertion. Physical rendering checks all retained records, unknown fields and both sparse buffers. These are boundary replays, not a handset timing model or proof of working WLAN.

Build provenance and exact verification results are in the image profile's `manifest.json`. The selected stack audit excludes TLS, indirect calls and unenumerated descendants; its result is scoped rather than a whole-program stack guarantee. The prior delivered profile remains immutable.

When told the image is verified, power the Pixel fully off, enter bootloader with Power + Volume Down, and run:

```sh
"$HOME/Library/Android/sdk/platform-tools/fastboot" -s 02281FQC200058 boot \
  /Volumes/untitled/sel4-personal-os/.cache/sunfish-native-wifi/private/native-ordinary-rx-return-v1/fastboot.img
```

Wait for **ORDINARY RX RETURN** to settle and photograph the costs/raw records and lower outcome rows. This temporary boot does not install a partition image. No device action was performed by the offline build workflow.

The inherited row 15 label `EXTRA` counts observed follow-up attempts, including vetoed attempts; it does not count successful extra publications. This label is a deferred minor clarification.

The corrected native build passed the selected stack regression budget with 295,360 bytes remaining against a 262,144-byte requirement. The owner and IRQ suites passed 848 and 904 tests respectively (one existing private-input case ignored in each). These results describe offline verification; the final sealed manifest additionally binds the core suite, negative controls, complete transcripts, 304 capability mutations, packed SDK/NC archive audit and a forced clean root rebuild at the committed revision.
