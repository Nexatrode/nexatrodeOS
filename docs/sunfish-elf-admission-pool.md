# Current ELF admission pool and retained writer summary

IMG_9845 spent1.892s before ELF queue admission, including1.837s after selection.
Four admission attempts and full-RX flags7 establish a different window from
IMG_9843's first-try admission. The current photo lacks the eight owners and
actual first release. The saved IMG_9725/9726 investigations already identified
older pressure from TFTP errors, QRTR credits, IPA DRIVER_INIT_COMPLETE and two
registry replies, and verified the existing first-free retry. Those old owners
cannot be assigned to the new boot without its identity snapshot.

The `sunfish-elf-admission-pool-panel` feature inherits the complete verified
queued-writer/early-receive policy and reuses existing `ElfTxSlots` captures.
It changes only renderer selection and the combined **ELF ADMISSION POOL** view.
There is no new priority, retry, receive turn, queue capacity, capture field,
clock, shared-memory read, capability or packet-retirement rule. Source-boundary
tests recover all parent Rust source and Cargo outside marked renderer blocks.

The core's reason2 failure capture occurs when no ordinary transmit slot is
free. It stores the opening and latest full snapshots, first observed real
release and eventual admitted slot. The next panel shows opening/latest times,
full-pool failure count (END_RX packs finished in bit0 and full-RX flags at bit8),
all eight latest owners including full-width node IDs,
the first freed slot's **opening owner**, empty mask, and successful admission.
The changed mask compares opening/latest metadata only. It cannot reconstruct
all intermediate packets, and the freed slot need not be ELF's admitted slot.
A missing full snapshot stays absent if the next boot admits first try; it must
not be reported as eight zero/empty owners.

Each slot's two rows show kind/flags/opcode, source/destination ports, remote
intent ID, packed length/sent count, packed QMI transaction/message, and both
node IDs. Flags are occupied1, started2, fully published4, GLINK done8, QRTR
done10, reserved remote intent20 and reference-flow40 (hex bits). Kind1 is QRTR
RESUME_TX, kind2 control, kind3 RMTFS reply, kind4 registry reply, kind5 other QMI
reply, kind6 TFTP reply, kind7 IPA and kind8 other. TFTP opcodes are big-endian
values decoded from the original header; QMI op is its message kind. Do not
infer a filename or error code from opcode5/length alone.

The existing first-free observer's causes are GLINK RX_DONE1, QRTR RESUME_TX2,
validated close cleanup of unsent TFTP replies3, validated RMTFS client-close
cleanup4, unpublished retry-OACK cancellation5 and unpublished first-OACK
cancellation6. Consult the exact call site before attributing a packet. A published packet is not freed
merely because the modem read its bytes. The ordinary retirement predicate still
requires actual GLINK and QRTR completion conditions. Unsent packets retain their
existing publication or validated cancellation paths.

The combined panel also exposes the full-RX turn's progress and retry result,
capacity-retry arm/entry/end/result, early-receive consumed flag, and eventual
admitted slot. Full-RX retry codes are queued1, waiting2, idle3, progress4 and
no eligible attempt5. Capacity retry has analogous result1–4, error5 and untouched0.
The queued writer's first/last times, count, publication mask, timed work and
maximum gap remain beside modem read/completion visibility and independent
WLAN/WLFW outcome. It is not necessary to trade this evidence for another
writer-only photo if pressure moves between admission and publication.

Offline tests replay full-pool waits, real RX_DONE release, competition for a
released slot, existing guarded retry, backlog processing and close/fault paths.
They do not identify the current handset's hidden owners or justify speculative
retirement. The renderer tests distinguish all eight latest owners, opening vs
latest, freed vs admitted slot, absent captures, high node IDs and both buffers.
Functional mapping/removal controls must reject each corresponding substitution.

Private profile:
`.cache/sunfish-native-wifi/private/native-elf-admission-pool-v1/`.
The manifest binds source, image, preserved parent artifacts, host suites,
functional controls, selected stack budget and packed capability/SDK audits.
Physical WLAN startup remains unproven until a new manual boot. The selected
stack audit excludes TLS, indirect calls and unmodelled descendants; it is not a
whole-program worst-case bound.
