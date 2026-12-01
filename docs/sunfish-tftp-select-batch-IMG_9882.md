# IMG_9882 — TFTP selection batch

Settled **TFTP SELECT BATCH**, delivered revision `87094fd961ea92ed4c269c784380763ca4171bd2`, image SHA-256 `7bbf431ac02e232f77bda2382f668ebc5698fc555472c3d935696ac54798c816`. All139sealed top-level artifacts were rehashed unchanged. The original photo, inspection JPEG and checked transcription are saved under `native-tftp-select-batch-v1/device-result/`. The immutable delivery manifest still records the pre-delivery verification state; this note records the subsequent manual boot.

Runtime error0; IPA complete1; ELF complete1; live servers0x25=37; PD query7FFFFFFF; WLAN requests0; WLFW servers0. IPA flags1F, registration1, driver1, publications4, responses1, pendingFFFFFFFF. There is no new WLAN milestone.

The new selector's source ID3178C6C1,line5 resolves uniquely to `qcom_fifo_tftp_select.rs`: four sample attempts across the selected intervals, columns1/0/2/1/0. Both downstream dispatch gates remain visible: Owner line2940 and datagram lookup line3465 each have four attempts. The traced reply queue gate at FIFO line2982 has six. This confirms execution of the intended path and its retained downstream boundaries. It does not measure how many checks were saved across the whole boot or prove a latency improvement.

Selected ordinals0xFE/0x100/0x101/0x102/0x104 all returned, commands6/6/6/6/14, flags0F. Five eligible records are selected, with no pending, saturation or invalidation. Sample counts30/18/94/77/18 total237. Independent status/cursor/read/control counts237/237/48/437 total959attempts across these overlapping intervals. Catalog32is full:233selected attempts map to known callers and four are OTHER (columns0/1/1/1/1). Those four cannot be assigned an identity from this capture. The whole catalog has15OTHER events. Compared with IMG_9880, record identities, copy counts261versus246, and receive/control traffic differ; these are not controlled before/after samples.

Known sample categories, decimal:

|Category|Count|
|---|---:|
|Writer entry and checked-write stages|87|
|Receive peek/copy/consume stages|43|
|TFTP peer metadata snapshot|19|
|New bounded TFTP selection|4|
|Owner dispatch, datagram borrow and reply queue|14|
|Owner work entry|10|
|IPA service polling|20|
|Service lookup and RMTFS setup|36|
|OTHER|4|
|Total|237|

These are overlapping attempts, not an exclusive time budget. Return timing coverage remains zero. High counts do not establish which operation consumed the publication wait or justify dropping a physical check.

|Exchange|RX|Queue|Publication|Completion|
|---|---|---|---|---|
|Transaction4|013ED6EC|01422B54|0144D0C9|01714568|
|ELF|01467517|0147951B|01590A0E|01749793|

Transaction4 RX→queue218.216ms, queue→publication173.429ms, RX→completion3305.084ms. ELF RX→queue73.732ms, queue→publication1144.051ms, RX→completion3023.484ms. Separately converted stamp subtraction can differ from the displayed direct delta by1us.

Against IMG_9880, ELF queue→publication increased95.775ms (1048.276→1144.051), and RX→completion increased241.966ms (2781.518→3023.484). Transaction4 RX→completion increased243.524ms. This boot does not demonstrate overall acceleration; different traffic and selected intervals prevent attributing the entire difference to the selector change.

Next offline work should distinguish remaining scheduling/receive work from repeated host-owned metadata validation. Existing dispatch clock/provider boundaries and physical FIFO/grant/credit checks must remain intact. The counts alone cannot reconstruct the exact writer timeline or the four OTHER callers. This capture is sufficient for that next source/replay review; no additional Pixel command is needed now. No subsequent image has been built from this result.
