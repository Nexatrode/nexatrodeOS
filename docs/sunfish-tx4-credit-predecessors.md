# TX4 credit predecessors

IMG9980 captured12 post-burst calls with4 omitted. Retained ordinals2A/2C show ordinary-priority gate6 and a normally ready QRTR credit while TX4 had raw/ready remote11 and its own receive return was complete. Grant/receive-return traffic also committed. A later RESUME from5000 to21 preceded exact TX4. TX4 queued→published2502707us; ELF admission2607910us, queued→published321245us. IPA/ELF completed; WLAN requests and WLFW servers0. The omitted callbacks and their identities remain unknown.

The saved Linux QRTR source (`.cache/sunfish-native-wifi/private/ipa-linux-qmi-link/reference/net/qrtr/af_qrtr.c`, `qrtr_tx_resume`/`qrtr_tx_wait`) confirms that RESUME_TX releases a destination flow at its watermark. It is separate from GLINK RX_DONE buffer ownership. Dropping a ready credit could stall the peer; this evidence supports identifying its flow before changing priority. Its source hash is archived with IMG9980.

This image observes the first normally ready credit before each existing exact post-burst callback: slot, ready-credit count, full route addresses, length/sent and remote ID. It separately retains the QRTR triplet of an actual unique committed TX header. A candidate is not a chosen packet; normal maintenance may change the candidate. There are no new transport turns, loans, resets, reservations, IO or clocks. Existing FIFO checks, grant advertisement→ACK order, credit rules, fault/quarantine and ownership remain.

Title **TX4 CREDIT PREDECESSORS**. Eight first4/latest4 rows read US FROM STATE CREDIT SRC DST REMOTE LEN SENT WIRE. CREDIT packs ready count high16/slot low16. SRC/DST are full32bit ports. LEN/SENT use4hex; values aboveFFFF showFFFF. WIRE packs the actual unique header command high16 and QRTR kind low16; missing/ambiguous/unparsed/error/unwind or kind overflow showsFFFFFFFF. It does not assert the candidate was selected. Row5 packs candidate source node high16/destination node low16; either node aboveFFFF showsFFFFFFFF. Full node values remain captured. No candidate means all unavailable fields, not empty wire work. STATE and work ordinals retain the parent meaning; parent priority/grant counters are retained internally. Forty-header journal, timings and IPA/ELF/WLAN outcome stay visible.

Immediate sealed parent0129c040/native-tx4-post-burst-gates-v1 remains untouched. Leaf off restores it exactly. Real confirmed-query credits, normal/guarded arbitration, scope/reset, no-clock, ambiguous/error/unwind joins, full-width rendering, receipts through idle, complete enabled/off wire+IO, inherited compiled negatives and native selected-stack/codegen/SDK/8NC/304capability/package checks are required. Selected stack excludes TLS/indirect/unlisted descendants. CPU observation can affect timing; no speedup or WiFi readiness claimed.

After full offline verification, manually temporarily boot from cold fastboot:

```sh
"$HOME/Library/Android/sdk/platform-tools/fastboot" -s 02281FQC200058 boot \
  "/Volumes/untitled/sel4-personal-os/.cache/sunfish-native-wifi/private/native-tx4-credit-predecessors-v1/fastboot.img"
```

Send the settled TX4 CREDIT PREDECESSORS panel. Preparation performs no device commands. Preserve prior images/workspaces.
