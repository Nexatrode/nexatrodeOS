# TX4 publication chain implementation plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan inline.

**Goal:** Identify the retained TX4 publication blockers without changing transport decisions.

**Architecture:** Render the existing typed registry target and complete retained control journal. Feature-off restores exact parent sources.

**Tech Stack:** Rust no_std, existing framebuffer renderer, Python/Rust host tests, native Microkit packaging.

**Spec:** docs/superpowers/specs/2026-11-30-tx4-publication-chain-design.md

## Global constraints

Keep FIFO checks, grant ordering and credits intact. Main branch; no device actions. Preserve parent artifacts. No additional observation/storage/clock/IO sites.

## Review focus

- Exact target TX4 versus unrelated ELF writer publication: distinct counter fixture.
- Full 40 headers and explicit producer omissions: dense/short/absent fixtures.
- DEL payload unavailable: unknown metadata rather than envelope control ports.
- High channel IDs, unknown clocks and full-width fields: physical renderer checks.
- Dense-to-sparse redraw: compare both buffers and fresh sparse render.

## Task 1: Focused renderer and verification

Files: new `rust/src/pixel_mpss_tx4_publication_chain.rs`, new `tests/sunfish_tx4_publication_chain_{panel,source}_test.py`, feature in `rust/Cargo.toml`, earliest dispatch in `rust/src/pixel_mpss_elf_writer_receipt.rs`, reversible source helper chain, public guide `docs/sunfish-tx4-publication-chain.md`.

- [x] Write physical renderer fixture with distinct target TX4 counters and all40 headers; observe missing-view failure.
- [x] Implement `RuntimeDomain::show_tx4_publication_chain(&self,d:&Display,owner:&ModemOwner)` and default-off feature/dispatch.
- [x] Pass dense/sparse/absent/unknown/DEL cases and source recovery to 2462e46e. Independently compile wrong-target/truncated-journal/DEL/channel/gate mutants and reject each.
- [x] Run fresh Owner/IRQ/Core suites and complete feature-on/off wire/IO parity.
- [x] Build native, verify packed boot,304capability mutations,SDK/actual NC archive and selected stack budget.
- [x] One fresh whole-change review per skill; one Important/Critical fix pass; record Minor limits.
- [x] Commit/push main, prove committed rebuild byte-identical, finalize and independently rehash all source/image/parent inputs. Deliver manual command only.

Verification: 827Owner+883IRQ+362Core passing; one pre-existing private-byte case ignored in each Owner/IRQ suite. Physical panel and full two-buffer sparse redraw passed; five wrong renderers and deliberate second-buffer corruption rejected. Exact parent/ancestor source recovery and parent renderer passed. Full feature-on/off IO and callback bytes identical. Native packing,304capability counterexamples,SDK/whole loader/report/CapDL reproduction and actual8NC mappings passed. One review, one Important-fix pass, two Minor caveats retained in guide. The delivered private manifest is the final source revision/hash and clean-main delivery gate.
