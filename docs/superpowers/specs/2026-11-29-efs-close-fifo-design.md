# EFS close FIFO visibility

The user has repeatedly requested continuous offline implementation through a verified image, with no intermediate permission questions, and permanent main. Work proceeds inline on main under that standing instruction. This is an observation, not a scheduling or retirement fix.

IMG_9857 identifies the first released ordinary TX slot as exact EFS2 reservation14/read index3. Its error was consumed in6.165ms, its RX_DONE first became visible7021.567ms later and was processed201.019ms afterward. Both EFS replies completing before close and a completed original IPA handshake have already been demonstrated in other saved boots without WLAN. A frozen unsent IPA response does not prove a permanent IPA failure.

## Approaches

1. Another IPA/EFS completion inventory repeats existing evidence and cannot identify when the client close reached the FIFO.
2. Changing priority or retiring at close is unsupported by the current evidence and would change protocol ownership.
3. **Selected engineering choice:** retain the exact EFS DEL_CLIENT record's existing cursor-history bounds at the validated close transition. Combine those bounds with EFS request/publication/receipt clocks and live IPA state. This supplies a missing discriminator without another hardware observation.

## Contract

- Feature `sunfish-efs-close-fifo` inherits `sunfish-elf-admission-receipts`.
- `RegistryReplyFifo::efs_close_visibility()` exposes an optional `ServerCheckRxDone` projection for the close record. Its `visible_at_close` member is not used to classify the close itself.
- `RegistryReplyWindow::record_efs_close(expected, actual, unread, size)` accepts only one present exact opaque reservation, an active unfinished window, no previous close observation and a complete nonempty record. It copies `rx.bounds(unread,size)` before the existing close-head assignment, without changing any cursor history, receipt trace, finish flag or clock.
- Invoke only at the existing validated flags128 close transition in each EFS observer. The second observer additionally requires full reservation equality; printed sequence or intent is insufficient.
- Missing clocks, evicted spans, close after watcher completion and absent windows remain unknown. Bounds at watch arm establish visibility by that observation, not an earlier modem generation time or application acceptance. Rendering may perturb timing.
- No new I/O, clock, barrier, IRQ, SMC, mapping, capability, packet storage, writer/service turn, queue exception, credit, grant order or retirement change.
- The direct EFS CLOSE FIFO view retains both EFS lifecycle/close/receipt fields, exact first-free identity and eight opening/latest pool owners, ELF outcome and live IPA pending/completion state.
- Fresh actual capture and display tests, full relevant host suites, negative capture/mapping controls, selected stack,304 capability mutations, real Normal-NC archive and SDK/loader reproduction, committed-source rebuild and independently rehashed manifest gate manual delivery. Preserve all prior images and manifests. No device command is run.
