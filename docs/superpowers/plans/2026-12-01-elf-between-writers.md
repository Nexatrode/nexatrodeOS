# ELF Between Writers Implementation Plan

> **For agentic workers:** Execute inline with superpowers:executing-plans; one fresh final review.

**Goal:** Correlate the missing pre-publication receive/return work with actual ELF writer passes without changing their policy.

**Architecture:** Compact passive observer in a focused FIFO module; narrow pure Session getter; marked poll/publish/consume/reset hooks; display-only leaf. Existing Session writer journal stays8entries. New mirror and RX journal retain16each.

**Spec:** docs/superpowers/specs/2026-12-01-elf-between-writers-design.md

## Global Constraints

No new IO/clocks/timing enables, scheduling turns, policy/fault/credit/grant/FIFO boundary changes or Pixel commands. Main is explicitly authorized. Preserve previous profiles and ledger. Minimum selected native stack headroom262144, packed304capability negatives and actual8NC remain required.

## Review Focus

Physical consumed versus merely decoded/early/deferred records must remain distinct; failed tail cannot create evidence. Full opaque target identity and reset must prevent reused intent/pass rebind. Mirroring must not duplicate an old completed pass or invent one after a failed/uncertain publication. Clockless/overflow/omitted/partial scopes must remain explicit without new observations. Both dense/sparse physical buffers must preserve full-width commands/peers and unknown values. Test these through actual paths, plus bounded observer math where the hardware path cannot reach saturation.

### Task1: Correlation observer, actual replay and verified image

**Files:** New focused FIFO observer and view; marked hooks in FIFO/ELF core getter; new actual cases and panel/source tests; guide. Existing source-reversal helper composes the new stripper. Private build/proof tools inherit current verified profile.

- [ ] Write actual queued-ELF/reuse fixture and observer tests; stub getter/observer must run RED on missing evidence, not fail compilation.
- [ ] Implement bounded observer/mirror and exact normal poll/publish/consume/reset hooks; GREEN actual cycles, faults and freeze without new IO/clocks. Keep old journal/functional predicates unchanged.
- [ ] Run current full suites, complete fresh on/off replay, old protocol comparators, source reversal, physical renderer and fresh producer/renderer counterexamples; normalize/rehash98inherited origins.
- [ ] Build using one canonical target; native stack/packed304/SDK8NC, one fresh review and one Important RED→GREEN fix pass.
- [ ] Commit/push, clean committed canonical rebuild byte identity, seal/independent all-input rehash and exact cold temporary-boot command.
