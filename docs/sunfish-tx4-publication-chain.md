# TX4 publication chain

IMG_9869 showed ELF admission waiting for transaction 4 to publish: two failed checks followed by admission after TX4 publication. TX4 spent 1,692,202 us queued, then another 248,881 us elapsed before ELF admission. The compact startup view displayed only eight of its 31 retained control headers. This image exposes the existing full journal and the exact target's scheduling counters; it changes no transport decision and promises no speed improvement.

Profile: `.cache/sunfish-native-wifi/private/native-tx4-publication-chain-v1`. Feature: `sunfish-tx4-publication-chain`, default off, inherits `sunfish-elf-startup-chain`. Title: **TX4 PUBLICATION CHAIN**. Temporary boot only; the user operates the Pixel.

## Reading the panel

All numbers are hexadecimal. `FFFFFFFF` means unavailable, not zero. Absolute times are microseconds from runtime start; duration columns are converted separately and can differ by one microsecond through rounding. Clockless records preserve their non-time fields.

| Rows | Meaning |
| --- | --- |
| 2 | Runtime error, reserve-used, exact ELF trace match, ELF window flags, admission attempts, omitted admission snapshots. |
| 3–4 | TX4 and ELF received, queued, published, Owner completion, RX-to-queue and queue-to-publication duration. |
| 5 | Registry target older/newer transaction, peer node/port, target queue observation and own-return completion time. Confirm the newer transaction is 4 before treating its counters as TX4. |
| 6–7 | All eight retained ELF admission snapshots, four mini-lines per row. Columns: time, sequence, reason, outstanding count, gate mask, left transaction/flags/kind, left remote intent, right transaction/flags/kind, right remote intent. |
| 8 | Exact registry target publication calls, mask, transaction, bytes, frozen state and maximum ACK age. These are not the ELF writer's counters. Frozen 0 means live/partial; unavailable target means all unknowns. |
| 9–12 | Ordinary and borrowed-turn first-failure gate histograms, followed by ACKs committed, ACK write blocks, local returns and advertisements sent ahead. These are counts, not elapsed times or independent simultaneous conditions. |
| 13 | TX4 work start, end, RX/TX callback counts, producer omissions, number of retained headers displayed. All retained slots are shown. |
| 14 | Work finished, unparsed callbacks, clockless callbacks, other commands, work peer node/port. Compare endpoint with row 5 rather than assuming scopes match. |
| 15–24 | All 40 journal slots, four mini-lines per row, in producer order. Columns: time, direction (0 RX/1 TX), full channel shifted 16 bits plus command, parameter, record bytes, QRTR type, metadata A/B, QMI transaction shifted 16 bits plus message. For type 6 metadata is decoded DEL_CLIENT payload node/port; undecoded payload is unknown. For other QRTR types metadata is envelope source/destination port. Unused slots remain unknown. |
| 25 | First prearm pass, queue flags, first-pass flags, first borrowed gate, prearm passes, own-return completion time. |
| 26 | ELF peer-tail read, completion last absent/first visible, bytes ahead, Core completion and Owner completion. Independent post-publication scope. |
| 27–28 | IPA completion, PD state, WLAN requests, WLFW servers, live services, ELF completion; live IPA flags, registration/driver requests, commits, accepted responses and pending message. |

The work producer retains first16/latest24 when it overflows. `OMIT` is producer omission; this view adds no display omission. RX/TX counts include unparsed callbacks, which have no stored header. Unparsed/unknown/omitted records prevent claiming a complete timed sequence. Work end is the publication observation, not modem receipt. A partial work window's latest record does not establish publication. The journal and publication counters have independent typed lifetimes; use row 5/14 endpoints and row 3/13 bounds to establish relevance. Same-sized grant requests across an unrendered gap need not be the same request.

## Gate decoding

Ordinary indices 0–7 are respectively: used registry turn/cooldown, TFTP priority, pending intent ACK, target request's RX_DONE pending, no exact registry candidate, another registry candidate, credit/priority exclusion, selected. Each pass increments its first failing gate, or selected.

Borrowed indices 0–B are respectively: no intent ACK, negative/denied ACK, no unadvertised backing, no ACK yield or matching converted/ready handoff, registry turn already used, TFTP priority, WRQ return priority, target request's own RX_DONE pending, borrowed opportunity already used, no exact candidate, credit/other priority exclusion, selected. Later conditions are deliberately not inferred after an earlier failure. The existing ready-handoff exception can satisfy the yield check for the exact candidate.

Publication mask low bits 0–6 record no suitable intent, outstanding outgoing intent request, control selected, other DATA selected, blocked selected write, DATA written and outgoing intent request selected. Bit7 successful priority; bits8/9 borrowed pregrant attempt/commit; bits10/11/12 conversion arm/attempt/commit; bits13–16 conversion observed, own-return pending, no exact candidate and used opportunity; bits17/18 converted-credit attempt/commit; bits19/20 ready-registry handoff attempt/commit; bits21/22 TX3 own-return attempt/commit. These flags report observed paths and do not relax any eligibility rule.

Admission reason 0 is admitted, 1 same-peer admission guard, 2 transmit capacity, 3 legacy flow capacity, 4 reference credit, 5 reference flow-table capacity. Gate bits are multiple outstanding1, non-registry2, other endpoint4, unpublished8, no remote assignment10, GLINK done20, QRTR pending40, no reference flow80 (hex). Entry flags started1, fully published2, GLINK done4, QRTR done8, remote assigned10, reference flow20. A missing remote assignment does not prove no fitting buffer existed. The bounded reserve status does not establish which earlier capacity gates failed.

## Verification and limits

The physical renderer test uses distinct TX4 and ELF counters, all40 slots, producer omissions, high channel IDs, valid/undecoded DEL payloads, ordinary QRTR ports, absent/partial scopes, unknown clocks and dense-to-sparse redraw against a clean sparse render on both buffers. Five independently compiled wrong renderers must fail. Source reversal must exactly recover parent Rust and fixtures. Fresh full Owner/IRQ/Core suites, feature-on/off complete wire/IO comparisons, native packaging, capability mutation tests, SDK/archive reproduction and selected stack audit precede delivery. Final immutable private manifest supplies exact hashes, counts and review disposition.

Seven producer/Core mutation controls are inherited from the unchanged denied-return profile with source/binary hashes checked; they are not claimed freshly run. The selected nested stack audit excludes TLS, indirect calls and unenumerated descendants. The observation-only layout can perturb timing. No handset result or connected WiFi is established offline; WLAN firmware startup, device readiness and actual networking still require hardware evidence.

Review caveats: the ACK fixture currently shares its five ACK values with the ELF fixture, so the counter-source negative control chiefly covers calls/mask/transaction/length/gates. Production ACK fields use the target snapshot. An absent work window renders zero counts/FIN with unknown timestamps and endpoint, whereas an empty live window has a known endpoint; use those columns to distinguish them. Both remain deferred Minor test/presentation limitations.

Verified offline: 2,072 full-suite tests passed (827 Owner, 883 IRQ, 362 Core); two pre-existing private-byte cases ignored, one in each Owner/IRQ suite. Complete on/off transport IO, Write bytes and denied-grant policy callbacks matched. Physical renderer/source recovery/parent regressions and five compiled renderer controls passed, including a separate second-buffer corruption rejection. All304capability mutations were rejected. The actual archive reproduced 24579 objects and eight NC mappings. Selected nested-stack headroom was 348352 bytes against 262144 required. A root-package clean in an isolated populated target forced a fresh compile/link identical to the packaged ELF; final delivery rebinds this proof to the delivered source commit. Seven unchanged producer/Core mutation controls were inherited and hash-verified. No physical result is claimed.
