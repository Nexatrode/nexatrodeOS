# First ELF receive handoff

IMG_9842 accepted ELF, then spent about 869 ms in the receive pass before the
normal registry service could run. The new opt-in `sunfish-elf-early-service`
profile ends that pass after the first ELF lookup's ordinary checked RX/writer
iteration. It does not queue or publish a reply inside receive handling.

The native runtime enables this once at owner attachment. Live first-lookup
identity and the held request authorize the handoff. A consumed handoff cannot
rearm. The same budget-expiry continuation retains IRQ ownership. Earlier
registry requests, transmit capacity, QRTR credits, grant advertisement/ACK
ordering, lifecycle checks and pending-close cleanup retain their normal paths.
No new shared-memory read sites, clocks, capabilities or early packet retirement
are introduced. The prior optional full-pool turn remains available only under
its own live predicates.

The actual Owner/Router tests cover enabled/disabled behavior, a structural
104-byte grant/control backlog, partial receive frames, full transmit capacity,
non-ELF queries, pending firmware close, lifecycle faults, uncertain writes and
unwind. The structural backlog is not a reconstruction of the handset bytes.
A grant not yet accepted may follow the ELF write under the existing writer;
when a grant is processed its advertisement still precedes its ACK.

An independent host test compiles the cached Linux `qmi_encdec.c` algorithm,
original PDR descriptor tables and SM7150 domain definitions with host type and
allocation shims. Seven offset-zero native locator replies agree byte for byte
with that encoder; the ELF reference body also agrees. This is stronger than
comparing native against its own reference constant, but is not a captured Linux
QMI payload or proof of private modem acceptance. Pagination beyond the observed
offset-zero queries is outside that test.

The next panel is **ELF EARLY SERVICE**. `EARLY FLAGS RX TX ADMIT TRIES` shows
bit 0 enabled and bit 1 consumed, the completed receive/writer iteration counts,
and normal admission attempts. Existing timestamps show acceptance, receive-pass
end, registry entry/selection, queue, publication, modem consumption and completion.
The inherited optional full-RX outcome remains separately visible. WLAN and WLFW
counters remain the outcome test; faster ELF alone does not establish working WiFi.

Private build profile:
`.cache/sunfish-native-wifi/private/native-elf-early-service-v1/`.
Its manifest binds the committed source, compiled image, host results, independent
Linux encoder output, functional mutation controls, selected stack audit and
packed capability/SDK verification. The selected stack audit excludes TLS,
indirect calls and unmodelled descendants; it is not a whole-program worst case.
No handset command is run during preparation.
