# Native Ladybird image elements

This owned disposable experiment derives from `ladybird-native-scripts` at pinned Ladybird `162412c81a44f37b9aa5686a431c1c5b0f9dd31c`. It advances packaged images to actual upstream HTMLImageElement, ImageRequest and SharedResourceRequest cells. The preceding fixture remains immutable.

The upstream request state, current/pending selection, shared requests, available-image cache, DOM events and GC fields/visitors remain authoritative. Generated limited WebIDL exposes src, srcset, sizes, complete, currentSrc and natural dimensions. The native platform boundary supplies asynchronous packaged bytes and bounded static PNG/JPEG pixels through a DecodedImageData subclass. Pixels move into an upstream Gfx::Bitmap and DecodedImageFrame without a second retained copy; the existing fixed CPU painter draws from that frame, and the adapter can record an upstream scaled-image display-list command. The general Ladybird display-list player is not yet the shell's renderer.

Limits: 64 KiB encoded/image, 512 pixels/side, 65,536 pixels/image, 16 outstanding image requests, 2 MiB retained decoded pixel storage plus a fixed 2 MiB single-decode workspace, 32 tracked image elements and 32 shared cache entries per document. Only static PNG and JPEG are accepted; unsupported MIME, corrupt files and exhausted limits fail without granting network or filesystem authority. Stb working allocations use only the fixed workspace, which is cleared after copying or failure. Image frame memory remains charged to the cap and is wiped when its last frame reference is released. Ordinary absolute CSS sizing preserves the intrinsic ratio. Navigation suppresses stale work and clears guards and decoded buffers. GC collection alone does not establish secure memory erasure.

The system description includes a lower-priority decoder protection domain, a
2 MiB shared slot mapped only into the browser and decoder domains, and a
browser client that queues bounded image bodies, submits one decode at a time,
polls completion from the native event loop, and cancels outstanding work on
navigation retirement. Decoder notifications wake that event loop. The
browser and service share the same request/response layout, and both sides
clear encoded and decoded transfer buffers after use.

The async browser path and standalone decoder service are linked into a
Microkit image and have booted in a diskless disposable UTM fixture. The latest
focused run passed image trials 21–27, including responsive `srcset`, ordered
`picture` selection, source mutation, the `Image()` constructor and
`HTMLImageElement.decode()` success and rejection. It ran through QMP with no
host scanout assertion; this is focused regression evidence, not full-browser
acceptance. The guest `srcset` regression timeout is 12 seconds so its
multi-request sequence reports a settled outcome rather than an early timeout.

The canonical stage chain is still not reproducible from the current checkout.
The normal image-stage entry point rejects changed source fingerprints inherited
from prerequisites; layout preparation also rejects a changed DOM-stage README
fingerprint, and the DOM rebuild rejects the pinned `ld.lld` 23.1.7 hash because
this host has 23.1.8 installed. A focused full image-stage link now passes
against prerequisite artifacts whose recorded artifact hashes were checked,
but this does not validate the stale source fingerprints or certify a rebuild
from current sources. Rebuild and fingerprint the prerequisite chain before
treating that link as canonical. Do not read earlier focused UTM image
regressions as proof of two cold boots or complete desktop/mobile browser
readiness.

The current image profile uses upstream source-set creation for density (`x`) and width (`w`) descriptors, responsive `sizes`, media conditions, and ordered `<picture>/<source>` selection with MIME-type filtering and `<img src>` fallback. `<picture>` and `<source>` are real upstream element classes with limited bindings; `<source>` insertion, removal, movement and relevant attribute changes refresh following images. Candidate choice targets the page device-pixel ratio, records the selected density for intrinsic sizing, and re-evaluates responsive candidates after viewport changes. Changing `<img srcset>` or `sizes` also restarts selection. The upstream legacy `Image()` constructor and `HTMLImageElement.decode()` promise are linked with guest regressions for constructor dimension attributes, loading, successful decoding and rejection on corrupt images. The constructor test checks its width/height content attributes; rendered `.width`/`.height` are not used as a layout assertion in this fixture. Callback exceptions use upstream global error reporting instead of aborting the guest, enabling page-level error recovery. Earlier guest diagnostics found and fixed two profile-wiring gaps: the image-profile exception reporter was not the object selected at link time, and `HTMLPictureElement`/`HTMLSourceElement` constructors were not installed on the native window.

This isolated image stage keeps SVG rejected for a concrete platform reason. The pinned upstream `SVGDecodedImageData.cpp` compiles, but linking it into this stage exposes dependencies on XML parsing, navigation construction, `Gfx::PaintingSurface`, and Ladybird's Skia display-list player. This stage has no display-list player; its shell paints image frames through a separate fixed CPU path. Merely returning `SkiaCPU` from the page client would be incorrect until those upstream objects and the surface backend are actually present and bounded.

That is not a project-wide statement that NexatrodeOS cannot display SVG. The later shared `ladybird-native-sites` candidate has a separately bounded, inert `image/svg+xml` path rasterizer and recorded focused desktop/mobile UTM results in [`docs/ladybird-native-svg-shared-verification.json`](../../docs/ladybird-native-svg-shared-verification.json). It uses Ladybird's upstream SVG path parser plus a small native raster adapter; it is not the full upstream SVG document renderer and does not establish broad SVG compatibility. Animation, full Fetch/CORS/CSP policy and production codec isolation also remain unsupported. Existing script/style/parser/driver/finite-entropy limitations remain. No production browser completeness or security claim.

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
