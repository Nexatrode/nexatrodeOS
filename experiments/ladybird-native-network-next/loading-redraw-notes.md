# Loading-state redraw experiment

`LADYBIRD_LOADING_PARTIAL=1` builds an isolated candidate that repaints the
address and status areas while a new HTTPS page loads. It falls back to a full
render if there is no saved frame, the document capture changed, or the scroll
position changed. This is an experiment and is not enabled in the normal build.
It still presents and hashes the complete framebuffer; it does not demonstrate
partial GPU transfers.

In disposable, diskless UTM, a delayed response allowed a scanout comparison:
the previous page's sampled viewport remained unchanged while the status area
changed. The complete runtime smoke suite passed, including ten consecutive
1,500-node pages, oversized-page recovery, HTTPS and cookie checks. The matching
37-navigation workload measured a median navigation preparation time of
36.509 ms before and 6.605 ms with the candidate, and p95 of 135.647 ms and
11.750 ms respectively. These were separate runs; host scheduling may differ.
The measurement ends when the loading frame is presented, before the HTTPS
request, and is not an end-to-end page load or tap latency measurement. The
normal workload used the partial path for all 37 navigations.

A separate disposable UTM run used test-build-only fault injection to trigger
each fallback condition: absent frame, changed document capture, and changed
scroll position. Each produced a full redraw, retained the sampled page pixels,
updated the loading status, and completed navigation. The larger-page and HTTPS
smoke checks also passed. These synthetic cases do not establish that all ways
the frame can become stale are covered; the optimization remains experimental.
