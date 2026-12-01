# Ordinary return work independent of profiling

IMG_9876 has266copies/98matched returns, valid timing for12copy/tail phases, and no valid return timing. Timing must remain unknown across unprofiled operations; the next measurement counts all four outer native I/O categories with independent CPU counters. No clocks, hardware observations, timing enables, writer decisions, grant/credit/budget changes or validation weakening.

`sunfish-ordinary-return-work` depends on `sunfish-ordinary-rx-return`. New image `native-ordinary-return-work-v1`, panel **ORDINARY RETURN WORK**. Native counts each `run_profiled(category)` attempt once whether owner timing/clock is on or off, including faults; a pure getter exposes cumulative saturating counts. Existing profiling and skipped-I/O epoch remain unchanged. Other backends default to unavailable.

The existing exact per-poll physical-copy journal retains first4/latest8. Each record adds four optional operation-count snapshots: poll entry, validated copy, successful physical tail, successful checked final-DATA return. Successful-tail/current-copy/final/channels/ID/reuse/overflow/reset/eviction rules remain unchanged. Counts validate monotonic, non-saturated endpoints independently of time coverage. Phase2 needs the existing successful matched final return, never a partial fragment, failed write or mismatched token. Per-phase intervals can overlap, so aggregate calls are not an exclusive boot budget.

The existing cost matrix remains unchanged. New panel renders covered times and all-call counts separately, with distinct valid-time and valid-call counts. Unknown counters/times remain unknown. Raw header identity/flags and TX4/ELF/IPA/WLAN/WLFW outcomes stay visible. No clock or causal inference is invented for omitted records.

Scope: metadata/native all-count model, actual FIFO normal/wrap/no-overlap/fault/unprofiled replays, full shared on/off transcripts, both sparse framebuffer redraws, exact parent-source reversal, native/payload/SDK/capability/actual archive/stack checks and final revision proof. Existing parent proofs may be inherited only with byte-identical source or exact new-marker reversal plus current positive boundary replay, explicitly identified as inherited rather than fresh. One final fresh reviewer and one Important fix pass.

User standing instructions authorize main, commits/push, autonomous offline preparation and manual-only Pixel boot. They opted out of design questions. Retain immutable parent202artifacts and its manifest; new evidence stays in `device-result/`. No handset access by the agent.
