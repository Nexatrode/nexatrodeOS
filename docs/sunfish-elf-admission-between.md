# ELF admission and receive work

The `ELF ADMISSION AND RX` image projects existing captures to separate the prequeue admission wait from receive work between writer calls. It adds no capture, clock reads, transport policy or runtime state. All FIFO, route, domain, ownership, advertisement-before-ACK, QRTR credit, retirement and fairness checks remain unchanged. Rendering may affect physical wall timing; this is not a benchmark or a Wi-Fi fix.

IMG9952 recorded 2441.871 ms from Owner request intake to ELF admission, followed by 341.456 ms to publication. Its three successful callbacks were RX_DONE intent 0x40, TFTP-kind DATA on remote intent 1, then registry transaction 5 DATA on remote intent 2. The screenshot does not identify the TFTP peer or the physical RX work between those callbacks. The two inter-call gaps were 72.129 and 117.985 ms. ELF and IPA completed; WLAN requests and WLFW servers remained zero.

An earlier IMG9905 recorded 2421.327 ms waiting on an unpublished older reply. That is a lead for IMG9952, not proof of the same cause. Focused offline replays passed: five typed-third-reply cases, admission ledger ordering, unpublished predecessor generation identity, unpublished slot/stale receipt rejection and the transaction-4/eight-return replay. A free slot or unrelated receipt alone cannot release older ownership. The source-derived Linux comparison and its limits remain in [startup review](sunfish-startup-data-review-20261203.md) and [prerequisite chain](sunfish-elf-prerequisite-chain.md). No new Linux raw QMI capture or modem firmware acceptance evidence was obtained in this task.

The rows expose separate retained scopes:

- Rows 2–6: first ELF Owner intake, dispatch and admission clocks, retained transaction 3/4 clocks and six admission reason counters. These timestamps do not measure raw FIFO arrival. Counters are counts, not durations.
- Rows 8–9: all eight retained admission attempts, four wire lanes each. Fields are age, sequence, reason, owner count, gates, owner A packed transaction/flags/kind and full 32-bit intent, owner B packed fields and full intent. Holes stay in their original positions.
- Row 10: the exact opaque request blocker retained by the producer: transaction, flags at wait, wait/first turn/publication/completion ages.
- Rows 11–13: independent first registry 3→4 publication capture for node 0/port 9. All tuple components and publication transaction must match before attributed priority/grant gates are displayed. This is not an identity join to the ELF blocker.
- Rows 14–15: between-pass capture presence, finished/invalid/failure/overflow/lost-pass state; writer/RX counts, omissions and last completed writer pass. The second line is the delta of existing status/cursor/read/control operation counters from first adapter observation of admitted ELF through publication; regressions or missing counters are unknown.
- Rows 17–20: all 16 retained writer records: pass, start/end age, GLINK command, kind, flags, transaction, parameter and result. Result 0 means no callback; command/parameter are unavailable and display `FFFFFFFF` while the pass, timing, choice and flags remain. Results 1/2/3 mean committed/WouldBlock/uncertain callbacks; an observed zero header field remains zero.
- Rows 22–25: all 16 physical RX tail-commit records: ordinal, preceding completed writer pass, FIFO tail position and six raw header words. These are checked physical consumption records, not application dispatch or full payloads. There is no per-RX timestamp in this capture. Writers/RX keep the first four and latest twelve; omissions and invalidation are explicit.
- Rows 26–28: independent ELF FIFO receipt clocks, live IPA/WLAN/WLFW state, and disjoint outer router/service/gap/total wall intervals with call counts and invalid state. These outer intervals cover publication through completion, not the admission interval.

`FFFFFFFF` means absent/unavailable or saturated evidence where the producer uses that sentinel. A present empty capture displays zero counts; an absent capture does not. Zero-frequency clocks, regressed counts, sparse retained records, foreign publication tuples and invalid ledgers are covered by the compiled physical renderer fixture. It uses the actual selected feature branch in a controlled fallback harness; the full selector and inherited feature graph are compiled in the native image. Both 1080×2340 buffers are checked, including fourth wire lanes. Mutations must reject a wrong selected view, truncated owner intent and RX/pass substitution.

Build/release evidence lives in `.cache/sunfish-native-wifi/private/native-elf-admission-between-v1`. The gate includes fresh Owner/IRQ/Core suites, exact source inverse to `8ce5071d6cfdd59b42b3bef182d4ad9296367ea8`, parent-equal checked protocol streams, selected native stack, full SDK/native/loader reproduction, 8 Normal-NC table pages, 304 capability mutations, current package/title evidence and clean committed rebuild identity. Stack evidence excludes TLS, indirect calls and unrelated paths; it is not whole-program worst-case stack proof. The previous sealed profile and physical photo archive remain unchanged.

Use a cold start to the bootloader, then temporary boot only:

```sh
"$HOME/Library/Android/sdk/platform-tools/fastboot" -s 02281FQC200058 boot \
  "/Volumes/untitled/sel4-personal-os/.cache/sunfish-native-wifi/private/native-elf-admission-between-v1/fastboot.img"
```

Wait for `ELF ADMISSION AND RX` to settle. If needed, take upper and lower photos so all small wire lanes remain readable. The hardware result will establish which retained ownership gates and physical records were present; working Wi-Fi remains unconfirmed.
