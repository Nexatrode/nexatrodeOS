# Native Ladybird image elements

This owned disposable experiment derives from `ladybird-native-scripts` at pinned Ladybird `162412c81a44f37b9aa5686a431c1c5b0f9dd31c`. It advances packaged images to actual upstream HTMLImageElement, ImageRequest and SharedResourceRequest cells. The preceding fixture remains immutable.

The upstream request state, current/pending selection, shared requests, available-image cache, DOM events and GC fields/visitors remain authoritative. Generated limited WebIDL exposes src, complete, currentSrc and natural dimensions. The native platform boundary supplies asynchronous packaged bytes and bounded static PNG/JPEG pixels through a DecodedImageData subclass. The fixed CPU painter reads the element's current request; full LibGfx bitmap/display-list painting is not provided.

Limits: 64 KiB encoded/image, 512 pixels/side, 65,536 pixels/image, 16 outstanding image requests 2 MiB retained decoded pixel storage plus a fixed 2 MiB single-decode workspace, 32 tracked image elements and 32 shared cache entries per document. Invalid MIME, corrupt files and exhausted limits fail without granting network or filesystem authority. Stb working allocations use only the fixed workspace, which is cleared after copying or failure. Ordinary absolute CSS sizing preserves the intrinsic ratio. Navigation suppresses stale work and clears guards and decoded buffers. GC collection demonstrates ended object lifetimes, not secure memory erasure.

Trusted synthetic packaged pages only. No HTTP(S), animation, SVG, srcset/picture, Image() legacy constructor, full Fetch/CORS/CSP policy or production codec isolation. Existing script/style/parser/driver/finite-entropy limitations remain. No production browser completeness or security claim.

## Build and verify

```sh
python3 experiments/ladybird-native-images/prepare.py
python3 experiments/ladybird-native-images/build.py
python3 experiments/ladybird-native-images/compose.py
python3 experiments/ladybird-native-images/decoder_test.py
python3 experiments/ladybird-native-images/verify.py
python3 experiments/ladybird-native-images/harness_test.py
caffeinate -di python3 experiments/ladybird-native-images/utm.py --template build/ladybird-native-web/config-positive.plist --boots 2 --keep-running
python3 experiments/ladybird-native-images/record.py
```

`--only`, `--scripts-only` and `--images-only` are development aids, not acceptance evidence. Normal acceptance retains all inherited forms, Window, stylesheets, scripts, native-input and scanout checks. Fixtures are unique 4-vCPU accelerated diskless VMs with no network, shares, clipboard or host USB.

Saved wallet/chats, the regular accelerated VM, Pixel Wi-Fi, the main checkout and hardware sessions are outside this experiment.
