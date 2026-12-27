# Sunfish native Wi-Fi roadmap

The goal is to connect the Pixel 4a from native NexatrodeOS, obtain a lease, exchange traffic in both directions and reconnect after a disconnect or cold start. Linux is the reference. Keep the existing OS intact with temporary fastboot boots, RAM-backed modem storage and private firmware inputs.

## Evidence through IMG_0433

- The [Linux comparison](sunfish-ath10k-port-plan.md) demonstrated scanning, WPA2, DHCP and bidirectional traffic on this phone. The paired Linux credit and locator delay tests reached WLAN and WLFW even with a credit delayed about 1.1 seconds or three replies shifted by up to 2.5 seconds. Those delays alone do not explain the native failures. They do not rule out cumulative transfer deadlines.
- [Early native evidence](sunfish-wifi-progress-and-rx-capacity.md) includes successful IPA startup, intermittent missing firmware requests and a separate receive-slot exhaustion failure. Keep these outcomes distinct from a mid-transfer modem timeout.
- [Host transfer replay](../experiments/sunfish-wlan-startup-quiet/burst_cases.rs) models 3,751,004 bytes in 924 blocks at a negotiated 4,060 bytes. The hardware still has to sustain that rate and finish the exchange.
- Native reached roughly 10 blocks in the earlier CAP SITE report. IMG_0423, IMG_0424 and IMG_0427 reached ACKs 112, 118 and 113 respectively before the WLAN process grace timer expired. The last three results look like a plateau. IPA completed in IMG_0427 and no live WLFW port appeared.
- Baseline [dispatch-gap recipe](../experiments/sunfish-wlan-ack-dispatch-gap/prepare.py) produced the private release under .wifi/releases/native-wlan-ack-dispatch-gap-v1 with image SHA-256 498081d7b2faed55924ee9c72480bbf01743b0c1c51e52aede8f1fac7daafa74. Preserve its build inputs, source snapshot and verification results. Review and checkpoint the necessary recipe chain separately from unrelated work. Confirm it reproduces from documented inputs before retiring snapshots.
- The [bounded ACK handoff](../experiments/sunfish-wlan-ack-handoff/README.md) reached ACK 128 in IMG_0433. All 39 early turns queued replies. Across 127 matched intervals, DATA publication to observed ACK averaged 121.63 ms, ACK observation to application 102.89 ms and application to the next publication 81.16 ms. The grace timer still expired. One higher block count does not establish a repeatable speedup.
- The [stage costs profile](../experiments/sunfish-wlan-stage-costs/README.md) measures validation, checked I/O and polling within those three intervals. A settled hardware result is still needed. Check sample integrity first, then identify the largest reducible component across all stages. Keep FIFO checks, grant order and credit accounting intact.

## 1. Get sustained firmware throughput

IMG_0427 block 112 at 19.2 MHz took 157.79 ms from ACK receive to application. The dispatch holding it returned in about 1.3 microseconds. About 26.03 ms passed before the next dispatch, which then took 100.44 ms. This is one sample. It does not establish a typical cost or identify the work inside the call.

1. Extend the actual owner/router replay in source/tests/pixel_mpss_runtime_irq_test.rs. Start with a held ACK from nested DATA service, then run the following outer dispatch with empty, mixed and full receive queues, pending grants, credit returns, duplicate ACKs, close and reset. Account for each receive, checked writer, validation, notification and continuation. Confirm whether the optional grant dispatch runs. Use target counters for elapsed time and host tests for ordering.
2. Compare normal scheduling with one bounded handoff for an already accepted, still-valid ACK. Check the same session, endpoint, block and generation. Preserve close and reset handling, FIFO validation, grant advertisement before ACK, credit ownership, interrupt rearming and fairness. Fall back to ordinary scheduling on uncertainty. Reject any variant that loses work, sends stale or duplicate DATA, starves control traffic or leaks buffers.
3. Collect aggregate per-block times from DATA to next DATA, ACK arrival to application, and application to publication. Track unique bytes, retries, worst stalls, and elapsed time from the actual grace timer start if observable. Use a bounded in-memory summary with a settled display. Compare the same boot configuration with and without the change.
4. Measure the usable time budget before predicting success. Required average time per remaining block is remaining safe transfer time divided by remaining blocks. Estimate it from successful progress and observed timeout bounds, allowing startup and finalization margin. At the same window as the 118-block run, 924 blocks would require roughly 7.8 times the average progress. If eliminating all ACK scheduling delay still misses the budget, measure checked I/O and DATA publication costs across the whole transfer. Avoid further single-marker images unless they discriminate between fixes.

Advance when the full file is accounted for, the final ACK is accepted, credits retire normally and the modem stays alive. If a boot never requests firmware, classify it separately and compare startup order and receive capacity against a successful request boot.

## 2. Establish live WLAN firmware

Compare the final transfer, subsequent requests and service announcements with the saved Linux sequence. Verify WLFW appears on the expected endpoint and responds to the native client. If the file finishes without WLFW, compare negotiated options, final bytes, close, board data requests and modem diagnostics before changing timing again. Validate the device-specific board data, memory requests, configuration and firmware-ready indications in the observed order.

## 3. Bring up the radio and scan

Audit which host-tested components are wired into the booted image. Follow the pinned Linux ath10k SNOC profile and [WMI and Copy Engine notes](sunfish-wmi-ce-integration.md). Establish one authoritative ring and credit owner. Verify power, DMA mappings, interrupt delivery, command completions and incoming events on hardware. Bring up HTC, WMI and the HTT data path in reference order. Require a completed scan that returns a known nearby network and a repeat scan without leaked resources.

## 4. Connect and exchange traffic

Use an authorized WPA2 test network. Confirm association, key installation and protected transmit and receive. Keep credentials and key material out of panels and logs. Wire the native network interface through the OS network stack. Verify DHCP, gateway reachability, DNS, and sustained bidirectional transfers against a local peer. Test external connectivity separately to isolate upstream failures.

## 5. Make it repeatable

Repeat from at least three independent cold boots, disconnect and rejoin, recover from an unavailable access point, and test sustained traffic and suspend/resume. Replace experimental display paths with bounded diagnostics, repeat the tests on the integrated build, and document remaining limitations before considering persistent installation.

For each hardware candidate run focused and regression replays, verify the actual boot configuration, stack headroom, capability checks and independently reproduced package, then record the image hash and the expected decision. Only request another cold boot when a result will change the next action.
