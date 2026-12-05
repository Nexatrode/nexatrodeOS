# ELF queue and phases

IMG9951 validly measured471.562ms from publication to Owner completion: router436.271ms (92.52%), service35.269ms, residual22us;2router/1service intervals and no invalid samples. Receipt was already visible at the first postpublication sample,5.745ms afterpublication; no prior absent sample. Host acceptance followed448.224ms later, then17.594ms toOwner. Six reusable returns/no omissions, matchingintent1last with40bytes ahead. Coarse checked I/O452.911ms; detail barriers197.016ms, domain pre60.980/post58.822ms nested inside. No unexplained scheduler-gap inference follows. Queue→publication996.592ms versus352.022ms in IMG9950, while postpublication fell from1449.498ms. These independent asynchronous boots do not establish a controlled speedup. WLAN/WLFW remain0.

The leaf sunfish-elf-queue-phases inherits all fast-storage, scoped service I/O, outer-phase and protocol behavior. It selects a pure projection of the existing queued-writer records plus exact reservation/receipt and outer ledger. No added clocks, device I/O, capture, state, queue/credit/grant/retirement rule or validation boundary. This reuses existing capture machinery for the current startup path; it does not claim an earlier gate observation describes this boot.

Panel ELF QUEUE AND PHASES retains writer first/last, passes/timed/omitted/regressed/active flags, total/max-gap, queue→first and last→publication, frozen publication masks/transaction/bytes, ordinary/grant first-failure gates, ACK counters and all8retained callback records. Gate counts are not elapsed durations and cannot establish which predicate consumed most time. The final write can freeze the trace before its completed callback record. Missing/unfinished/regressed and omitted records remain explicit. Synthetic yield records are not wire packets.

Rows4/5 show exact reservation/retained-window status and FIFO arm/unread/remoteintent/finished/history loss/Core. FIFO FIN isFFFFFFFF when the capture is absent,0 when present unfinished and1 when present finished. Row26 shows independent publication/read/visibility/Core/Owner intervals; absent samples stayFFFFFFFF. Rows23/24 replace older response-envelope/grant summaries with outer router/service/gap/total durations and router/service call counts, invalid flag, service-scope eligible/errors. Those ledger values are independently frozen, not recalculated from a possibly absent FIFO getter. Row27 retains IPA/PD/WLAN/WLFW/live/ELF and row28 retains current IPA flags/request/commit/response/pending. Existing underlying captures remain collected.

After full native/stack, host/source/physical/replay, SDK/wholeloader/8NC/304capability, clean committed byteidentity, review and independent release verification, manually temporarily boot from cold fastboot:

```sh
"$HOME/Library/Android/sdk/platform-tools/fastboot" -s 02281FQC200058 boot \
  "/Volumes/untitled/sel4-personal-os/.cache/sunfish-native-wifi/private/native-elf-queue-phases-v1/fastboot.img"
```

Send the full settled ELF QUEUE AND PHASES panel. This is writer attribution, not a WiFi connection test or a proven latency improvement. No device command is run during preparation. The inherited terminal full-trace getter overhead remains deferred.
