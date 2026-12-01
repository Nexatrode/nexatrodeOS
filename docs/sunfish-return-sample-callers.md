# Return sample callers

The `native-return-sample-callers-v1` image shows **RETURN SAMPLE CALLERS**. It extends the immutable `native-ordinary-return-work-v1` capture without changing FIFO validation, grants, credits, fault handling, writer turns or native I/O counters. It adds no I/O or clock reads. Manual cold temporary boot only; the build performs no handset actions.

IMG_9877 showed all five retained final DATA buffers returned, with 72–384 native I/O attempts in each tail-to-return interval. These intervals can overlap. IPA and ELF completed, but WLAN requests and WLFW services remained zero. This diagnostic attributes checked sample attempts to their source callers; it does not establish a performance improvement or working Wi-Fi.

A stable dictionary retains the first 32 `(file, line)` pairs seen while at least one consumed final record awaits its checked return. `file` is the existing FNV-32 basename hash; the profile's `caller-source-map.json` maps hashes to source files with their exact hashes. Collisions retain all candidate files. Lines refer to the recorded source revision, not a later checkout. Unknown, zero-line or overflow sites increment OTHER; entries never recycle. Counts are attempts, including failed checked samples.

Each retained record has 32 bounded u16 bins, a total and OTHER. Counting begins only after its matching physical tail update succeeds. It includes samples inside its return publication until that checked write succeeds, then freezes. Reusing an unreturned intent invalidates the old identity. Failed samples leave a partial pending window. Reset clears both dictionary and journal only when the existing validated reset succeeds. Eviction retains the existing first four/latest eight policy.

The panel selects the latest five consumed final records, including pending windows. A–E identify their ordinals. Three summary rows show two records each (the sixth is unknown):

- First line: ordinal, intent, QRTR type, metadata 0/1, lifecycle flags, return command, sample total, OTHER.
- Second line: ordinal, independent native status/cursor/read/control attempts, native status minus sample attempts, sample flags, RX position, total native I/O attempts.

Lifecycle flags retain the existing copied=1, final=2, tail=4, returned=8, invalidated=16, missing header=32, saturated identity=64 meanings. Sample flags are saturated=1, native status smaller than samples=2, pending=4, OTHER present=8. A negative or unavailable residual is unknown, never zeroed. The two count sources are shown separately; a residual is diagnostic evidence, not proof of its cause.

The 32 dictionary rows show site number, file hash, line, selected-record total, then A–E counts. Totals across records can overlap and are not an exclusive operation or time budget. An unused column/site is FFFFFFFF. A known unused bin is zero. Histogram overflow makes bin/OTHER values unknown; a still-exact u32 total remains usable. A saturated total is unknown. Pending counts are partial, not completed return costs.

Footer rows retain transaction 4 and ELF timing, skipped/OTHER/selection omissions, independent native counters, lifecycle totals, covered timing validity, IPA and WLAN/WLFW outcomes. No filename or TFTP opcode is inferred from a QRTR header.

The metadata bound grows from 2048 to 3072 bytes only for this leaf feature. The selected native handoff must retain the same minimum 262144-byte stack headroom. That audit excludes TLS, indirect calls and unenumerated descendants. Native histogram attribution is CPU work, so a new handset boot remains necessary to measure its effect on timing.

Verification records distinguish current full suites/on-off wire and I/O replays, fresh caller counterexamples, and inherited parent negatives whose source reversal and original inputs are rehashed. Inherited evidence is not reported as a fresh rerun. The profile manifest and independent proof bind the committed revision, packed image, sources, SDK, actual NC archive and capability audit. Physical behavior remains untested until the user cold-boots this image.

From cold bootloader:

```sh
"$HOME/Library/Android/sdk/platform-tools/fastboot" -s 02281FQC200058 boot \
  /Volumes/untitled/sel4-personal-os/.cache/sunfish-native-wifi/private/native-return-sample-callers-v1/fastboot.img
```

Send the settled panel, with close-up photos of the dictionary rows if needed. No further Pixel command is required before this image is ready.
