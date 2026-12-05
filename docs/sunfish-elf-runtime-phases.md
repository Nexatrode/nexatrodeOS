# ELF runtime phases

IMG9950 (FAST STORAGE SERVICE IO) confirms the scope ran twice: eligible2/open2/already0/errors0. ELF RX00F38CF2/queue00F4B84A/pub00FA1760/done0110357A; modem read00FA2E53, last absent010452C0, first visible010499C8, Core010FF079. RX→queue76.632ms, queue→pub352.022ms, pub→read5.875ms, read→visible682.869ms, visible→Core743.089ms, Core→Owner17.665ms; pub→Owner1449.498ms. Coarse I/O136216/136415/45150/317161us, calls76/76/24/149; these are enabled intervals, not exclusive CPU time. Sixteen RX records/no omissions; matching intent6 last. This boot's120-byte prefix is DEL_CLIENT(node0,port0x23) plus six reusable returns before matching intent6. Equal byte counts in older boots do not identify packets. ELF/IPA complete, IPA flags1F, no pending message; WLAN/WLFW zero.

The new leaf sunfish-elf-runtime-phases adds a fixed ledger around the ordinary outer router dispatch and existing scoped service wrapper. It clips both intervals to the exact frozen first ELF publication/completion window, including publication/completion inside a call. Nested dispatch inside service belongs to service only. Clock regression (including empty samples), overlap, changed publication, lost established windows, counter overflow, retroactive completion before a prior pending sample or completion later than its sample invalidate diagnostics; protocol calls/results are unchanged. Ledger freezes at completion. Until a valid completion, total/gap durations are FFFFFFFF.

Panel ELF RUNTIME PHASES retains the existing dense receipt/I/O/RX/TX projection, replaces row5's TX count summary with OUTER ROUTER SERVICE GAP TOTAL / N BAD. First numeric lane: router/service/gap/total microseconds; second: router calls/service calls/invalid flag. Row4 retains service eligibility/open/already/error counters. Gap includes code outside these intervals, callback scheduling, measurement overhead and any uninstrumented work. It is not an exclusive CPU or sleep measurement. Per-record traces remain collected; because the TX summary is replaced, do not assume no TX omissions. No grant/FIFO/credit checks or dispatch policy changed. This is an attribution image, not a WiFi connection test.

After successful native, stack, full offline, payload/SDK/CapDL/capability, clean committed byteidentity and independent seal verification, manually temporarily boot from cold fastboot:

```sh
"$HOME/Library/Android/sdk/platform-tools/fastboot" -s 02281FQC200058 boot \
  "/Volumes/untitled/sel4-personal-os/.cache/sunfish-native-wifi/private/native-elf-runtime-phases-v1/fastboot.img"
```

Send the full settled ELF RUNTIME PHASES panel. No device command has been run during preparation.

Final review corrections bind the full native ELF, system, whole loader, CapDL and report to the successful SDK reproduction, require sixteen complete parent-identical streams bound to the live host binary, include the surviving full trace getter in the selected stack paths, preserve feature-off layout, and record router samples before unchanged fault exits. Actual stale-title, loaded-rodata-only, missing/stale parity and clock/evidence regression controls exercise those guards. Terminal full-trace getter overhead and a dedicated independent row5-count glyph decoder are deferred; the existing recording fixture and both-framebuffer equality remain checked. The private review report and resolution preserve the full rulings.
