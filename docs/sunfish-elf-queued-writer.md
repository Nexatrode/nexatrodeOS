# Queued ELF writer attribution after the early receive handoff

IMG_9843 confirms 74 ms admission but 1177 ms from queue to publication. The
queue accepted ELF first try. Earlier same-peer replies had already published;
ELF published before their real completions. The screenshot therefore isolates
the wait to publication without identifying its precise transport condition.

The `sunfish-elf-queued-writer-panel` feature inherits the entire verified
`sunfish-elf-early-service` policy. Its only production delta is the renderer
selection and new **ELF QUEUED WRITER** overlay. No scheduling or writer rule,
protocol packet, receive turn, validation boundary, credit, grant, clock site,
shared-memory read site, capture storage or capability changes. Source-boundary
tests recover every parent Rust source and Cargo feature after removing the
marked renderer blocks and feature line.

The panel reuses the existing `ElfQueuedTurnTrace`, `ElfWriterTrace`, frozen
publication summary, and eight retained writer records. It retains the exact
response envelope, modem FIFO read/completion clocks, first-ELF receive phases,
original final ACK and independent WLAN/WLFW outcome. Gate arrays count the
first failed condition on a call, not all simultaneously failed conditions.
They cannot be summed as elapsed time or automatically blamed on the last gate.

Rows 4–8 show the early handoff, existing one-shot queued-turn arm/entry/end,
writer first/last/call counts, timed totals, maximum inter-call gap and queue to
first-call gap. `LASTPUB` includes the final write and any gap since the last
retained completed call. The existing trace freezes on exact ELF publication;
the final successful write may have no completed retained record. Its active
flag can consequently remain set after freezing. Timed totals are not complete
CPU accounting, and records may be omitted. Do not subtract them from total
latency and label the remainder as a specific runtime operation.

Rows 9–10 contain ordinary turn gates 0–7: cooldown, TFTP, intent ACK, own
RX_DONE, no candidate, different candidate, credit, selected. Rows 11–13 contain
borrowed-grant gates 0–B: no ACK, denial, no unadvertised backing, no ACK yield,
cooldown, TFTP, protected WRQ return, own return, used opportunity, no exact
candidate, credit, selected. These labels follow the existing source-derived
counter order; current configuration can refine individual predicates.

Row 14 shows ACK sent/blocked counts, done/advertisement work ahead and maximum
ACK age. Rows 15–22 show each retained writer start/end, packed command-kind-
flags-transaction, parameter and callback result. Result 0 means no callback
was recorded, 1 success, 2 WouldBlock and 3 uncertain. Command 0 with parameter
zero can be a synthetic yield marker, not an on-wire GLINK packet. Record flags
are fitting buffer, exact ELF selected, blocked and uncertain, in bits 0–3.
The fitting-buffer flag is sampled at record finalization, after any selected
write, rather than a new pre-selection observation. Selection alone does not
prove publication.

Offline verification replays the actual Owner/Router backpressure, no-intent,
ordered grant/credit, blocked-write, close and fault cases. Those schedules can
show why the preserved fallback is required, but do not reconstruct the modem's
unrecorded traffic or reproduce its 1177 ms wall time. Existing functional
policy controls are freshly compiled with their recorded configurations; the
new renderer has separate removal/mapping controls. The independent Linux C
locator encoder comparison remains offset-zero source agreement, not a captured
Linux payload or proof of proprietary firmware behavior.

Private build profile:
`.cache/sunfish-native-wifi/private/native-elf-queued-writer-v1/`.
The manifest binds the committed source, image, parent preservation, regressions,
functional controls, selected stack budget and complete packed capability/SDK
verification. Actual Pixel timing and WLAN startup remain untested until the
next manual cold fastboot. This image diagnoses the publication wait; it does
not implement another writer-priority change.
