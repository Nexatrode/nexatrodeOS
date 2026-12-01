# One exact ELF request-return opportunity

[IMG_9884](sunfish-elf-between-writers-IMG_9884.md) completes the earlier receive/writer capture: twelve writer passes, nine physical records, no omissions, and1055.729ms queued. Eight reusable returns surround seven NEW_SERVER receives. A normal return26then credit/ELF finish the sequence; the photo does not prove26is the ELF request. Existing unread-FIFO ACK counterexamples remain valid.

The new structural replay exposes a narrower case. With a queued first ELF reply, a pending negative full-pool grant and a lower-index accepted announcement, the old denial-return shortcut selects Control state. The ELF request is ReplyQueued, so its own pending RX_DONE can remain behind repeated announcement returns. The existing early-release code can move its private request/ticket into a free host spare after that return's checked commit. This preserves ownership and opens a real wire slot for fresh grant backing.

## Optional scheduling change

Feature sunfish-elf-own-return-turn inherits the prior between-writers image. The native runtime explicitly enables it during Owner setup. Bare Session/Owner instances default off; reset disables it and clears its passive trace. Existing first-ELF name/offset/endpoint/successful admission marking identifies the target, independently of diagnostics and transaction number. Passive status binds at successful admission when enabled, or immediately when enabled after admission, before any writer or FIFO error.

Only ordinary selection during a valid pending full-pool negative ACK/retry with an existing denial-Control return qualifies. Without that Control choice, the exact negative ACK remains unchanged. Fresh/reused positive ACK/backing, selected DATA, protected WRQ/TFTP, registry cooldown/conversion, a started or used reply, mismatched ticket/route, missing fitting peer intent, an earlier unsent same-flow packet, outbound intent wait, ID exhaustion or missing private spare defer to the old selector. The exact first ELF's own pending RX_DONE may replace the ordinary denial-Control return at that existing selection point. Earlier protected return choices keep priority.

The existing per-transmit own-return latch is consumed before the checked callback, including WouldBlock/unwind. Every writer, FIFO/status/domain check, private spare migration, fresh advertisement before ACK, credit before reply, real completion and retirement remains in its existing path. No extra writer/receive turn, loop, device read, clock site, capability or receive allocation is added. A successful own RX_DONE returns wire ownership; it does not retire the QMI reply. Blocked selection spends only the loan and leaves normal fallback. Uncertainty stays terminal.

Two existing private host spares can already be occupied by earlier replies. This feature deliberately defers then; it neither reclaims their storage nor assumes the current photo proves capacity. Its status will expose that case.

## Replay and panel

Eight real Session/checked FIFO exchanges vary confirmation, clocks and wrap at3ff8. The own return moves before the lower announcement; the full encoded QRTR/QMI ELF response remains byte-identical to disabled behavior. Existing credit→ELF→fresh advertisement→ACK order is preserved. Seven announcement cycles subsequently drain normally, both exact reply owners retire only on their real completions, and cursor pairs reach successful terminal idle. The announcement bodies are synthetic same-class traffic; the last unknown type1packet from IMG_9884 is not fabricated. This is an ordering proof, not a modem timing or deadline model.

Additional actual cases exercise default-off/Owner opt-in, already reusable positive ACK, enabled unread/late RX with unchanged receive cursor, exact WouldBlock fallback bytes and retained owner through ordinary publication/completion, uncertain/post-write fault/unwind quarantine, stale generation, reset, and a19case live-prefix policy pressure/scope matrix. Passive counter poisoning cannot authorize or veto selection. Disabled full wire/ordered-I/O/clock/ownership parity and previous fault suites remain separate from these enabled-policy tests.

ELF OWN RETURN TURN retains all16writer/16physical RX entries and the existing receipt/post-publication/WLAN evidence. Row25shows ENABLE, BOUND, original intent ID, selected attempts, committed checked returns and result. Result0means callback outcome not recorded (including an unwind),1success,2WouldBlock,3uncertain. It does not establish full reply completion. Absent target fields stay FFFFFFFF; BOUND0distinguishes absence from measured zeros.

Row26shows gates0nonordinary,1protected/cooldown/conversion,2no pending eligible negative grant,3backing already assigned,4no exact unused pending own return,5no private spare or next ID,6fit/flow/outbound wait,7candidate. These counts overlap and are not elapsed time, selected writes or proof that the opportunity committed. Check TRY/COMMIT/RESULT and the actual first writer header against OWN ID. No attempt can be a valid result if the guards did not allow it.

## Manual cold temporary boot

Use only after the image is reported built and verified:

```sh
"$HOME/Library/Android/sdk/platform-tools/fastboot" -s 02281FQC200058 boot \
  /Volumes/untitled/sel4-personal-os/.cache/sunfish-native-wifi/private/native-elf-own-return-v1/fastboot.img
```

Wait for ELF OWN RETURN TURN to settle and capture the whole panel. A useful outcome is TRY1/COMMIT1/RESULT1with OWN ID appearing early in the writer list, followed by earlier ELF publication/read. A guarded no-op is also explicit. WLAN RRQ/WLFW remain the independent progress markers. Offline success does not predict a WLAN request or working WiFi on the next boot.
