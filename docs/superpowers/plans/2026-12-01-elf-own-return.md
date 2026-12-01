# ELF Own Return Implementation Plan

> Execute inline with superpowers:executing-plans; one fresh final review.

**Goal:** Test a precise pending-own-return starvation case and prepare a verified cold-boot image without weakening transport boundaries.

**Architecture:** Focused pure Session candidate plus optional passive status, explicit native setup opt-in, marked selector/latch/result/reset hooks; reuse existing private-spare early release and all checked writer operations. Display overlay reuses the16+16writer/RX view.

**Tech Stack:** Existing Rust no_std Core/Adapter/Owner and native Microkit image; Python proof tools/physical display fixture.

**Spec:** docs/superpowers/specs/2026-12-01-elf-own-return-design.md

## Global Constraints

Permanent main explicitly authorized. No Pixel commands, allocations, new clocks/IO or loops, changes to grant/credit/FIFO/fault/ownership/work budgets, or previous image overwrites. Native selected stack headroom>=262144. One fresh reviewer and one combined Important RED→GREEN fix pass.

## Review Focus

Live first-ELF marker/receive/ticket identity must survive normal early-release migration and reject later slot reuse. Positive or reused ACK/backing and already protected DATA/WRQ/TFTP retain priority. WouldBlock/unwind consumes the loan without consuming the buffer; ordinary fallback remains. Full private-spare and missing-fit cases leave the old choice untouched. Reset/wrong-generation and setup opt-in must not turn diagnostics into authority; absent versus disabled status and no-op must render truthfully in both physical buffers.

### Task1: Exact own-return turn, complete replay and verified image

Files: new rust/src/qcom_elf_own_return.rs and pixel view; marked Cargo/Core/FIFO/Owner/native setup/renderer hooks; tests/sunfish_elf_own_return_cases.rs plus source/panel tests, parent stripper composition and guide.

- [ ] Add no-op stub and real queued-ELF/denied-grant/lower-announcement tests. Observe behavioral RED: lower announcement returns instead of exact own return.
- [ ] Implement narrow candidate/latch/result/reset and native opt-in. GREEN structural order/ownership and finite checked FIFO schedules; write counterexamples before claims.
- [ ] Add read-only panel overlay/pixel cases and exact parent reversal. Run current full suites, disabled on/off full parity, new enabled actual schedules, fresh mutants and106inherited origin hashes.
- [ ] Native canonical build/stack/packed304/SDK8NC; one fresh final review and one Important fix pass. Commit/push; clean committed byte identity; seal and independently verify all inputs/artifacts. Give exact manual cold temporary boot command only after ready.
