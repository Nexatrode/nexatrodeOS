# Native Ladybird allocation and GC experiment

The next milestone now executes JavaScript with the real parser and VM; see
[the restricted native LibJS experiment](VM.md). This document records the
separate, original cell/GC harness.

This first milestone runs a **C++ program using upstream `JS::Cell` and LibGC**
directly on ARM64 seL4/Microkit in accelerated UTM. It does **not** parse or
execute JavaScript source, initialize a LibJS VM/realm, render HTML, or run the
Ladybird browser. The parser, bytecode interpreter and their dependencies remain
the next stages of the port.

The source is pinned to Ladybird commit
`162412c81a44f37b9aa5686a431c1c5b0f9dd31c`. The builder reads Git objects with
`git archive`; it does not copy the edited working tree or run its build system.
It verifies every file in the extracted snapshot on subsequent builds. The
upstream collector's marking, root enumeration, tracing, weak handling, cell
allocation and sweeping source remains unchanged. Platform adaptations are
separate headers and implementation files in this directory.

## Platform scope

- One protection domain and one mutator thread; no vault, wallet, SimpleX,
  storage driver, network service, IRQ or IPC channel.
- Two pre-provisioned 32 MiB regions: a picolibc allocation heap and a GC block
  pool. GC allocators own distinct 2 MiB chunks and recycle zeroed 16 KiB blocks
  within their own type. Chunks are not returned to the OS. The weak-reference
  backend has a separate, bounded 1 MiB pool in BSS.
- Exact 1 MiB Microkit stack bounds, derived from the configured IPC-buffer
  address and guard-page layout, with a runtime check that the current frame
  lies inside those bounds. The system contract rejects mismatched stack sizes.
- AAPCS64 `setjmp` captures nonvolatile general-purpose and floating-point
  registers. LibGC scans this snapshot and the actual guest stack.
- Monotonic hardware-counter time and real cooperative timers. The probe pumps
  timers to finish incremental sweeping; this is not a general event loop or
  support for multiple threads. A singleton contention wait fails explicitly.
- Private, narrow C/POSIX-shaped interfaces for the operations used here. The
  anonymous-mapping adapter accepts only the weak collector's 16 KiB writable
  mapping request. Other requests fail. This is not a general `mmap` service,
  Linux ABI, filesystem or POSIX environment.
- C++ exceptions and RTTI are disabled; allocation exhaustion remains bounded.
  The small C++ runtime handles construction guards and bounded destructor
  registration. This does not establish the runtime needed by the whole LibJS VM.

## Reproduce

Prerequisites are read-only public accelerated-UTM SDK inputs, the existing
`build/netsurf-native/sysroot` picolibc build, Homebrew LLVM, and the local
Ladybird checkout's public vcpkg dependency headers/simdutf source. No installed
vault ELF, installation manifest, existing VM configuration or personal disk is
used. All new snapshots, binaries, logs and VM fixtures stay under ignored
`build/ladybird-native`.

```sh
python3 experiments/ladybird-native/build.py \
  --source "$HOME/github/ladybird" \
  --inputs /path/to/public/utm-accelerated
python3 tests/ladybird_gc_contract_test.py
python3 tests/ladybird_gc_utm.py \
  --guest build/ladybird-native \
  --template /path/to/public/utm-accelerated/template.plist
```

The runner discards the template's loader path, disks, networking and sharing
arguments. It creates a fresh UUID and diskless VM, verifies source and loader
hashes, performs three cold boots, then stops and deletes only that fixture.
It never starts or modifies a regular saved-data VM. No physical Pixel action
is involved.

`build.json` records pristine upstream files, port and dependency hashes,
external header-tree digests, compiler version, SDK/runtime inputs, license
notices and exact ELF/system/loader hashes. The builder exports third-party
notices to `licenses/`; upstream copyrights remain in the source snapshot.

## Verified November 28, 2026

Each of three diskless 4-vCPU/HVF cold boots passed:

1. Known AAPCS64 register values and the saved stack-pointer bounds.
2. Survival of an explicitly rooted two-cell cycle while garbage is collected.
3. Automatic GC under a 400,000-allocation burst, preserving that rooted cycle.
4. Collection of the cycle and clearing its weak reference after release.
5. Survival of a conservatively stack-rooted cell, then weak clearing after
   its stack reference leaves scope.
6. Eight allocation/reclamation rounds without increasing the GC block pool's
   8 MiB high-water mark.
7. Rejection of an oversized general allocation, successful subsequent small
   allocation, and explicit rejection of an unsupported mapping.
8. Heap destruction with **508,003 cells constructed, 508,003 destroyed, zero
   live test cells**.

The 8 MiB figure is GC chunk use, not total process memory or guest RAM. The
two 32 MiB memory regions, stack, weak-page pool and ELF mappings remain
provisioned. Conservative GC may temporarily retain an unreachable cell;
final heap destruction independently checks zero remaining test cells.

The two host contract tests accept the actual system and reject eight altered
layouts, including extra channels, IRQs, wallet mappings, physical mappings,
executable heaps, enlarged memory and mismatched stack size. These checks are
regression coverage, not a security proof or a full browser sandbox audit.

Retained results are [the verification record](../../docs/ladybird-native-gc-verification.json),
`build/ladybird-native/validation.json`, and `boot-1.log` through `boot-3.log`.
This milestone leaves JavaScript source execution, full VM integration,
multithreading, native browser IPC and the graphical frontend untested.
