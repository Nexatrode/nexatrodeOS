# IMG_9878 / IMG_9879 — return sample callers

Image: `native-return-sample-callers-v1`, source `78625af2313faafdc065474b6cefb5132ef8f76a`, fastboot SHA-256 `3bc1eb3224dcc54fa0d5c173adc991c5fdddfe117238254a2dd4128e9002f7c0`. The delivered image hash was rechecked. Original HEICs, inspection JPEGs and the checked settled transcription are retained in the profile's `device-result/` subdirectory, outside its sealed top-level artifact set.

IMG_9878 is earlier startup: 66 copies, two live servers, no IPA/ELF completion yet. IMG_9879 shows the later outcome: error zero, IPA complete, ELF complete, 37 live servers, WLAN requests zero and WLFW servers zero. IPA flags `1F`, registration1, driver1, publications4, responses1, pending `FFFFFFFF`. The earlier photo does not establish a stall.

The settled journal shows 262 copies/tails, 250 evictions, 102 matched returns and19 unmatched returns. Eviction/matching limits prevent interpreting unmatched returns as lost buffers. All five selected final buffers have flags `0F` and a successful return; no pending or saturated selected windows, no invalidated identities. The 32-site dictionary is full. Five selected sample attempts fall in OTHER, one per record; this is explicit attribution loss, not an unknown native count.

All following numbers are decimal unless prefixed `0x`.

| Selected ordinal | Intent | QRTR type, source→destination metadata | Return command | Status | Cursor | Read | Control | Samples | OTHER |
|---|---|---|---|---:|---:|---:|---:|---:|---:|
|255|0x75|1,0x55→0x5000|6|58|58|11|98|58|1|
|257|0x76|6,0→0x55|14|33|33|7|69|33|1|
|259|0x77|1,0x57→0x5000|6|88|88|17|148|88|1|
|260|0x78|1,0x57→0x5000|6|70|70|13|126|70|1|
|262|0x79|6,0→0x57|14|18|18|2|34|18|1|

Thus the independent native status count equals the sample-attempt count for every selected record: 267 each across the five windows. Mapped bins account for262 and OTHER for5. Independent native totals are267status/267cursor/50read/475control=1059 I/O attempts. These intervals overlap and must not be treated as an exclusive boot budget. Return timing coverage is zero, so these are counts, not elapsed-time attribution. QRTR headers do not establish filenames or TFTP opcodes.

Every nonzero file hash resolved uniquely against the delivered image's source map and current source hash. Caller line numbers refer to that exact revision:

| Category | Selected sample counts | Relevant source callers |
|---|---:|---|
|Writer entry and checked write stages|92|`qcom_glink_fifo.rs:4453` (26), `:2310`, `:2331`, `:2370` (22 each)|
|Receive peek/copy/consume stages|46|`qcom_glink_fifo.rs:2144` (22), `:2223`, `:2228`, `:2243` (8 each)|
|TFTP peer metadata snapshot|22|`qcom_glink_fifo.rs:3350`|
|TFTP lookup, finish, reply queue and owner dispatch|42|`qcom_glink_fifo.rs:3457` (20), `:3465` (4), `:2982` (7), `qcom_modem_owner.rs:2924` (4), `:2825` (7)|
|Owner work entry|12|`qcom_modem_owner.rs:3790`|
|IPA service polling|24|`sunfish_ipa_linux_qmi_owner.rs:314` and `sunfish_ipa_linux_qmi_fifo.rs:54` (12 each)|
|Service lookup and RMTFS setup|24|`qcom_modem_owner.rs:2240` and `sunfish_linux_rmtfs_owner.rs:31` (12 each)|
|Dictionary overflow/unknown|5|Explicit OTHER; exact callers unavailable|

The source request lookup at `qcom_glink_fifo.rs:3441` has zero selected samples. The counts identify repeated full checked samples at actual owner, bookkeeping, queue and FIFO boundaries. They do not show that those checks are redundant, that one category dominates elapsed time, or that any hardware validation can be removed.

Transaction4 RX/queue/publication/completion stamps are `013FDE7E 01433344 0145D922 01735851`; RX→queue approximately218.3ms, queue→publication173.5ms. ELF stamps are `01477D85 01489DA5 015A1582 0176C5BB`; RX→queue approximately73.8ms, queue→publication1.145s. Printed delta conversion can differ by one microsecond from subtracting separately converted stamps. This observation-only boot does not demonstrate a speed improvement over IMG_9877.

Next offline work: inspect the owner/service bookkeeping and lookup/queue groups for repeated work within one callback-free turn. Any batching proposal needs an actual replay of faults, generation changes, close handling, FIFO observations and grant/credit ordering. Preserve fresh validation at physical FIFO boundaries. This capture supplies concrete caller identities for that investigation; it is not another unidentified aggregate count.

No additional Pixel command is needed for this analysis. No new image has been built from these results yet, and no WLAN startup milestone is claimed.
