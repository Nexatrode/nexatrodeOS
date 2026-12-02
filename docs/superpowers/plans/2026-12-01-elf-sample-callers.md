# ELF Sample Callers Implementation Plan

> Execute inline using superpowers:executing-plans.

**Goal:** attribute exact ELF completion-window checked sample costs to source callers without weakening checks.
**Architecture:** fixed passive watch-owned bins, CPU counter snapshots around unchanged sample body, pure renderer/source map.
**Tech Stack:** Rust Session/Adapter/Owner, checked FIFO fixture, actual two-buffer renderer, native proof tools.
**Spec:** docs/superpowers/specs/2026-12-01-elf-sample-callers-design.md

## Global Constraints

Main; no device commands; preserve artifacts/workspaces. No new device operation, clock or transport decision.32bins+OTHER, sticky unknown/saturation, explicit unclosed sample; existing exact watch identity/reset. Preserve FIFO/fault/grant/credit boundaries. Selected-stack≥262144 excludesTLS/indirect/unlisted.

## Review Focus

- Begin/end pairing on partial failure/unwind must expose unfinished work without authorizing later transport or hiding quarantine.
- Actual source location must survive wrapper/inner track_caller; moving code changes line map, not packet identity.
- Unknown/regressing/MAX deltas, overflow and profiler-disabled intervals must not be advertised as zero total cost or full walltime attribution.
- First publication arms once; unrelated receipts, repeated IDs and reset cannot rebind/freeze the wrong watch.
- Storage growth and compiler layout need fresh stack/audit proof; source inverse and complete checked streams protect transport semantics.

### Task 1: scoped cost attribution and verified image

- [x] Add failing pure model and actual Adapter scope cases; expected functional assertions fail before implementation.
- [x] Implement model, watch field/wrapper/getters, feature and physical overlay; expected model/Adapter/renderer RED→GREEN, source inverse exact and functional mutants rejected.
- [x] Fresh full suites, complete on/off/parent transcripts, source map and native build/stack; expected no transport differences and selected margin≥262144.
- [x] One final review and one Important fix pass; expected no openCritical/Important, rulings/minors recorded.
- Final delivery gate: pack/audit SDK/capabilities, commit/pushmain, clean committed ELF identity, preserve106parentartifacts, seal/independently verify; expected verify-final.pyPASS before manual command.

Final task-done command: python3 .cache/sunfish-native-wifi/private/native-elf-sample-callers-v1/verify-final.py
