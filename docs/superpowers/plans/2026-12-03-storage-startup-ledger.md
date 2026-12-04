# Storage Startup Ledger Implementation Plan

> **For agentic workers:** Execute inline via superpowers:executing-plans. Prior question opt-out and direct-main authorization persist.

**Goal:** capture actual native startup storage identities/vectors and matching reply completions alongside IPA/ELF/WLAN in a verified temporary boot image.
**Architecture:** bounded fixed observational history in Owner; pure server partition lookup and existing decoded request/result/event hooks; read-only native renderer and stack-only promotion construction outline. No Core/FIFO/hardware operation changes.
**Tech Stack:** no_std Rust with fixed memory, actual Owner/FIFO/server fixtures, physical dual-framebuffer fixture, Python provenance and native image audits.
**Spec:** docs/superpowers/specs/2026-12-03-storage-startup-ledger-design.md

## Global Constraints

No device commands. Work on main as explicitly requested; preserve all previous workspaces and sealed parent artifacts. Parent49cf8e55; current verified profile native-fast-startup-outcome-v1. Twelve request records/sixteen total vectors; explicit omissions. No new transport/status/shared-memory IO, hash, scheduling, grant, credit or storage policy. Clear live opaque keys on real completion before receive-intent reuse. Unknown clocks are unknown. Selected stack headroom>=262144; same mapping/capability authority. All inherited changes remain enabled. No allocations after capture construction.

## Review Focus

- Reused incoming intent/opaque handle cannot move an old completion/publication to a new request or mutate a frozen record.
- Queue retries, invalid storage handles and failed/partial copies retain truthful phase/result/chunk/partition metadata without replaying effects.
- More than twelve requests or sixteen vectors, multi-vector requests and omitted records remain explicitly incomplete without corrupting retained identities.
- Missing clocks, unobserved publication before a validated completion, close without receipt and fresh Owner/reset never invent progress.
- Fixed-storage/stack overhead, complete physical rows, exact compiler inputs, inherited negative-control provenance, full protocol stream parity and final packed capability/revision identity are verified rather than inferred.

### Task 1: capture, display and verified image

**Files:** new rust/src/qcom_owner_storage_trace.rs and pixel_mpss_storage_startup_ledger.rs; pixel_mpss_storage_stage.rs; tagged native runtime, qcom_modem_owner.rs, sunfish_linux_rmtfs_owner.rs, sunfish_linux_rmtfs_server.rs, Cargo/display dispatch; new storage Owner cases/physical and source contracts; composed older source contracts; guide; private build/verification controllers.

**Interfaces:** Owner::storage_startup_trace()->&StorageStartupTrace; private Capture accepts an existing RequestHandle/Context/StorageRequest, resolved partition, existing Reply and successful queue/publication/receipt/close events. Server::trace_partition(StorageRequest)->Option<Partition> is pure. RuntimeDomain::show_storage_startup_ledger(&self,&Display,&ModemOwner) consumes only retained observations.

- [ ] Write Owner integration cases and actual renderer expectations first; observe missing-capture behavior fail before implementation.
- [ ] Implement bounded capture and tagged hooks, with phase/result/overflow/reuse/fault/unknown coverage GREEN and parent production inverse checks.
- [ ] Run complete enabled Owner/IRQ/Core/off/model suites; same complete parent/enabled/off streams; functional hook/identity/display negative controls; actual private-data startup replay.
- [ ] Build native ELF; measure actual allocation/construction/display and selected stack budget; produce independent read-only compiler/source proofs and preserve parent image.
- [ ] One fresh whole-task final review; one combined Important RED→GREEN fix pass; ledger all rulings/deferred minors.
- [ ] Commit/push main; clean committed ELF rebuild identity; fresh pack/304capability/SDK/boot verification; immutable seal and independent final check.

Expected: new profile native-storage-startup-ledger-v1/verify-final.py returns all_checks_passed true with no device actions and verified image SHA. Then provide the user the serial-scoped temporary fastboot boot command and settled panel title.
