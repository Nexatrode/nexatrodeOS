# Show the current ELF admission boundary and exact reply envelope together

[IMG_9835](sunfish-startup-service-inventory-IMG_9835.md) establishes37 native service memberships matching Linux, with only WLFW and the later CoreSight instance absent. ELF acceptance-to-queue takes2.602691seconds, while publication-to-modem-read takes6.120milliseconds. Neither a generic modem-startup failure nor failure to consume the published reply fits that snapshot. A private timeout is not established.

Before choosing another scheduling change, the remaining question is whether this profile's wait occurs before service selection or at an exact admission gate, and whether the emitted ELF response uses the expected route/envelope and locator result. Earlier ELF-window panels predate the later ruleset receive/writer changes. This profile reuses their exact-request retained observations alongside the encoded response metadata in one boot; it does not add another capture mechanism or change scheduling.

Feature`sunfish-elf-wlan-boundary` inherits the delivered inventory profile. **WLAN ELF BOUNDARY** displays:

- ELF receive, queue, publication and Owner completion; receive-pass end, registry entry and selection, plus their phase intervals.
- Both previous same-peer reply owners at the first and last failed admission, gates/reasons, exact matched retirement sequence and admission state.
- The serialized reply's source/destination node and port, transaction, total QRTR wire length and confirm flag; request domain offset, total domains, returned rows, source-derived body match and host-credit state.
- The modem FIFO-read time, completion absence/visibility, bytes ahead, Core completion and Owner completion for the same ELF watch.
- Admission wait counters, historical IPA state, current64-slot live count, WLAN/WLFW outcomes, locator request/queued/name masks and original final ACK completion.

Rows23–28 replace the older ELF-window panel's MCFG details; that request already follows ELF and has its own saved evidence. The complete service table remains in IMG_9835's archived64-slot transcription. The new panel shows the live count, not another complete inventory.

The exact reply fields come from the serialized native datagram, not a Linux payload capture. Body match means the native response agrees with the source-derived expected success/revision/one-domain response for`msm/modem/wlan_pd`, instance180. The saved Linux trace did not capture the exact QMI transaction/body. First/last admission owners and the four retained receipts are bounded observations; absent values remain all-ones, omitted receipts remain explicit, and no new chronology is inferred from current service membership.

Only the diagnostic feature, renderer and tests change. Source boundaries recover every parent production Rust source and Cargo declaration outside the new renderer selection. No Owner/Core/Adapter transport, protocol policy, grant/ACK ordering, QRTR credit policy, FIFO validation, capability, mapping, clock site, shared-memory read or trace storage changes. Rendering/layout can perturb elapsed handset timing; no WLAN fix is claimed.

The actual physical renderer test uses distinct source/destination nodes/ports, transaction, length, all first/last admission-owner fields and matched receipt identities. It checks absent/clockless states, absent credit versus false body-match, the live count including slots31/32/63, and both physical framebuffers. Functional removal controls must fail for source/destination substitution, wire-length suppression, credit-state corruption and losing high live slots. Transport/Core regression and wire/I/O parity, fresh stack/capability/packed-payload checks and a committed-source byte-identical rebuild remain delivery requirements. Inherited negative binaries are separately reverified/rerun only where their actual compiler inputs are unchanged; they are not claimed as fresh child compilation.

Private output profile:`.cache/sunfish-native-wifi/private/native-elf-wlan-boundary-v1`. Its final manifest is readiness authority; a candidate directory alone does not mean ready. No device commands run automatically. Once verification is complete, use a fully powered-off temporary boot and wait at least one minute for **WLAN ELF BOUNDARY**.

Candidate image:69,025,792bytes, SHA256`8f5193e53f5466412724b534f7f810e71e5d5179ad6c07adfcd9765b6149aea0`. The fresh selected-stack audit leaves503,152bytes above the required262,144-byte headroom in the5MiB mapping. This targeted budget excludes TLS, indirect calls and other descendants; it is not whole-program worst-case stack certification.
