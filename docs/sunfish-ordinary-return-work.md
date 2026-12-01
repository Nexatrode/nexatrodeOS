# Ordinary return work

`native-ordinary-return-work-v1` displays **ORDINARY RETURN WORK**. IMG_9876 measured ordinary copy/consumption but every final-return cost was unknown across unprofiled work. This image adds independent CPU counts for every ordinary native I/O attempt. It keeps the existing timing coverage guard, FIFO checks, generation/fault handling, grant advertisement/ACK order, credits, writer eligibility and publication budgets unchanged.

The native implementation counts each existing outer operation once, regardless of clock availability or owner/prearm profiling: status, combined cursor sample, FIFO read/readback, control/write/barrier/notification. Combined barrier/observation still counts as one existing outer control operation. Failed attempts count in the cumulative native counters; failed boundaries never gain successful-tail/return evidence. There are no added clock reads, timing enables or device operations.

The existing exact physical record stores independent optional count snapshots at poll entry, validated private copy, successful physical tail and successful checked final-DATA return. Endpoint regression, saturation, missing backend data and aggregate overflow stay unknown. The first4/latest8 retention, current-poll token, exact final ID/channel, reuse invalidation, fragment/failure/reset rules remain unchanged. Nonfinal fragments and non-DATA records do not expect individual returns. Stale/saturated ordinals cannot create return evidence.

Times still come from the covered profiling matrix. Counts now come from all-attempt snapshots. A phase can therefore have unknown time and known counts; no zero duration or estimated microseconds is substituted. Rows6/26 report separate valid-time and valid-call counts. The inherited TIME VALID wording counts valid covered counter deltas; if the clock frequency is unavailable, conversion to microseconds can still be unknown. That label clarification is a deferred minor. Raw paired rows retain flags/return opcode plus each phase's total time and independent call count; detailed rows show four category times followed by four independent category counts. Phase2 intervals may overlap across records; aggregates are not an exclusive boot budget. Lifetime and retained counters keep the meanings in the parent guide. The inherited `EXTRA` field counts attempted parent followups, including vetoes.

This is observation, not a latency fix or a new WLAN milestone. The previous result still had IPA/ELF complete but WLAN requests0 and WLFW0. Complete on/off replays compare bytes, ordered I/O, results, cursors and quarantine at the actual Session/Adapter boundary. Separate tests cover unprofiled work, known counts with unknown times, unavailable backends, faults, fragments, counter regression/saturation, retention and both sparse framebuffer buffers. Full transcript coverage does not include completed deferred retry/reset; reset has a separate actual boundary test.

Inherited parent counterexamples remain identified as inherited. Byte-identical files bind directly; newly marked metadata/native hooks additionally require exact parent-source reversal and current positive protocol/on-off replays. New all-count math/native/capture/renderer controls are independently compiled and run. The image manifest records fresh versus inherited evidence. The scoped stack check excludes TLS, indirect calls and unenumerated descendants.

When told the image is verified, power off fully and enter the bootloader with Power + Volume Down, then run:

```sh
"$HOME/Library/Android/sdk/platform-tools/fastboot" -s 02281FQC200058 boot \
  /Volumes/untitled/sel4-personal-os/.cache/sunfish-native-wifi/private/native-ordinary-return-work-v1/fastboot.img
```

Photograph the settled **ORDINARY RETURN WORK** panel, especially phase2's four counts and the TX4/ELF/outcome rows. This is a temporary boot; no device action is performed by the offline workflow. Verification artifacts, exact hashes and revision are in the profile's immutable `manifest.json`.

Offline verification:851Owner/907IRQ/362Core tests pass (2120total; one existing private case ignored in Owner and IRQ). The selected stack regression audit leaves288320bytes against262144required. Native counter validation executes the actual source-extracted `run_profiled` wrapper with a stub gate/action, including faults and all profiling/clock scopes; it is not a hardware validation model. The disconnected actual hook is a fresh rejected counterexample. Final image hashes, capability/SDK/archive results, fresh versus inherited controls and exact-revision clean rebuild remain bound by the sealed manifest.
