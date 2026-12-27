# Sunfish WLAN STAGE COSTS

Parent IMG_0433 recorded 127 matched intervals with 0x2C6DDD4F ticks at 19.2 MHz. The three stage totals were 0x11ADA864, 0x0EF44E82 and 0x0BCBE669, averaging 121.63, 102.89 and 81.16 ms. The 39 early turns queued 39 replies. ACK 128 was reached before the WLAN process grace timer expired.

## Offline review

In qcom_glink_fifo.rs a successful ordinary wide write samples before the store, again after TX readback, and after publishing the head. A sample includes status and cursor actions. Contiguous DATA requires both a write and readback. A ring wrap splits both. The notification and subsequent receive work fall after the recorded DATA head. The ACK observation happens in qcom_glink_qmi.rs during receive decoding, inside an owner poll. The ACK application marker follows the firmware handler in qcom_modem_owner.rs and can include preparation of the next payload. This timing cannot isolate modem latency by itself.

In sunfish_mpss_linux_transport_native.rs every profiled action enters the retained-memory gate. sunfish_smmu_native.rs with_glink_observed brackets the same shared memory action with the same pre/post retained_receive_domain_with calls and fault quarantine as with_glink. A status and cursor pair alone therefore traverses domain validation four times. The older ELF-only observer and IMG_0433 totals cannot establish the hardware cost split during WLAN. This release uses the existing clock and four observer boundaries. It leaves the service, FIFO, grants, credit and polling decisions unchanged. Timing and bookkeeping add overhead.

## Reading the panel

Only complete consecutive first DATA head intervals for the same ports are summed. HEAD spans publication to ACK observation, ACK spans observation to application, NEXT spans application to the following publication. Read all cells as hex. Each group has three rows.

1. Total ticks, checked operation count, validation ticks before and after, operation body ticks, cursor call count.
2. Body ticks for status, cursors, FIFO reads (RX and TX readback), FIFO writes and other control (including paired barrier/status), then operation count within receive polls. These five time bins sum to BODY. They include controller work and do not measure raw memory bandwidth.
3. Poll entries, idle returns, partial returns, wall ticks inside polling, validation ticks and body ticks inside polling. Poll time overlaps the preceding rows. A poll spanning ACK observation has its elapsed time split at that observation, with entry counted in HEAD.

Check PAIRS against N. DROP indicates a nonadjacent/incomplete sample. Treat nonzero BADIO, CLOCK, SAT or BADPOLL as incomplete measurements. Check each group's PRE + POST + BODY against its stage ticks, and all three stage tick totals against the previous summary row (N SUM HEADACK APPLY NEXT MAX). Divide tick totals by PAIRS and 19,200 for mean ms. Keep poll overlap separate. Large unaccounted time calls for checking scheduling and software outside the measured actions.

Run prepare.py once with the pinned private release available. Run replay.py to exercise the actual measurement source with synthetic timestamps including 924 blocks. Run tests.sh and finish-build.py from the workspace root for the private release and verify the resulting package before any temporary cold boot. No phone action is part of the scripts here.

Only v2 is a candidate for boot. The discarded v1 left measurement enabled between unrelated test transports. Version 2 requires explicit opt-in on the actual live transport and stops observation after the last firmware transfer closes. The native fixture exercises disabled, opted-in, active and stopped states and verifies unchanged memory, notification and lock state. Run check.py for the supplemental direct stack path audit.

## Main checkout

The integrated sources live under rust/src and tests. The earlier diagnostic snapshot is preserved in 414006ee. Historical source fingerprint tests belong with their matching snapshot. The prepare scripts document individual experiments against private parents. Do not apply their edits again to the integrated sources.

Run the following offline from the primary checkout on the original build host. The 924-block replay uses the checkout. The package step needs the locally verified stage-costs-v2 release, pinned toolchain, private firmware, SDK, verification scripts and reference captures. Git alone cannot recreate those private inputs. The checkpoint script exports staged Rust and test files, links local dependencies and refuses to overwrite an existing output directory. Use a clean index at the intended commit for reproduction.

```sh
set -eu
d=experiments/sunfish-wlan-stage-costs
python3 -B "$d/replay.py"
out=$(python3 -B "$d/checkpoint.py")
bash "$out/tests.sh"
PYTHONPATH="$out" python3 -B "$out/finish-build.py"
python3 -B "$d/check.py" "$out"
(cd "$out" && shasum -a 256 fastboot.img > fastboot.sha256 && shasum -a 256 -c fastboot.sha256)
```

The host suites and simulated ACK sequence do not establish a successful transfer on the Pixel. Record the actual firmware block count, timeout, WLFW and IPA status separately.
