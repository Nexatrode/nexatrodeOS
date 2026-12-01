# IMG_9880 — TFTP queue one gate

Delivered profile `native-tftp-queue-one-gate-v1`, revision `aff37b60b632d9e4d0977091f497e8362686374f`, image SHA-256 `1e719a0db2c4aaf5a5131e1d14032ab6227480e525c003e08309c4e4d87e3b62` rechecked. Original photo, inspection JPEG and checked transcription are in the profile's `device-result/` subdirectory. Its129sealed top-level artifacts remain untouched.

Settled outcome: runtime error0; IPA complete1; ELF exchange complete1; live servers0x25=37; WLAN requests0; WLFW servers0; PD query7FFFFFFF. IPA flags1F, registration1, driver1, publications4, responses1, pendingFFFFFFFF. This confirms no new WLAN startup milestone.

The selected final records are ordinals0xF0/0xF2/0xF3/0xF4/0xF6, with successful return commands6/14/6/6/14 and flags0F. None waits, saturates or is invalidated. There are six eligible retained final records, with five selected. Independent native status/cursor/read/control counts are219/219/40/395=873attempts across these overlapping intervals; their sample totals30/18/79/68/24 sum to219. Each selected sample resolves to a known caller: OTHER is zero in all five. The full32-site catalog has two OTHER events elsewhere in the boot, which do not hide attribution in these selected windows.

The removed Owner prequeue validation would appear at file1B6274B9, current line2830 (0xB0E). It is absent from the dictionary's selected counts, and the zero selected OTHER counts exclude hiding it as overflow. The surviving traced queue API validation at `qcom_glink_fifo.rs:2982` (file00EAB263,line0xBA6) records six selected samples. Thus the intended reduction is confirmed for these windows while the queue gate remains exercised. This does not establish an exact whole-boot count of saved checks.

Mapped selected sample categories, decimal:

|Category|Count|
|---|---:|
|Writer entry plus three checked-write stages|79|
|Receive peek/copy/consume stages|35|
|TFTP peer metadata snapshot|17|
|TFTP lookup/finish/queue and Owner dispatch|34|
|Owner work entry|10|
|IPA service polling|20|
|Service lookup and RMTFS setup|20|
|MCFG close commit live sample|4|
|OTHER|0|
|Total|219|

These are attempts, not exclusive timing. Return timing coverage remains zero. Counts cannot show which category dominates elapsed time or authorize dropping checks. The selected peers/records and boot traffic differ from IMG_9879, so its267samples/1059I/O attempts are not a controlled before/after comparison.

|Exchange|RX|Queue|Publication|Completion|
|---|---|---|---|---|
|Transaction4|013F92F8|0142E285|01458461|016E4A30|
|ELF|0147264A|01484499|0158436D|01719798|

From the separately converted stamps, transaction4 RX→queue216.973ms, queue→publication172.508ms, RX→completion3061.560ms. ELF RX→queue73.295ms, queue→publication1048.276ms, RX→completion2781.518ms. Printed direct deltas may differ by1us from separate stamp subtraction.

Compared with IMG_9879, ELF queue→publication is shorter by96.521ms (1144.797→1048.276), and RX→completion by317.160ms (3098.678→2781.518). Transaction4 RX→completion is shorter by311.963ms. Those are observed differences between two boots; the different arrival/record sets prevent attributing the entire change to this optimization.

Progress: one specific duplicate validation was removed and its surviving boundary is visible. Startup exchanges still finish. The hardware has not yet exposed the first WLAN firmware request or WLFW service, so working Wi-Fi cannot be described as imminent from this result. Next offline work is to examine remaining service/metadata and dispatch validation work for similarly bounded safe consolidation, preserving callback boundaries, FIFO checks, grant/credit order and fault handling. No additional Pixel command is needed to analyze this capture, and no next image has been built from it yet.
