# Skip ELF Startup Implementation Plan

> Execute inline using superpowers:executing-plans; prior question opt-out persists.

**Goal:** expose retained startup ordering and raw TFTP exchanges on the faster peer-skip baseline.
**Architecture:** pure projection; new feature/dispatcher/view; no observer or protocol change.
**Tech Stack:** Rust display, existing scoped DTOs, physical two-framebuffer and source-inverse tests.
**Spec:** docs/superpowers/specs/2026-12-02-skip-elf-startup-design.md

## Global Constraints

Main; no device commands; preserve artifacts/workspaces. No new observations, clocks, IO, storage or transport decisions. Replace only rows5–13; all other data rows retain pixels.8raw parsed TFTP rows RX-first thenTX; source/view omissions explicit. Full32bits and unknown/clockless values preserved. Selected stack>=262144with existing exclusions,127parent artifacts unchanged. One fresh final review and one combined Important fix pass, no re-review.

## Review Focus

- Wrong target/scope must not be labeled transaction4; actual tuple and availability preserved.
- Raw TFTP parse cannot imply dispatch/acceptance or merge independent clocks; field and grouping labels documented.
- RX/TX source omissions distinct from view truncation; first8 plus counts, no silent drops.
- Absent, clockless and high-bit fields must render/clear correctly on both buffers.
- New display code must not call transport/counter APIs or hide stack growth; exact source recovery and fresh native audit.

### Task 1: retained startup projection and verified image

**Files:** rust/src/pixel_mpss_skip_elf_startup.rs, tagged Cargo/dispatcher hooks; tests/sunfish_skip_elf_startup_panel_test.py, tests/sunfish_skip_elf_startup_source_test.py and composable parent source checker; docs/sunfish-skip-elf-startup.md.
**Interfaces:** RuntimeDomain.show_skip_elf_startup(&Display,&ModemOwner), only existing immutable DTOs.

- [x] Physical fixture functional RED, then pure view/feature/dispatcher GREEN and display mutants rejected.
- [x] Source inverse and all full host/model suites/16normal/state/parentstreams GREEN; native build/selected stack PASS.
- [x] One fresh final review and one Important fix pass; rulings/minors recorded.
- Final delivery gate: package/304capability cases/SDK, commit and pushmain, clean committed ELF identity, preserve127parent artifacts, seal and independent final proof before manual cold-fastboot command.
