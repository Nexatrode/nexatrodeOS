# Ladybird Browser Storage Compaction Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Reclaim browser profile log space with copy-on-write snapshots while preserving the last committed profile and preventing deterministic AEAD nonce reuse after resets.

**Architecture:** Split the new browser extent into two equal banks. Ladybird's current adapter serializes the whole browser profile per mutation, so each profile commit writes a complete snapshot at slot zero in the inactive bank and changes authenticated metadata only after all records are flushed. Before record encryption, metadata durably advances a monotonic generation high-water mark; after a reset, a retry reserves a strictly higher range. Existing one-bank geometry remains readable and cannot use the added bank unless the planner proves the extra extent does not overlap live history.

**Tech Stack:** Rust `no_std` vault, authenticated vault records, Microkit IPC, Python disposable UTM harness.

**Spec:** `docs/ladybird-native-storage-service.md`

## Global Constraints

- Keep browser storage in a dedicated Browser authority and never reuse Messages, Notes, or Wallet file IDs.
- Preserve the last metadata-visible snapshot until the new bank is fully written and committed.
- Never reuse a namespace/generation deterministic nonce for changed plaintext, including after interrupted writes.
- Reject layouts that overlap existing chat history; do not migrate or write user disks as part of the experiment.
- Keep this feature opt-in and use only marked disposable UTM disks with test-only keys.
- Leave saved wallet/chat data, regular UTM VMs, and Pixel Wi-Fi work untouched.

## Review Focus

- Power loss during generation reservation: retry must not reuse a nonce with different metadata.
- Power loss during data fragments: old snapshot remains visible and next attempt reserves a fresh range.
- Power loss after data commit but before metadata switch: old bank remains active.
- Legacy one-bank metadata and records: continue reading without treating history as bank space.
- Existing chat history in newly reserved bank area: fail closed before the first write.

---

### Task 1: Banked layout and metadata compatibility

**Files:**
- Modify: `rust/src/vault_layout.rs`
- Modify: `rust/src/vault_file.rs`
- Test: existing Rust unit modules in those files

**Interfaces:**
- Add `BROWSER_BANK_BLOCKS`, `BROWSER_BANK_COUNT`, `browser_bank_range(bank)`, and `browser_metadata_block(slot)` to `BrowserVaultLayout`.
- Extend `FileMetadata` with browser-only active-bank and generation-reservation state; non-browser files retain their existing encoding.
- Version-1 BrowserStorage metadata decodes as the existing one-bank layout; version 2 authenticates the selected bank.

- [x] Add tests for two disjoint 1,280-block banks, legacy bank mapping to the old tail extent, and insufficient/non-overlapping geometry.
- [x] Add metadata round-trip tests for legacy and version-2 browser bank selectors while proving other file IDs preserve their old length encoding.
- [x] Implement bank geometry and backward-compatible metadata encoding/decoding.
- [x] Run the focused Rust tests and check legacy file metadata fixtures.

### Task 2: Reserved generation ranges and inactive-bank commits

**Files:**
- Modify: `rust/src/browser_storage_record.rs`
- Modify: `rust/src/vault_disk.rs`
- Test: `rust/src/browser_storage_record.rs`

**Interfaces:**
- `BrowserLogStore::append_base_slot` chooses slot zero for a full browser-profile snapshot.
- `reserve_generations(record_count, minimum_generation)` persists a high-water mark before the record range is encrypted.
- `commit_visible_slots` changes the authenticated active-bank selector only after snapshot data and commit record are flushed.

- [x] Add a two-bank in-memory log test proving a new snapshot writes at slot zero in the inactive bank while the current bank stays readable.
- [x] Add tests for generation reservation, aborted append, retry after reservation, and retry after a partially written snapshot; assert all newly encrypted records use fresh generations.
- [x] Implement reservation metadata, inactive-bank writes, and atomic bank switching.
- [x] Run focused Rust tests including older one-bank append/recovery cases.

### Task 3: Safe activation and legacy handling

**Files:**
- Modify: `rust/src/vault_disk.rs`
- Modify: `rust/src/vault_file.rs`
- Add: `rust/examples/browser_storage_legacy_fixture.rs`
- Modify: `experiments/ladybird-native-network-next/storage_runtime_e2e.py`
- Test: Rust vault layout/metadata tests and `experiments/ladybird-native-network-next/system_compose_test.py`

**Interfaces:**
- `ensure_browser_layout_activated` accepts a fresh empty dual-bank extent or a valid existing version-2 extent.
- A legacy single-bank profile stays readable at the old physical tail. The second bank is enabled only if the newly reserved range and relocated history sequence area are zero; otherwise the operation is denied without writing.

- [x] Add a host-side fixture generator that writes authenticated V1 browser metadata and committed profile records with the disposable test key; validate the generated blocks before disk seeding.
- [x] Add a staged-bootstrap fixture that authenticates the uncommitted empty V2 selector and validates the browser bank remains empty before disk seeding.
- [x] Add disposable disk offset and orchestration checks for the legacy bank, metadata block, fixture requirement, and occupied-bank disk hash.
- [x] Add an interrupted-bootstrap cold-boot runner path that requires a first write and recovered profile markers.
- [x] Run disposable UTM activation with a valid V1 profile and clear extra bank, then verify read, upgrade, and cold-reopen.
- [x] Run disposable UTM activation with a valid V1 profile and occupied extra bank, then verify read, write denial, and an unchanged disk hash.
- [x] Run disposable UTM activation with a valid V1 profile and occupied relocated history-sequence block, then verify read, write denial, and an unchanged disk hash.
- [x] Run disposable UTM activation from staged empty metadata and verify promotion, first write, and cold recovery.
- [x] Layout/metadata host tests cover legacy mapping and reject insufficient or overlapping geometry before any write.
- [x] Implement version-aware activation, old-tail mapping, and fail-closed overlap checks.
- [x] Run Rust layout/metadata tests and system composition checks.

### Task 4: Disposable cold-boot compaction recovery

**Files:**
- Modify: `experiments/ladybird-native-network-next/cookie_js_prepare.py`
- Modify: `experiments/ladybird-native-network-next/storage_runtime_e2e.py`
- Modify: `experiments/ladybird-native-network-next/storage_bridge_profile_test.py`
- Modify: `docs/ladybird-native-storage-service.md`
- Add: `docs/ladybird-native-storage-compaction-verification.json`

**Interfaces:**
- The marked disposable image initializes the version-2 dual-bank extent on a blank disk.
- The blank disposable disk initializes the version-2 dual-bank extent; the cold-boot fixture records reuse and recovery of metadata-visible snapshots.

- [x] Add test-only reset injection after reservation, during snapshot fragments, and before metadata visibility commit; verify the previous committed value after each restart.
- [x] Write repeated snapshots into alternating banks and recover the newest metadata-visible profile over three disposable cold boots.
- [x] Add a successful update after each injected interruption and verify it becomes visible only after the metadata bank selector switches.
- [x] Add disposable UTM coverage for denying a fresh layout when the proposed extra bank contains nonzero data; confirm the disk hash is unchanged and the run stays off regular VMs. Direct legacy-metadata/history activation cases are verified in Task 3.
- [x] Build the source-owned disposable vault and browser candidate and run the cold-boot sequence on a generated marked test disk.
- [x] Record the loader hash, boot count, corruption behavior, and explicit limitations in the verification JSON and storage notes.

### Task 5: Final source and runtime review

**Files:**
- Review only the files listed above; no unrelated workspace cleanup.

- [x] Run focused Rust unit tests, Python composition/profile checks, Python compilation, and `git diff --check` for scoped files.
- [x] Verify the runtime fixture used a generated disposable disk and test-only key, and the evidence JSON pins the exact loader hash.
- [x] State legacy-profile handling and remaining activation/power-fail limitations accurately; do not claim production migration, OS-lock eviction, or power-fail hardware guarantees.
