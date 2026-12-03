# Registry Table Bursts Implementation Plan

> Execute inline using superpowers:executing-plans. User question opt-out, main/commit/push authorization and workspace preservation persist.

**Goal:** test faster full table comparison without reducing validation.
**Spec:** docs/superpowers/specs/2026-12-02-registry-table-bursts-design.md
**Architecture:** private safe four-pair comparison kernel, RAM-only native wrapper, default-off leaf profile, same diagnostic layout.
**Tech Stack:** Rust, Python source/physical fixtures, existing native build/package/verification tools.

## Global Constraints

Preserve all 145 parent artifacts. No device access. All domain/FIFO/grant/credit checks and barriers unchanged. On corruption only bounded in-page read-ahead differs. No performance claim until measured on handset. Main authorized, source inverse against6322ed0a; preserve prior workspaces.

## Review Focus

- RAM-only read-ahead requires stable mapped full page, never MMIO or concurrent writers; preserve error and quarantine behavior.
- All 256 pairs covered once in order; bounded extra reads on corruption, panic stops immediately, no page overrun.
- Actual final AArch64 assembly must retain ordered volatile loads, no SIMD/per-pair helper; include new comparator frame in selected stack budget.
- Source inverse and default-off exact behavior; fresh controls against changed native dependencies; packaged image binding and no unmeasured speed/WLAN claims.

### Task 1: full table read grouping and verified image

**Files:** rust/src/sunfish_smmu_table_bursts.rs, tagged native/Cargo/view; composable source checker/tests; docs/sunfish-registry-table-bursts.md.
**Interfaces:** verify_pairs(expected512, readPair)->bool; no transport changes.

1. Write coverage, exhaustive corruption and panic tests first; demonstrate expected failure against sequential baseline. Expected: RED at bounded group read-ahead.
2. Implement four ordered reads per group and wrapper, test all corruption bits and existing domain failures. Expected: all green, source recovery.
3. Fresh host suites/parity/controls and native codegen/stack/pack audits. Expected: all pass and selected stack>=262144 including comparator.
4. One fresh final review, at most one combined Important fix pass with RED→GREEN/full suites. Expected: no open Important/Critical.
5. Commit/push main, clean-root byte identity, seal/independent proof preserving145 parent artifacts. Expected: verified image and exact manual fastboot command.

Final verification command: python3 .cache/sunfish-native-wifi/private/native-registry-table-bursts-v1/verify-final.py
