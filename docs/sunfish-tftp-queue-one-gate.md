# TFTP queue one gate

The `native-tftp-queue-one-gate-v1` image displays **TFTP QUEUE ONE GATE**, retaining the prior return-sample caller capture. It tests a narrow reduction found in IMG_9879: the retained-reply owner validated immediately before a queue API that performed the same live validation again, with no callback or FIFO operation between them.

The new feature omits only the outer retained-reply revalidation. Both normal and traced queue APIs still perform their fresh status/identity/generation/cursor gate before the existing Session route, capacity and QRTR admission checks. Opaque request validation occurs upstream; eligible retry cancellation remains in the owner before either queue API. The normal queue API accepts an explicit route and payload, rather than a request token. Physical receive/publication validation, grant advertisement before ACK, credits, writer budgets, buffer lifetime and checked memory mappings are unchanged. No checked result is cached or reused across FIFO operations. Provider/dispatch validation remains separate.

IMG_9879 showed seven such outer sample calls across five overlapping retained return windows, out of267 sample counts. This suggests a modest targeted reduction; it does not establish elapsed-time savings or a WLAN fix. The current caller table keeps32stable sites, explicit OTHER, the latest five consumed-final buffers, pending/saturation flags, and independent native counts. Counts across records overlap. The per-file source map belongs to this image revision; line numbers change when source changes.

Verification must exercise actual Owner flush calls with actual Adapter/Session/FIFO, both queue branches, live-fault revocation/quarantine, unwind, scheduling failure, backpressure/retry, closed clients and invalid route/handle checks. On/off transcripts preserve protocol bytes/results and all physical FIFO/grant checks; the only allowed removed I/O is the complete redundant checked sample at the owner queue boundary. Fresh mutants restore the duplicate or bypass the surviving queue gate. Parent observer tests are explicitly inherited with rehashed provenance, rather than claimed as current reruns. Actual native stack retains the262144-byte minimum; packet304capability, SDK/actual8NC archive, committed clean-root byte identity and independent sealed-input checks remain delivery gates.

The dictionary/retention/saturation limits and unknown timing coverage remain those documented in [the caller capture](sunfish-return-sample-callers.md). The journal-only compile-size assertion remains a deferred minor; actual native stack is independently audited. A new handset boot is needed to measure timing. WLAN requests and WLFW remain unproven until then.

Manual cold temporary boot, once verification is complete:

```sh
"$HOME/Library/Android/sdk/platform-tools/fastboot" -s 02281FQC200058 boot \
  /Volumes/untitled/sel4-personal-os/.cache/sunfish-native-wifi/private/native-tftp-queue-one-gate-v1/fastboot.img
```

Send the settled **TFTP QUEUE ONE GATE** panel. The build performs no device commands.
