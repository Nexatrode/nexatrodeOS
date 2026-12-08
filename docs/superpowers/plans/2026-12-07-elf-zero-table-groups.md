# ELF Zero Table Groups Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans.

**Goal:** Preserve full validation while reducing expected-table work, and deliver a verified diagnostic image.
**Architecture:** Immutable PreparedPage with a derived zero-group bitmap, same ordered live pair reader and corruption boundary; inherited exact-ELF phase display.
**Tech Stack:** Rust no_std/native fixtures, Python source/panel/proof gates, pinned AArch64 SDK.
**Spec:** docs/superpowers/specs/2026-12-07-elf-zero-table-groups-design.md

## Global Constraints
BASE88e2167be7425edad765e97250d40c424c9b5be2. Main/push/preserve/inline authorized; no device commands. Defaults off. Preserve every live comparison and all pre/post, fault, route, ASID, register, barrier, FIFO, grant and credit boundaries. No cached successful validation, changed mapping or SIMD requirement. Native metadata adds64bytes. Same5MiB stack with selected headroom>=262144 and existing exclusions. Preserve all workspaces and originals. Profile native-elf-zero-table-groups-v1 under .wifi/releases; native scratch .cache/sunfish-wifi-build/native-elf-zero-table-groups-v1/native. Title ELF ZERO TABLE GROUPS. No speed or connection claim before physical evidence.

## Review Focus
- Wrong/stale zero classification must not allow a corrupted descriptor; metadata and words remain coupled privately and immutable.
- A bad early pair may not read past the existing four-pair group, nor panic permit another read or external action.
- All eight prepared pages, including original and extra frames, must use the selected live comparator, with identical fault quarantine.
- Both framebuffers must prove actual new selection and preserve every high/unknown phase, caller, receive and startup field.
- New delivery gates must reject old/copied/wrongly selected binaries, preserve immutable parent evidence, and need no unregistered cache or external backup path.

### Task 1: Immutable zero-group comparator and actual Native integration
**Files:** create rust/src/sunfish_smmu_zero_table_groups.rs, tests/sunfish_smmu_zero_table_groups_cases.rs, tests/sunfish_smmu_zero_table_groups_test.py, tests/sunfish_elf_zero_table_groups_source_test.py; modify sunfish_smmu_native.rs, Cargo.toml and ancestor inverses.
**Interfaces:** PreparedPage::new([u64;512])->Self; immutable zero_groups()->u64; verify_pairs(&PreparedPage, impl FnMut(usize)->u128)->bool; private Native pointer wrapper maps false to Error::Tables.
- [ ] Write primitive tests for independent bitmap oracle, all zero/sparse/dense success reads0..255, every bit in zero/mixed pages, exact current-group stopping, panic at every pair, and equality of result/read sequence with existing comparator. Watch missing module RED; implement constructor and comparator; GREEN all cases.
- [ ] Write actual Native integration assertion for prepared eight-page geometry, then cfg-gate new expectation and pointer wrapper at the existing verified staging/scan points. Reuse all4096-word corruption, fault/route/register and pre/post-quarantine cases. Observe intended RED, then GREEN selected and parent profiles.
- [ ] Add default-off/source recovery tests against BASE and extend existing inverses without widening permitted old scopes. Fresh Owner/IRQ/Core, primitive/source tests and actual native build must pass; inspect stack/codegen before keeping candidate.
- [ ] Commit implementation and run task-done with whole-task validation; record geometry and limitations, no hardware speed claim.

### Task 2: Phase view and verified durable delivery
**Files:** modify pixel_mpss_elf_validation_phases.rs; create tests/sunfish_elf_zero_table_groups_panel_test.py and docs/sunfish-elf-zero-table-groups.md; private new release controllers.
**Interfaces:** selected new title through actual receipt entry; inherited phase/caller/RX/startup layout and clocks; immutable parent source88e2167/imagee18b7300.
- [ ] Add independently rasterized selected new-leaf test by exercising existing phase fixture with the new cfg and test-only expected title. Functional compiled wrong-title/zero-classification/skip-read/overrun/stale-metadata counterexamples must reject.
- [ ] Create unique durable profile from parent without touching historical files. Bind canonical13inputs, exact selected compiled fixtures, dependency freshness and current corruption controls in both final consumers; test malformed/stale evidence.
- [ ] Run all current suites and complete normal/wrapped enabled/off protocol streams plus101inherited/8phase controls and new controls. Audit actual selected AArch64 comparator and stack, SDK8NC/304capability/package, clean committed byte identity.
- [ ] Freeze originals and use ONE fresh final whole-change reviewer; one combined Important fix pass, minor findings deferred, no rereview. Preserve originals and workspace. Push main, close every writer, seal, independently verify with all cache reads forbidden, task-done. Give exact temporary cold-fastboot command only after verification0.
