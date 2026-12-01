# Ordinary Return Work Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans inline.

**Goal:** Expose ordinary I/O counts before buffer return independently of owner timing, without changing checks.

**Architecture:** Pure native cumulative operation counts, four optional snapshots in the existing exact-copy metadata, separate covered-time/all-call rendering. No new clock or I/O.

**Tech Stack:** Rust no_std/native/actual Session+FIFO, Python standalone/physical rendering/provenance, packed Microkit.

**Spec:** docs/superpowers/specs/2026-11-30-ordinary-return-work-design.md

## Task1

- [ ] RED tests for counts across disabled profiling, unavailable clocks/backend, regression/saturation/retention/reset, exact copy/tail/final return, failures/fragments/wrap and both sparse buffers.
- [ ] Minimal new-marked feature/native/helper/model/renderer hooks; pure get/count; exact-parent source reversal.
- [ ] GREEN full Owner/IRQ/Core; current complete shared feature parity; focused negative controls and explicitly inherited unchanged parent evidence.
- [ ] Build native, scoped stack,304 capability/SDK/actual8NC archive; one fresh whole-change review; one Important fix pass.
- [ ] Commit/push main, forced clean-root exact-revision rebuild, seal and independent full-input rehash, manual cold command.

Review focus: all attempts including unprofiled/prearm-only/fault paths count exactly once; no clock/device additions, no double-counting paired barriers; unknown and saturated evidence fails closed; successful final return only; omitted/current token/reset/ID reuse same invariants; time/call validity distinct and phases can overlap; lifetime/retained labels; sparse both buffers; stack budget; inherited normalized proof not presented as freshly compiled.
