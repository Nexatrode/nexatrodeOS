# ELF TX4 IO Work

This profile follows IMG_9862 and separates two waits: transaction4 must publish before ELF admission, then accepted RX records precede ELF's genuine GLINK receipt. It changes observations and the selected display only. The bounded reserve, FIFO checks, grant advertisement before ACK, QRTR credit and genuine retirement remain the parent's policy.

The actual Core replay observes admission reasons `[1,1,0]`: two unpublished-predecessor failures, actual transaction4 publication, then successful bounded admission with the eight normal transmit records still owned. A representative DEL_CLIENT does not manufacture a registry receipt. Eight real older transmit completions precede ELF's real matching receipt. All remote IDs come from successful publication. The historical deleted client IDs were not on IMG_9862; representative clients in the replay do not identify that historical client.

The existing actual adapter replay verifies normal decoding, FIFO ordering and exact opaque receipt identity. The next capture retains the existing40-header TX4 queue-to-publication window and24-record accepted-RX journal, and adds8 committed-TX records inside the exact ELF publication-to-Core-receipt window. The latter keeps first2/latest6. Only writes whose complete normal checked writer returns success reach this hook, after the head store, barrier, cursor validation and notification. A failed operation may have taken effect; absence from this journal does not prove no physical write happened. The published ELF packet itself precedes arming and is excluded. The exact Core receipt freezes both journals; reset removes them.

No additional clock or device read was added. TX/RX timestamps label the latest successful validated cursor sample START, not instruction-level publication/decode times. Existing CPU-side cumulative outer IO durations and counts are copied. Snapshots include intervening attempts and checks; a committed header does not own the duration since the preceding header. Idle or blocked attempts can consume elapsed work without a committed packet. Counters that are unavailable, saturated or regressed display `FFFFFFFF`.

The expected title is **ELF TX4 IO WORK**. Row layout:

| Rows | Evidence |
|---|---|
|2|runtime error; TX4 RX/TX counts; stored headers; producer omissions; additional display omissions|
|3|TX4 receive,queue,publication,completion; control-window start/end|
|4|prearm IO elapsed; outer operation count; passes; arm; TX4 queue-to-publication|
|5|ELF receive,queue,publication,owner completion; receive-to-queue; queue-to-publication|
|6|ELF modem-tail observation; receipt absent/visible; bytes ahead; Core and Owner completion|
|7|RX total/omitted/finished; TX total/omitted; overflow bits RX0/TX1|
|9–14|24 TX4 headers: first8/latest16 of the retained40 when full; time, direction/channel/command,parameter,length,QRTR type/source port/destination port,QMI transaction16/message16|
|15–20|all24 retained RX headers: ordinal,sampleSTART,channel/command,parameter,actual length,QRTR type,DEL_CLIENT payload node/port|
|21–24|8 committed TX records, two mini-lines each: ordinal,sampleSTART,channel/command,parameter,actual length,QRTR type/source port/destination port,QMI transaction/message; then four cumulative IO durations and four operation counts since arm|
|25|four RX-end IO duration deltas; RX/TX byte totals (32-bit renderable only)|
|26|four RX-end operation count deltas; TX unparsed/clockless counts|
|27–28|historical IPA/PD/WLAN/WLFW/live services/ELF; current IPA flags and registration/driver/commit/response/pending state|

TX4 direction is bit31; channel is bits16–30 and command bits0–15. RX/TX journal command words omit direction because each section has one direction. The display deliberately has no rows claiming full chronology after omission. RX retains first4/latest20; TX4's producer retains first16/latest24. TX4 view omissions are additional to producer omissions. RX/TX cumulative evidence is diagnostic and never authorizes protocol actions.

IMG_9862 established a72-byte DEL_CLIENT and eight genuine8-byte returns in the136-byte prefix ahead of ELF receipt. It did not show the deleted client payload IDs or the outbound operations responsible for the522,228us cumulative TX scope. This image displays those IDs and outbound headers/counts, while exposing transaction4's actual publication rather than inferring it from the later successful ELF admission. It is not a demonstrated timing improvement or working-WLAN milestone.
