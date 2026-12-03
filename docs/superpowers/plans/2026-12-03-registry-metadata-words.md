# Registry Metadata Words Implementation Plan

> **For agentic workers:** Use superpowers:executing-plans inline. Existing question opt-out/main/push authorization persist.

**Goal:** reduce repeated metadata loads without dropping checks.
**Architecture:** optional u32 helper delegation to existing Read::read_le32, unchanged native reader/validation/boundaries; same diagnostic panel.
**Tech Stack:** Rust, Python source/panel/native proof and packaged audits.
**Spec:** docs/superpowers/specs/2026-12-03-registry-metadata-words-design.md

## Global Constraints

No devices; preserve169parent artifacts/workspaces. Every comparison, lock, scan, barrier, SMMU and protocol boundary intact. No new unsafe access or validation cache. Exact recovery againstd1d8059564fffed1a4d1fe74d91e93f0393a88b9. Physical native access widths intentionally differ; logical ordered field coverage must match. Selected stack>=262144, same exclusions.

## Review Focus

- Every u32 helper caller stays bounded, including metadata readback and zeroing; existing backend fallback handles unaligned values.
- Full table and directory checks/stability retain compared values and logical word order; no authority from faster reads.
- Corruption, read faults/panics and lost lock still stop publication/keep quarantine; model assumptions require stable locked metadata.
- Actual Native backend uses aligned word and byte fallback, with no new mapping/side effect or barrier removal; codegen/stack matches final ELF.
- Feature-off recovery, physical panel title/scope, controls and packed/committed proofs correctly distinguish logical parity from changed physical widths.

### Task 1: existing metadata word path and verified image

**Files:** tagged Cargo, sunfish_mpss_linux_smem.rs helper/tests, pixel_mpss_registry_validation_phases.rs title; source/composable checker, physical wrapper, guide.
**Interfaces:** u32_at(&impl Read,usize)->u32 delegates to existing method; no other runtime API.

- [ ] Helper/table fixtures RED against byte-only dispatch; GREEN exact coverage, every32-bit corruption and fault stop/default/fallback behavior.
- [ ] Feature/title/source inverse; full Owner/IRQ/Core/off/model and16complete protocol parity; fresh policy controls and physical fixtures.
- [ ] Build native, inspect helper/native source/frame/stack; package304capability/SDK8NC checks.
- [ ] One final fresh review; one Important fix pass if needed with RED→GREEN/full suite.
- [ ] Commit/push main, clean-root ELF identity,169parent preservation, seal/final independent proof.

Expected final: python3 .cache/sunfish-native-wifi/private/native-registry-metadata-words-v1/verify-final.py → all_checks_passed true.
