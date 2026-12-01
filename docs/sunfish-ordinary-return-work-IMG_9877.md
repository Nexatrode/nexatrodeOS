# IMG_9877: ordinary return work counted across unprofiled intervals

Settled **ORDINARY RETURN WORK**, associated with source3c2bbc49 / imageSHAfd10bf5353a543895741c87e0c427357d3d4f6e3a76f59826569004e9cdcca5d by requested command/title. No image hash was read from the handset. Private HEIC/JPEG/transcription live separately under `device-result/`; all167sealed profile artifacts remain immutable.

Error0. Poll195hex=405; copies/tailsFC=252; omissionsF0=240; idle99=153. Copies+idle=polls. Matched returns61=97; unmatched15=21 is a retained-journal matching limitation, not proof of missing buffers. Pending, early, deferred, tail mismatches and invalidated IDs are0. All five retained final DATA buffers have successful matched command6 returns; none remains waiting. The four first retained packets are GLINK intent advertisements; the final eight include TFTP QRTR DATA, decoded DEL_CLIENT for ports54/56hex and reusable remote completions. These headers do not identify the TFTP filenames or exact opcodes.

The independent counter works on hardware: valid covered-time phases12/12/0, valid all-call phases12/12/5. Return microseconds remain unknown; return operation counts are known. The five intervals (status/cursor/read/control) are:

| Physical ordinal | Native call counts | Sum |
| --- | --- | --- |
| F5 |31/31/6/59|127|
| F7 |18/18/2/34|72|
| F8 |97/97/21/169|384|
| F9 |79/79/17/147|322|
| FB |18/18/2/34|72|

Aggregate243/243/48/443=977calls covers five potentially overlapping intervals. It is not977unique boot operations and cannot be converted to elapsed time from earlier averages. The isolated actual Adapter replay returns a buffer with4/4/1/12calls,21total; this model is not the full runtime caller schedule. The hardware intervals contain considerably more work. Equal status/cursor totals are consistent with repeated checked FIFO samples, but counts alone cannot distinguish the callers, empty polls, writes, receive work or visibility probes. Normal-operation decompositions can fit the counts; wrap/probe behavior and missing event ordering make such fits hypotheses rather than a reconstructed trace.

TX4 receive→queue128.244ms, queue→publication261.090ms. ELF receive→queue73.348ms, queue→publication about1048ms. This boot publishes TX4 sooner than9876, but the image is observation-only and different interleavings are not proof of a speed fix. The target pair is present and inherited extra-turn attempts are0.

IPA complete1/flags1F, registration1, driver1, publications4, accepted responses1 and no pending message. ELF completed1; live services25hex=37. **WLAN requests0, WLFW0, PD7FFFFFFF: no new WLAN milestone.**

Next offline diagnostic: reuse the existing `SampleSite::caller`/track-caller path to count which call sites invoke `Ring::sample` during exact successful-tail→matching-return windows, regardless of profiling. Record bounded stable source-site IDs and per-record counts, explicit omitted/overflow/saturation and pending/completed status; retain native all-call counts as a cross-check. No validation, clocks, device operations, writer turns, grant order or credits need change. A source-site histogram can identify a specific optimization target without guessing from977calls or repeating the same count-only probe.
