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
