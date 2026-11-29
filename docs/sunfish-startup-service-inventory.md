# Compare broader modem service progress after the early replies

[IMG_9834](sunfish-ruleset-queued-rx-IMG_9834.md) establishes that both EFS negative replies complete before close, both later ruleset replies are read before close, and ELF completes with its credit. The pending-RX vetoes do not stop the normal writer from progressing. An unconditional retry after the captured receive idle would occur after the replies were already read. These observations do not establish the veto or the late remote buffer returns as the cause of absent WLAN startup.

## Saved Linux comparison

The separate successful locator reference, `elf-locator-reference-prepared-v1/run/`, retains both QRTR add-event timing and a later actual live provider inventory. Its original summary hashes are rechecked by the private profile's `compare-startup.py`; the resulting `linux-startup-comparison.json` includes the complete numeric tables and source hashes. No Pixel command or new web lookup is needed for this comparison.

- By the likely ELF request at138.272783 and completion at138.273157, the same-clock GLINK/QRTR trace has observed29 remote service-add events. That remains29 at the first WLAN socket RRQ at138.273848852. This ELF association uses sizes/order/intent identity and locator logs; the reference did not capture an exact QMI payload or transaction ID.
- The first WLAN socket receive follows the likely ELF completion by691.852microseconds, using the trace/socket monotonic clocks. Locator printk and TFTP path-log timestamps are not mixed into that interval.
- WLFW service69decimal (`45`hex), packed instance1, is advertised at138.454084. Firmware requests therefore precede WLFW discovery in this reference. Passive WLFW discovery is not a host instruction that starts the modem's WLAN worker.
- The later saved live inventory has39 remote entries. Known entries include subsystem control43/1202hex, service-registry notification66/B401hex, and IPA49/201hex; later entries include CoreSight51/301hex and WLFW69/1. The complete table contains additional modem services and is retained privately rather than guessed from the two unclassified announcements on IMG_9834.

Add-event chronology is not a reconstructed live inventory: deletion events are not recorded by that trace. The later provider file supplies the actual later snapshot. Ports and slot order vary across boots, so compare service/packed-instance/node membership, not equality of endpoint numbers. A service missing from the reference set is a discriminator, not proof that it is a WLAN prerequisite. The reference snapshot and its instrumentation belong to a different boot from the October25 cold journal.

The October25 successful cold journal independently confirms missing ruleset/modem_efs reads before WLAN and MCFG8.297133seconds after the first WLAN request. Earlier [MCFG review](sunfish-mcfg-post-elf-review.md), [early-startup notes](sunfish-early-startup-prerequisites.md) and [IMG_9806](sunfish-ready-startup-outcome-IMG_9806.md) already record successful original writes/ELF/early negative replies with native WLAN still absent. Repeating a generic MCFG outcome or treating ERROR1 followed by close as a failed OACK/DATA transfer would not resolve the remaining branch.

## New question and display

Native already retains a bounded64-slot authenticated remote-server registry and exposes `remote_server(index)`. The recent writer panels do not display its contents. The next discriminator is whether native has progressed through the broader modem service set seen around Linux's ELF exchange, or whether only the WLAN branch remains absent while other modem services are present.

Feature `sunfish-startup-service-inventory` inherits the delivered queued-RX profile and changes only the diagnostic renderer. **MODEM SERVICE INVENTORY** displays every current slot00–3F, with service ID, packed instance/version, node and port. Absent slots are all-ones and are not compressed out; the LIVE count independently counts occupied slots. A compile-time assertion requires the underlying table to remain64 slots, preventing silent loss if its capacity changes. These are current entries, not a new announcement history or proof of their availability at ELF publication. They cannot identify the two earlier R3 announcements by time or recover R2's omitted72bytes.

The header retains runtime error, historical IPA completion, WLAN PD/query state, WLAN RRQ/WLFW counts, ELF receive/queue/publication/read/Core/Owner clocks, original final ACK, first ruleset/EFS completions and EFS closes, R2/R3 publication/read clocks, ruleset/receipt counts, locator request/queue/name-completion masks and all seven locator-name query counts. SERV/GPS/ELF/WLAN/PDR/DUMP is the existing counter order; OTHER appears separately with AVS's dedicated count. Locator last name/offset/domain count, current server count, IPA driver-request count and pending ID are also shown.

The footer reuses the first TFTP RRQ/WRQ accepted after matching ELF completion (path/opcode/peer/body length), global read count/kind mask, current MCFG file length and the first four post-completion QRTR header projections. Path categories are1 server-check,2 MCFG,3 ruleset,4 EFS,5 WLAN image,6 other,7 decode error. These accepted-after boundaries do not timestamp modem generation, and the first four headers are not a complete post-ELF trace. MATCH/CREDIT remain alongside the four projections. All-ones means unavailable, including no pending IPA ID or no committed file; file0 means an existing empty file.

No production Owner, Session, Adapter, controller, grant/credit/close policy, service-loop turn, timestamp site, shared-memory read, validation, mapping, capability or firmware provider changes. It adds no trace storage. Rendering more retained metadata and changed code layout can still perturb elapsed handset time. No timing improvement, missing prerequisite, private deadline or WLAN fix is claimed.

## Offline verification and delivery

Source boundaries recover the exact parent production sources outside the feature/renderer additions. The actual physical renderer checks all64 slots, sparse holes,31/32/63, all post-ELF path categories, distinct locator counters, absent/clockless outcomes, post-ELF headers and both buffers. Four functional mutation controls must fail for losing high slots, swapping service/instance, dropping post-ELF headers or making absent path look valid.

Current/prior Owner/Core and IRQ suites and inherited source/rendering regressions remain required. The46 inherited functional controls are separately reverified and rerun using their immutable parent binaries: actual compiler dependency files and unchanged Rust inputs establish that the new display cfg is absent from those transport/Core inputs; unrecorded include-string inputs are additionally matched byte-for-byte inside each relevant compiled binary. This is not a claim of fresh child compilation of those controls. Their cases, source/mutation/binary hashes and exact scope are retained in `inherited-controls.json`. New display controls are compiled against the new renderer. Native readiness still requires the fresh stack,304 capability mutations, eight actual packed NC maps, complete loader/report/CapDL reproduction, payload/boot checks, immutable parent artifact verification and committed-source byte-identical rebuild.

Candidate image:69,017,600bytes, SHA256 `5c4df7cd2ab424364bd711ca4e86a5d70635017b6f3800ddd4f50733c33ba6f4`. The selected native stack audit leaves503,152bytes, above the required262,144byte headroom in the five-MiB mapping.

Private profile: `.cache/sunfish-native-wifi/private/native-startup-service-inventory-v1`. Its final manifest is readiness authority. Once complete, perform a fully powered-off temporary boot:

```sh
"$HOME/Library/Android/sdk/platform-tools/fastboot" -s 02281FQC200058 boot \
  /Volumes/untitled/sel4-personal-os/.cache/sunfish-native-wifi/private/native-startup-service-inventory-v1/fastboot.img
```

Wait at least one minute for **MODEM SERVICE INVENTORY** and photograph the whole panel, using overlapping close-ups for the small table if needed. No device action is automatic.

## Device result

[IMG_9835 comparison](sunfish-startup-service-inventory-IMG_9835.md): all37 native memberships match Linux; only CoreSight51/301hex and WLFW69/1 are missing.
