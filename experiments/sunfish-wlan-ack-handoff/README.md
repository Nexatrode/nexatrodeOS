# WLAN ACK handoff

Parent is the IMG_0427 dispatch-gap build. ACK 112 waited about 26 ms to start the following router call and another 100 ms for it to return. That was a single sample. This trial tests whether the handler can run before that interval. It does not identify the exact mix of operations inside the 100 ms.

Use prepare.py once from the workspace root with the private parent present. The v1 scratch replay used an undersized host output buffer and was never released. The v2 candidate uses the server's required capacity. Run its tests.sh, finish-build.py with the release on PYTHONPATH, and check.py here for the additional path and timing checks. Do not ship private inputs or captures.

The runtime checks whether there were no held requests just before a normal nested DATA writer turn. After that turn it offers one additional service step only for a single expected DATA ACK with the matching live transfer endpoint, an empty validated receive snapshot, no unfinished transmission to that peer and no retained software reply or pending close. Normal service still selects and validates the packet. It can retain the response on backpressure. No additional writer call, IRQ acknowledgement or recursive dispatch is made by this handoff. An arrival after the snapshot remains subject to normal transport processing.

Read the settled panel in hexadecimal.

- ACK TRY BUSY MISS RX RUN QUEUE counts eligible router entries, owner or unfinished-send vetoes, mismatch vetoes, receive-backlog vetoes, service calls and responses queued by that service call. A final ACK need not queue another response.
- N SUM HEADACK APPLY NEXT MAX TICKS covers matched adjacent first DATA publications, with 19,200 ticks per millisecond. Divide each of the four sums by N and 19,200 for average total time, publication to observed ACK, ACK to application, and application to following publication. MAX is the longest sampled interval. Exclude zero counts and saturated sums. These are samples, not a complete byte count.
- Compare block progress against 112, 118 and 113. Check the failure text, IPA, final ACK and live WLFW independently. A hardware run is still needed to measure the change.
