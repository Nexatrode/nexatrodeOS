# WLAN receive-slot failure snapshot

IMG_0276's `RUNTIME ERROR = 0x73` recorded a receive-phase `NoCapacity` with
zero free receive slots. This follow-up adds the existing packed receive
snapshot to row 29 only when that capacity failure is present. The three
words are eight four-bit entries each: receive state, service ownership, and
reply progress. It does not alter transport, queueing, grant, credit, or
buffer-return behavior.

The source parent is the sealed `native-wlan-startup-quiet-v1` release. Its
manifest is pinned by `prepare.py`; the candidate uses a separate private
release directory. The runtime error panel remains titled `WLAN STARTUP QUIET`.
On a capacity failure, row 29 replaces the normal restart footer with
`RX STATE SERVICE REPLY`.

The exact ELF is rebuilt twice in the same Cargo target directory and the
bytes must match. Clean Cargo target directories produced different linked
section ordering in this workspace, so they are not used as the byte-match
oracle.

The current candidate was built and its image checksum verified. The complete
offline release suite passed, including host, IRQ, device-profile and captured
host-binary reproduction checks. The packaged payload check also passed: it
reproduced the SDK outputs, rejected 304 capability mutations, and confirmed
24,627 packed archive objects with exactly eight NC caps. The stack audit
leaves 262,224 bytes on selected paths against a 262,144-byte required budget;
it is a selected-path check, not a whole-program stack proof. The capability
report still marks `native_wifi_proven` and `production_ready` false. This image
adds evidence for the next cold boot; it does not claim that Wi-Fi works.

To reproduce the candidate on the original workspace:

```sh
cd /Volumes/untitled/sel4-personal-os
python3 -B experiments/sunfish-wlan-rx-slot-states/prepare.py
python3 -B .wifi/releases/native-wlan-rx-slot-states-v1/finish-build.py
(cd .wifi/releases/native-wlan-rx-slot-states-v1 && shasum -a 256 fastboot.img > fastboot.sha256 && shasum -a 256 -c fastboot.sha256)
```

The experiment uses the existing private SDK and firmware bundle under
`.wifi`. The physical screenshot supplied as IMG_0276 is not copied into Git.
