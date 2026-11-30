# Bounded ELF Reserve Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Remove a demonstrated local eight-record capacity wait for the first exact ELF reply without retiring older packets or bypassing transport checks.

**Spec:** `docs/superpowers/specs/2026-11-29-elf-bounded-reserve-design.md`.

**Constraints:** main only, preserve all previous artifacts, keep Pixel commands manual. User chose continuous execution without intermediate confirmations. Implement inline; one fresh whole-change reviewer.

## Review Focus

Exact opaque request/generation and decoded service/domain must gate eligibility. Ordinary allocation must remain preferred; default-off and non-ELF/failure/malformed requests must not use extra capacity. No same-peer, QRTR credit, remote-intent, own-return, advertisement/ACK or uncertain-write bypass. One successful ELF binding per generation, no OACK-slot overlap. All actual retirement/reset paths include the new slot. Diagnostics cannot authorize behavior. Selected stack and packed capabilities must remain valid.

### Task 1: Bounded admission and actual replays

**Files:** Core/Adapter/Owner gated modules and fields; actual Core/Owner cases; source-recovery tests and Cargo feature. No device work.

**Interfaces:** explicit default-off `enable_elf_bounded_reserve`; one separate index after existing storage; read-only status `[enabled,spent,used,index]`; existing queue and writer interfaces unchanged.

- [x] Add actual tests with no-op baseline trait: full normal pool exact ELF can queue in separate storage without returning an older buffer; default-off/other request/failure/invalid handle retain capacity failure; credit/same-peer/fitting/blocked/uncertain paths retain their checks; normal pool wins and first success spends the opportunity; reset discards authority. Expected RED is behavioral missing admission.
- [x] Implement minimal gated opt-in/slot selection and unchanged full reply/credit/writer processing. Expected GREEN, all older owners retained until their own receipts.
- [x] Run actual Core/Owner/IRQ suites and functional identity/credit/default-off/ordinary-first/single-use/reset controls. Expected green suites, intentional mutations fail for behavior.
- [x] Commit independently testable policy and binding recovery evidence.

### Task 2: Runtime/view and verified image

**Files:** runtime opt-in, direct panel overlay, actual framebuffer/source tests, notes; private native-elf-bounded-reserve-v1 artifacts.

**Interfaces:** consume Task1 status and existing EFS/ELF/IPA getters; no new I/O/clocks/capabilities.

- [x] Test display absent-evidence RED then implement title and reserve status while retaining current lifecycle evidence. Expected both physical buffers agree and values fit.
- [ ] Build/verify actual selected native ELF, selected stack,304 capability mutations, SDK/NC/archive/loader and boot payload. Expected complete required gates and minimum headroom.
- [ ] Fresh whole-change review, one material fix pass with RED→GREEN if necessary. Commit/push main preserving unrelated remote work; committed source byte-identical rebuild. Expected no material findings and clean integrated main.
- [ ] Finalize hash-bound artifacts and independently rehash. Supply exact manual temporary cold fastboot command; make no physical-success claim.
