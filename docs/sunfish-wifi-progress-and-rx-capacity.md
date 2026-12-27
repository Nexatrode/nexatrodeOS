# Sunfish Wi-Fi progress and receive-capacity finding

## Progress review

The work has made diagnostic and protocol progress, but native Wi-Fi has not
completed firmware startup or connected to a network.

- The Linux control and delay captures in `credit-delay-v1` both observed the
  WLAN request, live WLFW, and a Linux interface. Delaying one credit by about
  1.1 seconds did not prevent those Linux observations. The paired locator
  captures likewise reached WLAN startup despite later registry publication.
- Native startup wiring and the bounded IPA indication work reached
  `IPA COMPLETE = 1` in the IMG_0252 evidence. The indication was published
  and its receive buffer returned, but WLAN RRQ and live WLFW remained zero.
- Native IMG_0271/IMG_0273 reached WLAN firmware RRQs. The firmware request
  option handling and peer-close path still failed before WLFW became live;
  offline replay exercised the corrected option path, but that replay is not a
  successful physical Wi-Fi boot.
- IMG_0275 reached `IPA COMPLETE = 1` with no runtime error and its observed
  WRQ/OACK/DATA/ACK exchange completed. It did not reach a WLAN RRQ. The ELF
  publication gap was about 815 ms after TX3/TX4 handoffs that each crossed a
  slow framebuffer flush.
- IMG_0276 (`WLAN STARTUP QUIET`) is a regression: `RUNTIME ERROR = 0x73`,
  `IPA COMPLETE = 0`, and no WLAN RRQ or live WLFW.

## IMG_0276 receive-capacity evidence

`RUNTIME ERROR = 0x73` is the `service_owner` failure path. Its failure panel
shows `[phase, command, parameter, rx_free, tx_free, remote_free]` as:

```text
00000001 00000009 00000031 00000000 00000005 00000002
```

The native FIFO adapter records this capacity diagnostic only when session
ingest returns `NoCapacity` in receive phase 1. At that point there were zero
free receive slots, five free transmit slots, and two free remote slots. This
identifies receive-pool exhaustion at a command-9 record carrying header field
`0x31`; it does not identify which receive slots were occupied or why.

The panel's WRQ/OACK/DATA/ACK publication/completion/close timestamps are
`0x0078A643`, `0x0082AE60`, `0x008A471A`, `0x00920664`, `0x00924894`, and
`0x009469D0`. ACK completion preceded close by 139,580 microseconds. This
exchange completed, but it did not establish IPA completion or WLAN startup.

## Next diagnostic

`Owner::receive_snapshot()` already exposes packed receive-slot states,
services, and reply bits. A follow-up panel can render those three values only
after a capacity failure. That is observational: it does not change FIFO
acceptance, grants, credit, buffer ownership, or scheduling. The snapshot
should be checked against the precise failure state before attempting another
runtime optimization.

## Commit boundary

At this review, `main` is at `5b417621` and matches `origin/main`. The working
tree has 106 changed or untracked paths, including three already staged files
from earlier ELF diagnostics and many experiment directories. The latest
`WLAN STARTUP QUIET` release and its private build/evidence live under ignored
`.wifi/releases` and `.wifi/evidence`. This report is committed by itself;
the unrelated staged and untracked work is not included.

## IMG_0277 (second `WLAN STARTUP QUIET` boot)

`RUNTIME ERROR = 0`, `IPA COMPLETE = 1`, `WLAN NAME RX = 0`, `WLAN RRQ RX = 0`,
`WLFW LIVE = 0`. MPSS sent no TFTP RRQ at all, so the firmware-path decoding
added in `tftp-options-v1` is not the explanation: both the old and new
decoders accept the same three `wlanmdsp.mbn` paths.

The deferred-paint change did not move the ServiceRegistry timing:

```text
TX3 RX 11,800,401  TX3 TX 12,970,921
TX4 RX 12,928,214  TX4 PUB 13,410,133
ELF RX 13,138,174  ELF Q 13,872,235  ELF PUB 13,952,221
ELF RX -> ELF PUB = 814,047 us   (IMG_0275: 814,913 us; IMG_0271/0273: ~220,000 us)
```

The serial ~460-480 ms gaps (TX4 RX -> TX4 PUB, TX4 PUB -> ELF Q) are
reproduced within 1 ms of IMG_0275 with paints deferred, so full-screen paint
is not their cause. The next diagnostic needs per-step timestamps for TX4 and
ELF (queue, intent request/grant, write, peer tail) and the paint-gate
`deferred` count across that window.

## Locator reply order vs WLAN RRQ (all archived outcomes + IMG_0277)

TX3/TX4/ELF are the ServiceRegistry locator lookups `avs/audio`,
`tms/servreg` and `kernel/elf_loader`. Across every archived device outcome
that recorded both replies:

```text
release                         TX4 RX     TX4 PUB    ELF RX     ELF PUB    RRQ
post-ipa-burst-capacity-v1      12815244   14708233   13029834   13250258   2
wlan-tftp-transfer-v1           12793782   14685051   13078715   13298752   5
wlan-tftp-options-v1            12941758   13424121   13151948   13966861   0
wlan-startup-quiet-v1 (0277)    12928214   13410133   13138174   13952221   0
ipa-indication-bounded-turn-v1  14228696   14574660   14651063   16897501   0
post-ipa-burst-early-v1         14276657   14628423   14704860   16981004   0
post-ipa-burst-intents-v1       14586152   14910081   15125509   16401706   0
post-ipa-burst-priority-v1      14178439   14526888   14602965   16975188   0
```

MPSS requested `wlanmdsp.mbn` only when the `kernel/elf_loader` reply was
published ~220 ms after its request and before the `tms/servreg` reply. In
every boot where TX4 published first, ELF was delayed 0.8-2.3 s behind it and
no WLAN RRQ followed. Eight boots cannot separate "ELF latency" from "ELF
before TX4"; both point at the same change: do not let a pending TX4 reply
hold `Owner.requests[0]` while an ELF request waits behind it.
