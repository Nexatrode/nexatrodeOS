# Native Ladybird default text controls

This isolated experiment restores upstream `TextInputBox`, `HTMLInputElement.size`
and font-derived sizing over the verified native-flex engine. Text fields and
buttons are readable without author dimensions. Native UA rules use the existing
cascade; author padding, borders, dimensions, box sizing, font and colors still
win. Values use the computed font and content-box baseline and are clipped before
rasterization. The input `size` property retains upstream bounds and exceptions.
Glyph bitmap bounds are checked before cache lookup/allocation; partial-glyph
pixel loops visit only the clip. A real raster-work counter checks long varied
values at the maximum supported font size, alongside pixel preservation tests.

The owned overlay also corrects the pinned tentative-height algorithm to honor
the min/max height argument and clips large page rectangles before the raster's
dimension guard. Neither fix fabricates field geometry or reduces DOM size.

The engine still uses the bounded CPU painter: 45 CSS longhands, admitted complete
shorthands, 8 flex containers, fonts 4–96 pixels, a 4096-code-unit painted value
prefix and the existing 96-code-unit edit policy. No selection, IME, password
widgets, system palette or new browser/network/storage authority is provided.
Unsupported control types or raster font sizes give recoverable page errors.
Zero/oversized provider font requests also fail safely before the older provider
assertion can run; a temporary safe font only lets page-error construction finish.

```sh
python3 experiments/ladybird-native-controls/prepare.py
caffeinate -dimsu python3 experiments/ladybird-native-controls/build.py
python3 experiments/ladybird-native-controls/compose.py
caffeinate -dimsu python3 experiments/ladybird-native-controls/runtime_utm.py --boots 2
python3 experiments/ladybird-native-controls/record.py
```

The runtime harness launches **the installed UTM QEMU runtime** with HVF, 4 vCPUs,
2 GiB, VirtIO keyboard/tablet/GPU and the existing network profile. It copies UTM's
launcher into the disposable build directory and signs only that copy for direct
execution. It does not change UTM, host trust, app preferences or saved VMs. The
guest has no data disks, shares, clipboard, audio or USB passthrough. Each run
creates its own UUID/bundle, confirms all child processes exited, removes that
bundle and verifies that UUID is absent from UTM's registry. The record binds the
actual commands/configuration, runtime binaries and source/compiler/generated
fingerprints. This route works while the console is locked but does not test
UTM's application GUI. On failure, before cleanup it keeps a scanout, QMP status
and only the input-ring head/tail/drop counters from the current build report;
individual keyboard records are not dumped. Capture errors never prevent guest
cleanup or replace the original test failure.

The original application route remains available:

```sh
caffeinate -dimsu python3 experiments/ladybird-native-controls/utm.py \
  --template /Volumes/untitled/sel4-personal-os/.cache/utm-accelerated/template.plist \
  --boots 2 --qmp-only
```

`LADYBIRD_CONTROLS_ONLY=1` and `LADYBIRD_CONTROLS_CASE=limits`/`huge` run focused
development checks. The recorder rejects them. Final evidence requires both full
cold boots, every inherited history/style/flex result, all native control checks,
real 2× scanouts and confirmed cleanup. Saved wallet/chats, regular VMs, the shared
main checkout and Pixel Wi-Fi work are not used.

F1 emits numeric glyph-work counters for the last rendered frame. The controlled
work fixture verifies visible value ink and bounds bitmap requests and sampled
glyph pixels; the host raster test independently checks zero work for fully
offscreen glyphs, partial-clip pixel equivalence and negative bearings.
