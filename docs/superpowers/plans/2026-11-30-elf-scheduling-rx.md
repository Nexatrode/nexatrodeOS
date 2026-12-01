# ELF Scheduling RX Implementation Plan

> **For agentic workers:** Use superpowers:executing-plans inline, then one fresh final review.

**Goal:** Expose existing current-runtime ELF publication and receipt work together without changing checks or scheduling.

**Architecture:** A default-off display leaf, one existing overlay entry and one focused Rust view. Immutable transport sources and existing journals remain unchanged.

**Tech Stack:** Rust native seL4/Microkit, source-extracted physical Display test, Python provenance tools.

**Spec:** docs/superpowers/specs/2026-11-30-elf-scheduling-rx-design.md

## Global Constraints

No new device commands, IO/clock observations, metadata, scheduler turns or altered FIFO/grant/credit/fault boundaries. Main is explicitly authorized. Preserve prior profiles and proof ledger. Existing262144selected-stack minimum,304capability checks and8NC archive remain mandatory.

## Review Focus

Full-width unknown/foreign headers must render without truncation; absent/clockless evidence must remain unknown; DEL_CLIENT payload identity must not be confused with QRTR header routing; partial/evicted journals must expose omissions and never imply complete time budgets; sparse repaint must erase stale data in both physical buffers. Cover all five in the actual renderer.

### Task1: Existing-trace overlay and verified image

**Files:** Create `rust/src/pixel_mpss_elf_scheduling_rx.rs`, `tests/sunfish_elf_scheduling_rx_panel_test.py`, `tests/sunfish_elf_scheduling_rx_source_test.py`, `docs/sunfish-elf-scheduling-rx.md`; modify only Cargo feature and marked view entry in `pixel_mpss_elf_writer_receipt.rs`.

**Interfaces:** Consumes existing Owner ELF window/writer/receipt/RX24/costs/IPA getters, produces `RuntimeDomain::show_elf_scheduling_rx(&self,&Display,&ModemOwner)`; no transport interface change.

- [ ] Write physical renderer test against current view fallback; run and observe assertion RED.
- [ ] Add pure view and feature routing; run renderer GREEN with all eight writer records,24RX records, distinct counters, width/unknown/overflow/omission/clockless/sparse cases.
- [ ] Verify exact parent source reversal and immutable protocol; compile/run current2160suites, leaf-on/off complete wire/IO comparators and four display mutants. Rehash inherited93origins with exact source normalization.
- [ ] Build/package native, inspect dense/sparse rendering, audit unchanged stack minimum/304capability/SDK8NC, one fresh review and necessary RED→GREEN fix pass.
- [ ] Commit/push, clean-root rebuild byte identity, seal and independently rehash inputs/artifacts; deliver exact temporary cold-fastboot command and expected panel.
