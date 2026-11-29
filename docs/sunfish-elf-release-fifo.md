# ELF release FIFO diagnostic

This image follows IMG_9846 (ELF ADMISSION POOL). That boot established an actual full transmit pool, not a broken first-free retry: six published packets awaited real GLINK receipts, two were unsent, and the first observed retirement opened slot 1. The opening slot metadata was a 52-byte TFTP ERROR from local port 0x5003 to modem port 0x22. ELF admission followed that retirement. Peer ports change roles between boots, so that metadata alone cannot identify the original startup request.

The earlier single EFS FIFO observer selected the second EFS reply when overlap was enabled. The first reply's lifecycle timestamps survived, but its independent modem-tail and receipt-visibility window did not. This image retains both EFS windows and the full opaque QRTR reservations present in the first full-pool snapshot. First retirement copies its opening slot's exact reservation. The diagnostic lookup requires one equal reservation in the retained startup reads; missing or ambiguous matches remain unknown. Displayed sequence numbers are evidence for reading the panel, not the equality rule: owner, generation, destination, sequence and confirmation all participate in token equality.

The **ELF RELEASE FIFO** panel shows both EFS lifecycles, buffer intents, modem-tail crossings, receipt visibility bounds, bytes ahead of each receipt, close visibility, history eviction, and the request associated with the slot-opening reservation. READIDX is zero based: 2 is first EFS, 3 second EFS. Other indices identify other retained startup requests. FFFFFFFF means absent/unknown, not zero delay. No exact EFS match is inferred from a port or intent alone. The window's BASE is the first EFS publication clock for the new first watcher; the inherited second watcher retains its existing arm clock. Receipt visibility bounds become available only after a matching real completion is processed. History eviction can leave bounds unknown.

Both windows consume the same already-validated cursor deltas. One optional CPU-clock bracket replaces the old second-only sample bracket; it now remains active while either EFS reply is pending. This extends clock sampling while the first EFS reply is outstanding and adds bounded capture storage. It adds no shared-memory read, status observation, cursor validation, writer turn, capability, server response, retirement authority or scheduling policy. Existing FIFO checks, grant advertisement-before-ACK ordering, QRTR credits, uncertain-publication handling and close fences remain in force. A clock callback is still observational overhead; this image is not claimed to have zero timing effect.

Offline verification exercises both actual EFS completion orders, the same peer/response route, an unrelated reply's receipt, close before matching receipts, uncertain publication, foreign opaque owners with equal displayed sequence/route, missing/ambiguous matches, preservation of the opening token through a later refill, and reset. Ancestor fault, retry, credit, ordering and transport suites remain in the regression run. Functional removal controls must compile and then fail the intended assertion. The renderer is checked against the actual 1080-pixel width and both framebuffers, including absence and foreign-token cases.

The target stack check covers the selected nested runtime handoff frames within the configured 5 MiB stack. It is not a whole-program worst-case proof; indirect descendants and TLS are outside its scope. The private image manifest records the measured result, source revision, payload hashes, capability audit, SDK/CapDL reproduction and test results. Firmware and device inputs stay private.

The next cold boot asks one specific question: did the exact EFS reservation opening the ELF slot wait for the modem to consume the reply, for RX_DONE to appear, or for native receive processing after it appeared? Both EFS histories remain visible whichever one frees first. If another reservation opens the pool, the panel reports that instead. This is not a Wi-Fi completion claim: an older boot (IMG_9797) already completed both EFS replies before close without WLAN requests or WLFW. See [the prior evidence review](sunfish-first-release-fifo-review-IMG_9846.md).

Boot temporarily, from a cold bootloader, only after the private manifest says verification_complete. The host must not run device commands automatically:

```sh
"$HOME/Library/Android/sdk/platform-tools/fastboot" -s 02281FQC200058 boot \
 /Volumes/untitled/sel4-personal-os/.cache/sunfish-native-wifi/private/native-elf-release-fifo-v1/fastboot.img
```

Wait at least one minute and photograph the settled ELF RELEASE FIFO panel. No additional Pixel capture is required before this boot.
