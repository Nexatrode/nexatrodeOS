# ELF full service costs

IMG9991 resolves the earlier receipt-ledger photo:525.572ms in outer router calls,985.878ms in service calls,42us outside those intervals. ELF published226.766ms after queueing and was read5.915ms later. Publication-to-Owner completion was1511.493ms. IPA/ELF completed, but WLAN/WLFW remained zero. This photograph is the same boot as the two December7 desktop photos, not another run.

The first eleven RX entries had unchanged counters. The old service wrapper checked for a matching, published, unfinished ELF at entry. Its actual handler can queue/publish ELF and run receive work before returning. An offline test using the real helper and native IoTiming reproduced zero recorded I/O when publication occurred inside an initially unpublished pass. Queued-only eligibility would also miss a pass that queues and publishes the reply.

The new optional `sunfish-elf-full-service-costs` feature enables the existing profiler around each Services-stage service call until the first Owner ELF trace is complete, including calls before the trace exists. It retains an already-enabled state and closes only a scope it opened. Error results, handler calls and operation order remain unchanged. No service, receive or writer turn is added. All FIFO validation, grant ordering, credits and ownership rules remain intact. Existing profiling clock reads now run in additional intervals, which can perturb timing; this is measurement coverage, not a claimed speedup.

The exact adapter receipt watch still starts at actual publication and freezes at its matching completion. Earlier counter accumulation cancels from those deltas. The wider service guard is diagnostic and never authorizes transport work. The parent bounded second-grant policy remains enabled.

The panel title is **ELF FULL SERVICE COSTS**. Its fields retain the receipt-cost-ledger layout. SVC4 now counts pre-completion service eligibility, scopes opened, prior-enabled scopes and errors, so these counts need not equal the number of calls wholly after publication. Full instructions for the field layout, nested timings, missing/omitted records and unknown values remain in [the receipt ledger guide](sunfish-elf-receipt-cost-ledger.md). A first-ever ELF arrival after entry is covered because missing traces remain eligible. Completed and absent-stage cases do not open a scope.

The next boot should show whether the previously untimed RX prefix now accumulates I/O costs. Compare measured status/cursor/read/control costs with the outer router/service intervals and receipt visibility. Do not add nested barrier-domain timings again, interpret a recorded zero as free validation, or treat earlier publication alone as working WiFi. No additional Pixel commands are used during preparation.

## Review and decisions

The fresh reviewer independently ran the selected scope/panel executables and both complete protocol comparisons. No critical driver issue was found. One important display-test gap was fixed in a single pass: the final physical title and unknown RX cost widths now have independent clean-background comparisons in both framebuffers. A late title overwrite and one-digit unknown costs passed before the fix and now reject as compiled controls.

Decisions made during preparation:

- Profile service calls through first ELF completion, including calls before a trace exists. Published-only and queued-only entry guards miss same-call work; the cost is extra existing clock reads and possible timing perturbation.
- Retain the parent ledger layout with a distinct title. This preserves dense text but avoids another collector and keeps existing full-width/unknown checks.
- Require the actual scope executable and current compiled dependencies, configuration and successful execution in both release gates. This adds five malformed-evidence cases per consumer.
- Leave handset timing and WLAN outcomes to the next manual boot. The offline work cannot establish those outcomes.
- Complete all package, committed-rebuild, push, seal and independent verification gates before readiness; the review does not replace them. This adds preparation time.

No new minor finding was deferred by this review. The parent's bounded display-loop rescan remains unchanged, as documented in its guide. All images, profiles and workspaces are preserved on the user's requested `main` branch.
