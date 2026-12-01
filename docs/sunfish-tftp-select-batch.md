# TFTP request selection batch

The `native-tftp-select-batch-v1` image displays **TFTP SELECT BATCH**, retaining the existing return-sample caller panel. It inherits the verified one-gate reply queue change. IMG_9880 showed20samples at the datagram lookup API across selected overlapping return intervals. Those include both selection and dispatch; they are not20distinct packets or an exclusive time budget.

Selection previously fresh-validated transport separately for each held request while comparing its copied route with busy retained replies. The child takes one fresh gate for each nonempty selection scan, then checks each visited opaque handle through the unchanged Session lookup. It returns the same first ready handle and stops there. Foreign/retired tokens and error precedence remain checked. Empty owner scans retain zero transport observations; a direct selector API invocation still validates. No packet data, cached validation or device authority is returned.

This extends the existing [peer metadata batching](sunfish-tftp-peer-metadata.md) scope. The owner still revalidates after selection, then preserves its observation-clock boundary and fresh datagram-borrow gate before invoking the server or firmware provider. Every receive, checked write/readback, grant advertisement/ACK, QRTR credit, client-close cleanup, retry and capacity boundary remains. No gate result spans a callback, FIFO operation or another work-loop turn.

Local Linux reference revision77cb8f24c2381a8abb7272d7bbdec548d6426a8a, `drivers/rpmsg/qcom_glink_native.c` and `net/qrtr/af_qrtr.c`, was read from pinned Git blobs because the checkout is sparse. GLINK copies payload into an intent before delivering it; QRTR dequeues an skb and copies its content to the receiver. This provides context for copied-packet ownership. It does not establish the safety of the native optimization: that argument uses the explicit Session-owned copy, serialized callback-free scope, unchanged downstream gates and actual replays. Existing Linux/Android receipt/grant ownership notes remain applicable; no new protocol rule or timeout assumption is introduced.

Actual Adapter cases exercise bounded scans, zero/one/four handles, holes/duplicates, full-address busy equality, first-ready/error precedence, foreign and retired handles, generation/fault/revocation/unwind quarantine, unchanged bytes and fresh validation. Actual Owner ordinary and exact0x3ff8TX/RX boundary replays put a busy peer first, dispatch the later request and complete its OACK while retaining the busy reply and one held request. The replay drains and acknowledges frames emitted by acknowledgements too, including final QRTR credits, until both cursor pairs are empty. It retains the exact original busy handle. Complete raw packets, results, I/O, cursors and ownership compare on/off; only one complete fresh-sample block may be removed. The comparison retains all possible equivalent removal positions rather than claiming an unobserved unique position. It parses exact harness counts and rejects optimized Python before comparison so acceptance assertions cannot be disabled.

Full current host suites, unchanged queue/pool/retry/close/grant/credit wire replays, exact parent-source reversal, physical dense/sparse two-buffer rendering, functional mutants, unchanged262144minimum selected-stack headroom, packed304capability checks, SDK/actual8NC archive, one fresh review, committed clean-root byte identity and independent source/artifact rehash gate delivery. Inherited negative evidence is labeled and normalized to its exact original sources; it is not described as freshly rerun. The metadata compile-bound and source-map convenience limitations noted in the parent remain; actual native stack and full source hashes are independently verified.

This is a targeted work reduction. It does not predict handset timing or establish WLAN startup; WLAN requests and WLFW were still zero in IMG_9880. Return count windows can overlap and partial/OTHER/saturation limits remain explicit.

When verification is complete, manually cold temporary-boot:

```sh
"$HOME/Library/Android/sdk/platform-tools/fastboot" -s 02281FQC200058 boot \
  /Volumes/untitled/sel4-personal-os/.cache/sunfish-native-wifi/private/native-tftp-select-batch-v1/fastboot.img
```

Send the settled **TFTP SELECT BATCH** panel. The build performs no Pixel commands.
