# ELF receive work between writer passes

IMG_9883 showed an admitted ELF reply waiting 1,207.017 ms to publish. Fourteen writer passes ran; the original eight-entry journal omitted six. Retained choices included repeated reusable receive returns, later ordinary returns, a credit and the ELF reply. Ten returns ran ahead of the pending grant ACK. Its post-publication RX journal cannot reconstruct the earlier receive sequence.

The existing checked replays still reject borrowing an ACK turn while unread RX remains. This image preserves that policy and every validation, grant-order and QRTR-credit boundary. It adds a passive journal rather than another scheduling exception.

## What this image records

`native-elf-between-writers-v1`, feature `sunfish-elf-between-writers`, displays **ELF BETWEEN WRITERS**.

The scope binds the first admitted ELF request by its full opaque owner/generation/intent handle. It starts when the adapter first observes that admitted handle. It is independent of the narrower transaction 3→4 observer. A pure Session getter copies existing completed writer observations; it reads no clock or transport state. The original eight-entry Session journal remains unchanged.

The new bounded mirror retains 16 writer records, tagged with their actual pass number. Each contains the existing start/end samples, command, kind, flags, transaction, parameter and callback result. The companion 16-entry RX journal records a physical consume only immediately after the checked tail store and post-store validation succeed, before optional notification. It stores ordinal, preceding completed writer pass, original tail position and six raw little-endian words. These are a header prefix, not a complete QRTR/TFTP payload. An early queued OPEN counts as physical consumption; this does not claim application dispatch.

Both journals preserve first four and latest twelve, reporting omissions. Pass gaps, saturation, changed scope and failed writer outcomes remain explicit. The scope freezes on genuine ELF publication, before later completion processing. A successful checked transport reset clears it; a refused reset does not. Existing receipt bounds, all 24 retained post-publication RX records and IPA/WLAN outcome fields remain displayed.

`SCOPE TO PUB CALLS` uses independent existing native I/O counters from first adapter observation of admission through publication. It is not a timestamp of the queue operation. Missing, regressed and saturated endpoints stay unknown. No new I/O, clock sites, timing enables, writer turns or scheduling changes are introduced.

## Offline evidence and limits

Real Session/Adapter/FIFO replays cover repeated NEW_SERVER reuse, an outstanding earlier transaction 3 owner, the actual ELF response, grant ACK and optional QRTR credit. Eight scenarios vary cursor wrapping, clocks and confirmation; each records every Transmit/Receive result and reaches successful terminal idle with empty cursor pairs, releasing both exact reply owners. The absent-scope case preserves its earlier outstanding owner explicitly. On/off comparison includes complete bytes, ordered checked I/O, clock-call counts, results, cursors and ownership. Separate cases exercise absent scope, stale/quarantined entry, failed tail/read/post-store validation, notification failure after confirmed consumption, blocked/retry, changed copy/ingest rejection, cached/deferred delivery, uncertainty after a genuine writer pass, checked reset, direct admitted-owner changes, retention and saturation. Physical renderer tests cover full-width values, sparse clearing, unknowns and both framebuffers.

These replays do not recreate the six writer choices or pre-publication packets missing from IMG_9883. They establish that the capture can record those paths without changing them. The next handset result should show which receives occurred between actual writer passes and why returns kept taking priority. It does not itself establish a speedup or a new WLAN milestone; WLAN firmware requests and WLFW remain unobserved in IMG_9883.

## Manual cold temporary boot

Leave LineageOS running until the image is reported verified. From cold bootloader fastboot, run:

```sh
"$HOME/Library/Android/sdk/platform-tools/fastboot" -s 02281FQC200058 boot \
  /Volumes/untitled/sel4-personal-os/.cache/sunfish-native-wifi/private/native-elf-between-writers-v1/fastboot.img
```

Wait for the settled **ELF BETWEEN WRITERS** panel. Capture the full screen; two close photos can preserve the small writer/RX rows. The command temporarily boots the image; it does not flash a partition.
