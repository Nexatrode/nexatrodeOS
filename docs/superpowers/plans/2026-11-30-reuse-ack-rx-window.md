# Reuse ACK RX window implementation plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans inline.

**Goal:** Explain blocked ACK opportunities and avoid backend revalidation of an optional ACK already vetoed by known RX backlog.

**Architecture:** Bounded scalar watch, actual-selected-ACK cache veto inside the one ordinary Owner follow-up, existing normal RX-header hook, separate borrowed renderer.

**Tech Stack:** Rust no_std, actual Session/Adapter/FIFO, physical renderer, Python source/packing checks.

**Spec:** docs/superpowers/specs/2026-11-30-reuse-ack-rx-window-design.md

## Global constraints

Default off; same full checks for empty/unknown RX and all actual writes. No new peeks/IO/clock calls. Exact target, one follow-up and Owner/group accounting preserved. Main; manual device only; immutable parent.

## Review focus

- Cached veto applies only to actual selected positive reused ACK in the extra context, preserving credit/DATA/negative ACK paths.
- Empty/unknown cached state and late RX retain full checked-writer boundaries; no false success.
- First physical RX cursor identity cannot rebind on wrap/mismatch; unknown DEL payload stays unknown.
- Watch reset/error/retention/saturation and full two-buffer sparse redraw cannot leave stale evidence.
- Owner extra counts and guarded4-attempt groups stay correct.

## Task1: Selected-ACK veto and bounded evidence

Files: new rust/src/qcom_reuse_ack_rx_trace.rs scalar model; new qcom_fifo_reuse_ack_rx.rs Adapter observation/context; marker changes in qcom_glink_fifo.rs and qcom_modem_owner.rs; new pixel_mpss_reuse_ack_rx_window.rs and dispatcher; feature Cargo.toml. New tests/sunfish_reuse_ack_rx_cases.rs included in existing actual FIFO module, model/source/physical tests and ancestor strip chain. Guide docs/sunfish-reuse-ack-rx-window.md.

- [x] Actual FIFO cached-veto IO equality RED before behavior change.
- [x] Implement watch, selected-record veto and renderer; GREEN including continuation/late/credit/error/reset/wrap/overflow/unknowns and accounting.
- [x] Current negative controls, strict feature-off recovery, full suites/named parity.
- [x] Native and packed304/SDK/archive/scopedstack checks.
- [x] One whole-change reviewer, one Important fixpass; note Minor limits.
- [ ] Final commit/push/forced isolated compile and immutable manifest/independent rehash; exact cold command.
