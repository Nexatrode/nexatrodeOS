# ELF service I/O

IMG9948 identifies the postpublication stream:18RXrecords/noomissions;8NEW_SERVER,1intentrequest,1DEL_CLIENT(node0,port0x23),8RX_DONE_W_REUSE. The last72byteNEW_SERVER plus7eightbyte returns beforematchingintent6 total128bytes; same count as an older DEL_CLIENT prefix does not imply same contents. No WLAN/WLFW or IPApending; ELF/IPAcompleted.

ELFreceive00F77A93/queue00F8A402/pub00FC0EF4/read00FC25CB/lastabs010770A6/firstvis0107B739/Core01128F65/Owner0112D3FA. Read5.847ms,read→vis758.126ms,vis→Core710.700ms,Core→Owner17.557ms,total1492.230ms. Coarse measured I/O:status94534us,cursor94539us,read48228us,control262913us(sum500214us). Counts53/53/27/126. These are enabled intervals, not full CPU-time coverage.18TXrecords retain8/omit10, so no inference of missing TX bodies.

Source:service_owner enables counters around routerdispatch, disables before service_pass. Native IoTiming::record/record_detail/record_barrier_domains ignore disabled intervals. Extra service operations therefore can be absent from those counters. New leaf scopes existing profiling around unchanged service_pass only for matching pending publishedELF and restores its prior flag; does not weaken checks or change protocol order. Four saturating counters expose eligible/opened/alreadyenabled/errors; zero eligible means scope did not run. Existingoperationtimestamps add their normal clockreads. This is a measurement change, not a proven latency improvement.

Scope semantics:eligible counts calls whose first frozen ELF trace is published,unfinished and matches the adapter's full opaque bounded target. Opened counts previously disabled scopes;already counts prior enabled ones;ERR counts scoped handler errors. service_pass itself is unchanged and keeps the stage; a completion within it does not prevent cleanup. Panic/native halt cleanup is not claimed. Native observed and plain GLINK paths retain prevalidation/action/postvalidation and terminal quarantine semantics; actual extracted methods match in six controlled success/fault edges. Added clockreads can perturb timing; transport actions/checks are unchanged. The coarse bins still do not cover non-I/O computation, bookkeeping or every runtime boundary; sums cannot be called exclusive CPU time.

Fresh Owner975/IRQ1031/Core362,18source/renderer/runtime-paint scripts,8actual helper cases and6native gate edge schedules passed.13compiled functional controls passed (6existing views,6scope guards/cleanup/order/priorstate,1counter projection).16complete checked protocol transcripts match immutable parent. Actual native compiled54e5988f...; selected stack338320bytes above262144minimum in5MiB. Old parser rejected a newly outlined service_owner prologue; a private strict extension recognizes only subSP4096 then LDR-XZR postindex-256 and computes4448byte frame. Four unsupported forms reject. Base auditor remains unchanged; extended measurement/display audits retain TLS/indirect/unlisted/WCS exclusions.

Delivery requires final fresh wholeloader/SDK/CapDL/8NC/304capability, boot hashes/compressed payload, immutable SDK tool pin, substitution controls, clean committed byteidentity and independent seal verification. No device command has run.

After verified delivery, manually temporarily boot from cold fastboot:

```sh
"$HOME/Library/Android/sdk/platform-tools/fastboot" -s 02281FQC200058 boot \
  "/Volumes/untitled/sel4-personal-os/.cache/sunfish-native-wifi/private/native-elf-service-io-v1/fastboot.img"
```

Expected settled title:**FAST STORAGE SERVICE IO**. Send the full panel. Positive eligible/open counts establish that the extension ran; zero means no matching scoped handler was measured. Compare coarse/detail timings with publication/read/receipt bounds while keeping incomplete and omitted data unknown. This image improves measurement coverage; WiFi readiness or a speed gain is not established.
