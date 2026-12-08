# Durable Wi-Fi Storage and ELF Phases Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans.

**Goal:** Separate required Wi-Fi inputs/evidence from disposable cache and deliver the next verified cold-boot diagnostic.
**Architecture:** Tracked storage CLI plus immutable digest-addressed release closure and compatibility links; bounded exact-ELF native phase observer using existing validation stages.
**Tech Stack:** Python filesystem/integrity tests, Rust no_std/native checked fixtures, dual-frame renderer, sealed SDK image pipeline.
**Spec:** docs/superpowers/specs/2026-12-07-wifi-durable-storage-elf-phases-design.md

## Global Constraints
Main/push/preserve authorized. BASE c97223762920f3fb6561847ebaf4a8f8078842ba. No device commands. Preserve original0251072a image and release bytes; private inputs never committed. No deleted cache or source objects may be silently accepted. FIFO, grant, credit, validation/fault/lifecycle/order remain intact. New measurement has additional_existing_clock_reads=True, transport_policy_changed=False. Selected stack at least262144bytes under existing exclusions. Preserve all original review snapshots/workspaces.

## Review Focus
- Interrupted relocation and unexpected existing paths must never overwrite user data or create escape links.
- Cache removal/current source changes must not invalidate archived objects or masquerade as fresh verification.
- Wrong generation/request, reset, fault or incompatible clocks must not expose valid-looking ELF phase data.
- Both framebuffer expectations must be independent of production glyph drawing, including unknown/high-width values and late title overwrite.
- Complete current protocol/native/SDK/source/proof controls remain mandatory after path migration; no stale/copied proof can count as fresh.

### Task 1: Durable inputs and archival integrity
**Files:** create platforms/sunfish/wifi-workspace.py, tests/sunfish_wifi_workspace_test.py, docs/sunfish-wifi-workspace.md; modify .gitignore. Private registry/snapshots under .wifi.
**Interfaces:** CLI `prepare`, `snapshot PROFILE`, `verify-snapshot INDEX`, `status`; durable `.wifi/{inputs,toolchains,evidence,releases,objects}`; fixed relocation registry and legacy aliases.
- [ ] Write real temporary-filesystem tests for cache deletion/recreation, interruption, idempotence, conflict, escaping links, missing/changed objects, stale digest, original source changes and private ignore policy. Watch missing implementation RED.
- [ ] Implement bounded path-validated atomic relocation, resumable journal, compatibility preparation and exact digest-addressed closure snapshot/verification. GREEN all tests, including independently known hashes.
- [ ] Snapshot restored last release before moving, relocate actual required trees, verify objects and originals, run current dependency inventory. No historical rewrite or deletion.
- [ ] Commit tracked CLI/tests/docs and task-done against storage tests plus actual snapshot verification.

### Task 2: First-ELF validation phases and durable release
**Files:** new rust/src/pixel_mpss_elf_validation_phases.rs; modify Cargo, qcom_glink_fifo, qcom_fifo_elf_receipt, qcom_modem_owner, sunfish_mpss_linux_transport_native, pixel_mpss_elf_checked_sample_costs/writer_receipt; new model/native/source/panel tests, existing inverse fixtures; guide docs/sunfish-elf-validation-phases.md; private .wifi/releases/native-elf-validation-phases-v1 controllers.
**Interfaces:** cfg-gated Io `elf_domain_begin`, `elf_domain_finish`, `elf_domain_costs`; Owner readonly `elf_domain_costs`; reuse RegistryDomainCosts, exact existing ELF watch and native stage clocks.
- [ ] Write lifecycle/phase capture tests: prearm absent, real arm, partial stages, failure result/quarantine, incompatible clock, freeze exact request, duplicate/unrelated receipt, reset/absent watch, overflow/zero/unknown. Watch intended RED.
- [ ] Implement first-ELF bounded native phase capture with unchanged action and fault ordering. Compare observed/unobserved full I/O and result streams; GREEN models/actual adapters and exact source inversion.
- [ ] Selected independent two-frame panel tests pin32bins/OTHER/phase6/envelope3/flags/coarse4/TXomits/24RX/receipts/live outcome fields and unknown widths/title. Functional compiled mutations must reject.
- [ ] Generate new durable release controllers from unchanged parent, native compiler targets in disposable cache, all required persistent proofs in release. Bind durable storage archive proof in both final consumers; test cache-independent required inputs and malformed archival proof rejections.
- [ ] Fresh whole suites/streams/negative controls, stack/codegen, SDK8NC/304capability/package, clean committed rebuild; freeze review inputs, one fresh final reviewer, one combined Important fix pass; preserve originals and record deferred minors/rulings.
- [ ] Push main, canonical seal, independent final verification0, task-done; provide exact temporary cold-fastboot command only after all gates pass.
