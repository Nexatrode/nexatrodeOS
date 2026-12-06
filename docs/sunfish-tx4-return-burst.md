# TX4 return burst

IMG9978 retained eight of thirteen ordinary fallback calls; the five omitted results are unknown. The original ACK follow-up was Idle with eight RX bytes and no committed header. That observation cannot locate the veto within the guarded writer. TX4 queue to publication was 2555.440 ms, ELF admission 2432.509 ms. IPA and ELF completed; WLAN requests and WLFW servers remained zero.

The real checked replay accepts a pending 120-byte grant request after that veto. An ordinary receive return followed by four checked calls can send the remaining return, advertisement, positive ACK and exact transaction 4 reply, in the same wire order as separate calls. This is a controlled occupancy replay, not a complete reconstruction of modem timing.

The new leaf `sunfish-tx4-return-burst` inherits the previous fallback profile. After an ordinary ReceiveDone commits, a once-per-transmit budget can group at most four additional existing guarded writer calls. The exact unpublished registry transaction 4 must be queued to peer 0:9, with its old credit and grant loans already spent. The existing receive-return fairness witness and protected-work checks remain. Cached RX must be known empty; every extra call still validates fresh RX, route/domain/status/cursors, FIFO ordering and publication. Grant advertisements precede ACKs; normal QRTR credit and packet selection are unchanged. No old loan is reset, no completion is synthesized, and no packet is retired early.

The group stops for RX, backpressure, an error, exact full publication, or the fourth attempt. It counts committed read notifications as well as Session commits. Each attempt clears its current publication/RX/end-ordinal observations before IO, retaining prior commits and packed result bytes. An unwind leaves those current observations unknown, unfinished evidence and normal quarantine. This scheduling change performs additional normal checked IO and existing clock samples; metadata declares both. It does not promise a native timing improvement or working WiFi.

The settled **TX4 RETURN BURST** panel preserves the previous eight-call fallback and forty-header journals and ELF receipts. Row 13 shows: returned local intent ID; attempts; commits; packed result bytes; known full TX4 publication; cached RX bytes. Its second small line shows started/finished bits, work ordinals before/after, stop reason, early RX queue, and limit 4. Result bytes: 1 Idle, 2 AwaitingIntent, 3 Blocked without notice, 4 Blocked with committed notice, 5 Session, 6 error. Stop reasons: 1 published, 2 Idle, 3 Blocked, 4 AwaitingIntent, 5 quota, 6 error. FFFFFFFF means unavailable. These observations never authorize writes.

Offline verification covers exact wire order and real reply completions through idle, quota exhaustion and ordinary fallback, fresh RX, backpressure, faults/unwind, failed original return, spent/reset budgets, clockless eligibility, selected display on both framebuffers and feature-off source recovery. Existing protocol, native stack, package, SDK and capability checks remain required. Selected stack analysis excludes indirect/TLS/unlisted paths.

After the image has passed final verification, cold boot to bootloader and temporarily run:

```sh
"$HOME/Library/Android/sdk/platform-tools/fastboot" -s 02281FQC200058 boot \
  "/Volumes/untitled/sel4-personal-os/.cache/sunfish-native-wifi/private/native-tx4-return-burst-v1/fastboot.img"
```

Send the settled TX4 RETURN BURST panel. No device commands are run during preparation; prior profiles and workspaces remain preserved.
