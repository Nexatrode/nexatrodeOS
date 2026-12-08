# Durable local Wi-Fi workspace

Wi-Fi source, build recipes, tests and explanatory notes belong in Git. Private firmware/storage inputs, pinned local tools and release evidence live under the ignored `.wifi` directory. Compiler targets for new releases live under `.cache/sunfish-wifi-build` and can be regenerated.

| Location | Purpose |
|---|---|
| `.wifi/inputs` | Device inputs and captured Pixel runtime DT data |
| `.wifi/toolchains` | Pinned Sunfish SDK source/tool prerequisites and Python environment |
| `.wifi/evidence` | Preserved historical releases and Linux/native reference captures |
| `.wifi/releases` | New boot images and the complete evidence used to verify each release |
| `.wifi/objects/sha256`, `.wifi/snapshots` | Immutable content-addressed closure of declared historical release inputs |
| `.cache/sunfish-wifi-build` | New disposable compiler products |

Historical seals sometimes include generated target files. Those bound bytes remain historical evidence; their original directories are preserved rather than retroactively editing a seal. This migration preserves data and does not promise an immediate disk-space reduction.

Run `python3 platforms/sunfish/wifi-workspace.py prepare` before a Wi-Fi build. It moves the fixed restored Wi-Fi/reference/toolchain directories on the same filesystem and creates compatibility links at their old cache paths. It validates conflicts before moving, journals each rename, resumes after interruption and refuses unrelated directories or links. It does not remove historical files. If `.cache` is cleared later, the same command recreates the required compatibility links from `.wifi`; new compiler targets can be rebuilt.

`python3 platforms/sunfish/wifi-workspace.py status` reports the durable roots. The whole `.wifi` directory is local private material, protected from Git publication and distinct from disposable cache. The separate hash-checked recovery copies under `docs/pixel-p0-assets/lineage-ref/wifi-build-inputs-20261207` also remain preserved.

For a completed release, `snapshot PROFILE` validates its declared artifact, source, parent, review, native blob and SDK bindings before storing immutable objects. `verify-baseline` additionally binds the archive index and original image/manifest/source identity to the tracked `platforms/sunfish/wifi-storage-baseline.json`. `verify-snapshot INDEX` reconstructs the declared closure from archived metadata and checks every object, size, binding and digest, without reading cache paths or the current source revision. Removing a binding and its object together is rejected. A different release cannot silently replace an existing snapshot index.

An archive check establishes preserved byte integrity. A fresh release additionally requires current source/compiled controls, real protocol replays, native stack/codegen, SDK/boot/capability audits, clean committed reconstruction, seal and independent final verification. Future fastboot commands point directly to `.wifi/releases/<profile>/fastboot.img`. Preparing storage performs no Pixel commands.
