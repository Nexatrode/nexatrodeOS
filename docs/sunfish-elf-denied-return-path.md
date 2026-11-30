# ELF denied return path diagnostic

This default-off observer follows IMG_9867. That boot recorded ten successful receive returns while an intent ACK was pending, but did not retain the eligibility flags at each return. It therefore cannot establish why the denial survived. Repeating the aggregate count would not answer that question.

The existing code permits a pending full-pool denial to become a grant after either a committed announcement reuse or a retirement that frees a slot for a fresh advertisement. The special first-WRQ reuse is a different eligibility class: reusable alone does not mean announcement backing. A positive reused grant can also be withdrawn if new DATA consumes its backing before the ACK commits. The offline tests exercise these distinctions using the actual Session, including blocked/uncertain callbacks, fragmented consumption, invalid sizes, publication freeze and reset. These synthetic schedules identify predicates, not the Pixel's actual schedule or deadline.

The `sunfish-elf-denied-return-path` feature inherits `sunfish-elf-queue-io-costs` and adds no clock or device IO. It copies scalar state at successful receive-return transitions and at the existing backing-consumption branch. Grant eligibility, FIFO validation, advertisement-before-ACK ordering, credits, quarantine and retirement decisions remain unchanged. Removing marked additions recovers the previous production sources exactly.

## Reading the panel

All values are hexadecimal. `FFFFFFFF` is unavailable; it can also be an exhausted full-width counter/ID, so consult OVER and the surrounding state. No unobserved stage is rendered as successful. The title is **ELF DENIED RETURN PATH**.

Rows2–5 retain runtime/error, ELF phases, writer timing and key priority/grant counters. Row6 shows return count, omitted count, revocation count, overflow, maximum datagram size and publication freeze. A zero return count does not explain the denial by itself.

Rows7–12 contain twelve records in first4/latest8 order. Each record occupies two miniature lines:

| Line | Fields, left to right |
| --- | --- |
| A | writer pass, writer start in microseconds from runtime start, returned wire intent ID, pending requested size, before flags, returned flags, final flags, actual promotion branch, prior revocation count |
| B | free physical buffers before return, available announcement buffers before return, next internal ID, fresh backing before, fresh backing after, reused backing after, state before, state returned, state final |

The timestamp is the existing writer-pass start, not a new commit-time clock sample. The returned snapshot is after receive-state replacement and before promotion. If a return did not take that replacement branch, returned flags/state remain unavailable. The final snapshot records the actual Core result. Pending requested size is unavailable after a previously committed negative ACK ended that request.

Flags: bit0 retry-full-intent; bits1–2 ACK state (0absent,1negative,2positive); bit3 announcement-reuse eligibility; bit4 first-WRQ exception and bit5 wire reusable return (before flags only); bit6 done pending; bit7 service-registry context; bit8 any context; bit9 ticket. The ACK field is shifted by one: negative contributes2, positive4. States:0free,1advertising,2available,3assembling,4request,5reply queued,6control,7TFTP,8held,9IPA,10deferred. Promotion0means neither conversion branch ran,1committed announcement reuse,2fresh slot reservation. Row14 counts these actual branches across all returns, including omitted records.

Row13 shows the latest revoked backing ID, command, fragment bytes, remaining bytes and writer pass already entered when the consumption occurred. It is **a pass ordinal, not a timestamp**. Revocation happens at DATA-start backing consumption and does not certify acceptance of the complete QRTR body. The count can exceed the one retained event.

Rows15–26 retain the previous six checked-IO detail categories, sums, FIFO receipt bounds, first retained DEL_CLIENT identity and outer operation counts. Those IO costs cover publication through accepted Core completion, not the earlier queue wait. Barrier-domain subdivisions remain stored but are not rendered here. The first retained DEL_CLIENT is not necessarily the bytes ahead of the completion. Rows27–28 show IPA, WLAN, WLFW and live modem services.

The trace starts only for an exact admitted, unpublished ELF target. Successful returns are bound to its opaque request and writer pass; blocked and uncertain returns do not commit records. Publication freezes both return and revocation observations; transport reset discards them. Repeated wire IDs may represent distinct datagrams. The bounded history cannot recover omitted per-event details.

## Verification and next boot

The private profile is `.cache/sunfish-native-wifi/private/native-elf-denied-return-path-v1`. Its manifest binds the committed source, selected host suites, counterexamples, complete adapter wire/IO parity, framebuffer tests, selected stack budget, boot layout,304capability mutations and reproduced SDK/actual NC archive. The preserved parent profile is unchanged. Selected stack accounting is not whole-program worst-case certification.

This is a diagnostic, not evidence of a WiFi speed improvement or hardware success. The next cold temporary boot determines which actual buffer-return predicate kept the Pixel's grant denied. No Pixel action is needed until the verified image is delivered. The ordinary LineageOS installation is not flashed by the supplied `fastboot boot` command.

## Verified checkpoint and review limits

Selected host suites passed2072tests:827Owner,883IRQ and362Core. The two pre-existing private-image cases remain ignored. Two bounded-producer Rust cases, the actual two-buffer framebuffer test, four wrong-renderer controls and seven compiled producer/Core counterexamples passed. Full grant-transition callback bytes and inherited full wire/IO operation logs match with the new feature disabled. Parent and ancestor production sources recover exactly after stripping only the new marked blocks.

The AArch64 image packed successfully. The selected nested stack audit leaves348352bytes against a262144-byte requirement. All304capability mutations were rejected; SDK components, tool, whole loader/CapDL/report and the actual archive reproduce, with8NC capabilities among24581objects. The committed-source rebuild is byte-identical. The final private manifest binds these results to the final main commit and image hash.

The independent whole-change review found no Critical or Important issues and independently passed the wire replay under the older third-reply profile. One nonblocking wording issue remains recorded: the preceding paragraph overstates what the next boot can determine. If the denial recurs, retained returns can reveal the predicates during that boot; a different schedule or omitted middle can leave it unresolved. No prior Pixel event is reconstructed by an offline synthetic replay.

Decisions: capture actual revocations as well as returns; reuse writer-pass timestamps and identify revocations by an ordinal; compare full grant-transition bytes in addition to inherited adapter IO; retain private audit provenance; relocate only the new unshipped profile to internal cache with its original command path preserved after the external volume filled. These add bounded storage and verification work, and leave intra-pass commit timing unmeasured. Physical performance and whole-program stack remain outside this checkpoint; packaging and final source bindings were verified by the main task.
