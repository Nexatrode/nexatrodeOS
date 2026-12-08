# First-ELF validation phase diagnostic

`sunfish-elf-validation-phases` inherits the checked-sample and full-service
observers. It adds an 80-byte native aggregate scoped from actual publication
of the exact first ELF reply to its generation/session/request-matched normal
receipt. An absent or reset watch exposes no aggregate. Unrelated and reused
intent IDs cannot finish it.

The original native validation and action execute in their existing order.
The observer reuses the existing stage callbacks, takes additional clock
readings and preserves operation results, quarantine, FIFO checks, grant
advertisement/ACK order and QRTR credits. Independent WRQ clocks take precedence;
missing or incompatible clocks make the aggregate unknown. A failed operation,
partial phases, regressing clocks or overflow cannot produce valid phase costs.
This diagnostic is not a performance fix or evidence that Wi-Fi can connect.

## ELF VALIDATION PHASES panel

Rows 6–13 retain the 32 caller bins. File IDs are FNV1a32 of the UTF-8 basename;
line numbers are compiled caller locations. The release's `caller-source-map.json`
records the source dictionary and collisions. Unknown nonzero IDs may occupy
normal bins; absent sites, zero lines and exhausted capacity use OTHER.

Row 14, first data lane, lists validation totals in this order:
fault/control, ASID, route, registers, setup and table. The second lane lists
operation count, bad data, fault, finished, seen, count coverage and numeric
validity. Row 15, first lane, lists pre-validation, action body, post-validation,
phase sum, pre-plus-post envelope and envelope-minus-phase sum. Its second lane
retains OTHER attempts, failures, three call counts, time and flags.

Costs are microseconds. `FFFFFFFF` means unavailable or invalid; zero can be a
valid measurement. Phase costs require a finished valid aggregate and operation
coverage matching the receipt-window call counters. These totals overlap other
panel timings and must not be added as independent CPU time.

Row 4 retains four coarse I/O durations and transmit count/omissions, with runtime
phase totals in its other lane. The checked caller bins, receipt information,
24 receive headers, grant context, detailed I/O and startup outcomes remain.
Some former transmit summary fields give way to the phase aggregate.

## Durable release

Required private inputs live in `.wifi/inputs`, toolchains in `.wifi/toolchains`,
historical evidence in `.wifi/evidence`, and new release evidence in
`.wifi/releases`. Only the new native compiler target is disposable under
`.cache/sunfish-wifi-build`. See [the storage guide](sunfish-wifi-workspace.md).
The release binds the tracked historical archive anchor and all canonical
private inputs, including a provider whose only change is input path relocation.
Both final consumers verify those bindings and execute the selected panel fixture.

The native stack audit is a selected-path bound with existing exclusions for
TLS, indirect calls and unrelated descendants; it is not a whole-program stack
proof. A cold device boot is still required to obtain actual phase values and
observe WLAN firmware requests or WLFW service announcements.
