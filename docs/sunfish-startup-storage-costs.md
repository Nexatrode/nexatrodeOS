# Storage costs and ELF admission

IMG_9930 supplies the exact native startup storage sequence missing from the earlier comparison: nine successful requests, four matching Linux vectors,19successful server chunks and all matching GLINK completions before their client closes. It also measures3.170297seconds from the large read's dispatch to response-ready and2.441546seconds from ELF acceptance to queueing. Those spans do not isolate a copy, validation or scheduling cause.

The saved successful journal requests WLAN firmware before MCFG exists. Local Linux ath10k QMI and Android CNSS QMI code begin their registration/capability exchange after WLFW server arrival. The ath10k probe also has resource/power setup; these selected API paths are not a complete specification of the proprietary worker or the exact working kernel. No new host-start command, invented file or restart follows from the review. The previous source audit and service inventory already separate missing WLAN/later CoreSight membership from broader modem startup. Source-derived ELF reply agreement is not captured Linux QMI payload equality.

`sunfish-startup-storage-costs` inherits the complete STORAGE STARTUP LEDGER profile. The title is STORAGE COSTS AND ELF. It adds fixed metadata and optional raw-counter calls around the existing RMTFS native observe/read/write operations and normal Owner storage-step boundary. Bytewise volatile copies, span checks, barriers, lifecycle checks,128KiB chunks, two-step burst, grant order and QRTR credits remain unchanged. It adds no shared-memory/FIFO/status reads or new storage effect. Clock and metadata overhead can alter timing; no handset speedup is claimed.

## Measurement boundaries

Native operations are indexed0observe,1read,2write. Counters distinguish calls, failures, requested bytes, bytes whose native method returned success and elapsed ticks. Bounds failures count a call and requested length, with zero successful bytes. A successful native copy followed by failed pool/server validation can have successful native bytes and zero successful server chunks; neither means the request succeeded or the modem accepted the bytes. An unwind leaves an entered/pending counter; pending/invalid snapshot intervals cannot yield valid per-request native deltas.

**Native WRITE means host-private bytes copied into the shared modem buffer.** A modem storage READ therefore normally has native write bytes; a modem storage WRITE normally has native read bytes. Observe is the RMTFS native Gate's lifecycle/mapping observation, not every GLINK or SMMU validation in the runtime.

Profiling is armed once during RMTFS activation. Pre-activation operations remain unprofiled. Unsupported Io returns absent metadata. Missing/regressed/saturated clocks retain measured call/failure/byte counts but mark affected durations unknown. Zero calls can establish zero work in that category without a clock. Counter resets, overflow, mismatched/pending endpoints yield unavailable deltas, never wrapping subtraction. Foreign/mismatched end tokens invalidate the counter. Reconfiguration never rewrites the recorded history.

Each exact live request retains native snapshots and serial server-step spans from entry through selection/binding/server.step's result, excluding subsequent reply enqueue/scheduling. It freezes on first response-ready; terminally stopped reentry is excluded. First/last encompass the measured step window, including work before the existing dispatch clock. Summed step time includes Owner validation and bounded server work. The nonnegative window-minus-sum is time between those steps, including runtime interleaving and measurement bookkeeping. Missing, regressed or overlapping step clocks make the derived window/sum/gap unknown. Do not subtract this sum from the older dispatch→ready span: their endpoints differ.

Native duration totals are enclosed in step time. Do not add them to the step sum. Native observe/read/write durations include their original checks/fences plus timing-call overhead; they are not bare bus or barrier latency. Per-request deltas stop at first ready, so later cached reply retries, GLINK completion and unrelated requests cannot increase them. Opaque key retirement/reuse follows the parent exact-handle rules.

## Panel

All values are hex; displayed times are host microseconds from runtime start or converted durations. F digits mean unavailable. Rows2–6 preserve totals/omissions, live IPA, ELF clocks/body/exact credit and original DATA/finalACK/close. Rows7–18 retain all12request positions, four miniature lines each:

1. ordinal,node,port,QMI transaction/message,partition,input handle,phase flags,step count,successful server chunks low/high32.
2. first step start,last step end,window duration,summed steps,time between steps.
3. native observe/read/write calls,observe/read/write failures,unknown-duration mask(bits1/2/4).
4. native observe/read/write durations,successful native read bytes low/high32,successful native write bytes low/high32.

Absent costs are unknown even when the original request flags exist. Native counters may be unavailable while step costs remain known. Counter overflow/pending endpoint intervals also show unavailable native fields. The parent request/result/vector history remains retained, but this view replaces the detailed result/vector rows; use saved IMG_9930 for that captured identity comparison. Counts and omissions remain visible, and no omitted record/vector may be reconstructed.

Row19 shows the six existing ELF wait-reason counters: none,peer,TXcapacity,flow,credit,reference-flow-table capacity. Row20 shows receive-pass end,registry entry,selection,admission attempt count,ledger omissions and flags. Row21 labels the eight unchanged admission records in22–23: time,sequence,reason,count,gates,and two predecessor transaction/flags/kind words with full remote intent IDs. All eight positions render; admissions beyond the retained prefix are omitted explicitly. Entry flags and gates retain their original producer meanings; an unassigned intent does not prove no fitting buffer existed.

Row24 shows independent raw first transaction4 receive/queue/publication/completion, exact ELF admitted time and a separately guarded3→4/node0/port9 publication-context match. A false match never converts those raw clocks into that specific pair's history. Row25 preserves current RMTFS status;26the actual first request accepted after ELF completion;27WLAN/PD/WLFW/historical IPA. A completed independent MCFG record cannot supply a missing first-post-ELF request. GLINK completion remains buffer return, not modem application acceptance.

## Verification

Pure model tests cover success/failure, missing/invalid clocks, pending/unwind, foreign tokens, overflow and step gaps. Actual native private pages test bounds, data and guard bytes; the full Owner/server/native chain measures real supported counters, including a successful native copy followed by failed validation. Actual Owner tests cover cached-reply freeze, terminal reentry, missing support and opaque key reuse. Physical tests cover all12request/8admission positions, both framebuffers, full-width identities/64bit bytes, unknown/live outcomes and dense-to-empty clearing.

Parent/enabled/off actual nine-request storage and16normal/state streams must retain complete wire/I/O/cursors/storage effects/final owners. Fresh functional controls must compile and fail. Tagged source inverse preserves the exact ce9a90ef parent, and wrapped native bodies preserve the same span/volatile/fence operations. Selected stack floor262144bytes remains unchanged; the first native build measured353664bytes of headroom, with the existing TLS/indirect/unlisted-descendant exclusions. Fresh packed capability/SDK/archive/boot/revision/source seals and independent verification are required before delivery. No device action occurs during preparation.
