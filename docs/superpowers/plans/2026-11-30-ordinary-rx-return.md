# Ordinary RX return implementation plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans inline.

**Goal:** Capture ordinary receive/return costs outside3→4 overlap without altering transport behavior.

**Architecture:** Reuse existing cost matrix; add bounded metadata/current-copy token; hooks at existing normal peek/consume/successful Session write boundaries; independent borrowed view.

**Tech Stack:** Rust no_std, actual Session/Adapter/FIFO, physical framebuffer, Python provenance and packed-image audits.

**Spec:** docs/superpowers/specs/2026-11-30-ordinary-rx-return-design.md

## Constraints and review focus

Parent172immutable; main/integration authorized, manualdeviceonly. Full source reversal, no new clock/IO/timing enable. Parent extra-turn/credit/grant/error/guarded budgets identical. Exact physical-tail token and final-data return identity, no fragment/reuse/saturation ABA. Matrices and metadata align after omissions; legacy narrow cost semantics disabled only under new leaf. Unknown clocks/counters/metadata explicit; full two-buffer sparse redraw and scoped stack audit.

## Task1

New ordinary metadata model, passive FIFO helper/view and model/adapter/sharedparity/physical/source tests. Marker-only existing hooks, initialization/reset, feature/dispatcher, old cost hook/test selection and Owner getter. Guide docs/sunfish-ordinary-rx-return.md.

- [ ] Model and no-overlap actualFIFO RED, minimal hooks GREEN; fault/fragment/reset/wrap/retention classes.
- [ ] Shared complete on/off transcripts, pure native getters, renderer RED/GREEN, source reversal, current mutants/full suites.
- [ ] Native/304cap/SDKactualNC/scopedstack; one whole-change review and one Important fixpass.
- [ ] Commit/main sync/push; forcedisolatedrootcompile, sealedmanifest/independentrehash, exact coldcommand.
