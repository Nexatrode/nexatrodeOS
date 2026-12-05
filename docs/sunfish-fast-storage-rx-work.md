# Fast storage RX work

IMG9947/FAST STORAGE ELF RECEIPT: received00F6C8CF,queued00F7F190,published00FB59D7,done01121056(runtime ages). RX→queue75.969ms,queue→pub223.303ms. Observed read5.827ms afterpub; last absent738.162ms and first visible756.204ms afterread. Visible→Core708.957ms;Core→Owner17.520ms;pub→Owner1488.511ms. Separate clock conversion rounds raw-age differences by up to3us.

Arm empty;exactremoteintent6;finished1/evictions0;128physicalbytesahead. Reserveused1slot9/exactmatch1. Four writer passes/noomissions. ELFbody/completion/credit7 andIPAcomplete;WLAN/WLFW0. ELFdone17.961046s versus18.034681s in9944 (~74ms earlier), not another large speed advance. This panel does not display the storage-read duration anew. It establishes prompt observed delivery afterpub and separates the remaining receipt wait. Neither756ms is exclusively modem CPU nor709ms exclusively the cost of those128bytes.

Existing historical IMG9892 had128bytes (DEL_CLIENT+seven reusable returns); equal counts do not identify current contents. Reuse existing16prepub RX,24postpub RX and8first/latest postpub TX records with omissions/cumulative checked-I/O deltas and eight detail durations. These are retained bounded observations, not a full CPU-time partition or inferred missing packets. New view adds no collectors, clocks, transport or validation changes. Both physical paint fixes remain enabled. Title FAST STORAGE RX WORK.

Delivery requires current full host/renderer/source tests, valid compiled negative controls,16checkedstreams, clean native byteidentity and exact boot/payload/SDK/archive/capability bindings. No device command runs automatically; image is a manual temporary boot.

Fresh checks: Owner975/IRQ1031/Core362 passed, with one inherited ignored private-loader case in each Owner-derived harness. Fifteen source/renderer/paint scripts passed, plus six compiled display counterexamples (three retained receipt, three new RX title/entry/cost).16complete checked-wire/I/O streams match the immutable parent. Counts overlap across harnesses; no hardware scenarios are implied. Native candidate9ace5e70...compiled; selected direct display/measurement/handoff paths retain338368bytes above262144under5MiB, excludingTLS/indirect/unlisted paths (not WCS). Final manifest requires boot audit hashes, fresh compressed/wrapped/native payload decoding and live SDK/tool/archive bindings; the earlier substitution regression stays required.

After delivery verification, manually temporarily boot from cold fastboot:

```sh
"$HOME/Library/Android/sdk/platform-tools/fastboot" -s 02281FQC200058 boot \
  "/Volumes/untitled/sel4-personal-os/.cache/sunfish-native-wifi/private/native-fast-storage-rx-work-v1/fastboot.img"
```

Expected settled title: **FAST STORAGE RX WORK**. Capture the full screen. Postpublication RX records, cumulative ends and receipt bounds identify which current records preceded the exact completion; TX/coarse/detail I/O deltas help distinguish receive/control/validation work. Missing or omitted observations remain unknown. This is another observation image under the verified paint fixes; no WiFi readiness or deadline improvement is promised.
