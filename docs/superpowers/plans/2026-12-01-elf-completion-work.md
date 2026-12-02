# ELF Completion Work Implementation Plan

> Execute inline using superpowers:executing-plans.

**Goal:** expose existing postpublication TX and checked I/O costs to investigate the2.806-second ELF receipt delay.
**Architecture:** pure overlay inherits verified normal-return image; no transport/runtime mutation beyond display dispatch.
**Tech Stack:** Rust native renderer, actual physical display fixture, existing checked host peer and image proof tools.
**Spec:** docs/superpowers/specs/2026-12-01-elf-completion-work-design.md

## Global Constraints

Main; preserve artifacts; no device commands. FIFO/grant/credits/normal-return and original incoming buffer safeguard unchanged. Use existing captures only. Unknowns and omissions explicit; sample-start timestamps are not commit times. Selected stack≥262144 excludesTLS/indirect/unlisted.

## Review Focus

- Existing post-TX window freezes at exact outgoing reply’s real RX_DONE; cumulative costs are not exclusive per-packet CPU time.
- MAX/regression/absence/clockzero/highbits cannot silently become zero or truncated IDs.
- DEL_CLIENT metadata is payload node/port; QMI/TFTP OP needs explicit kind.
- All24postRX/16preRX preserved; replaced prior-writer/gate/admission regions disclosed, parent artifacts immutable.
- Native capture collection and normal-return policy remain byte-for-byte after stripping display hook; no accidental feature disable.

### Task 1: display, replay and verified image

- [x] Add physical fixture with real expected rows and failure on fallback. Expected: assertion failure, no compiler error.
- [x] Implement isolated feature/module and marked dispatch; source inverse/allowlist. Expected: panel/sourceGREEN and4functional mutants rejected.
- [x] Fresh Owner/IRQ/Core suites and complete parent transcript parity; compile native/stack. Expected:2246passes,16enabled+16baseline streams, no protocol differences, selected margin≥262144.
- [ ] One final review, one Important fix pass RED→GREEN if needed. Expected:no openCritical/Important; all rulings and minors ledgered.
- [ ] Pack/capability/SDK proof, commit/pushmain, clean committed byteidentity, seal/independentrehash106parentartifacts. Expected: verify-final.pyPASS, then manual command only.

Final task-done command: python3 .cache/sunfish-native-wifi/private/native-elf-completion-work-v1/verify-final.py
