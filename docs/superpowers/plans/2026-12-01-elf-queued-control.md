# ELF queued control implementation plan

> Execute inline using superpowers:executing-plans.

**Goal:** expose the already recorded queued ELF writer/control sequence beside its actual gates.
**Architecture:** pure display overlay on existing between-writer projection, exact parent source reversal.
**Tech Stack:** existing Rust native renderer and Python physical framebuffer fixtures.
**Spec:** docs/superpowers/specs/2026-12-01-elf-queued-control-design.md

## Global Constraints

Main only. No device commands. Preserve artifacts. No new state, I/O, observer/clock/scheduling changes; FIFO/grant/credit/fault boundaries unchanged. Full32-bit widths/unknown handling and explicit bounded omissions. Selected stack≥262144, excludes unlisted/indirect/TLS.

## Review Focus

- Aggregate gate snapshots must actually belong to ELF, not predecessor3/4.
- New labels/rows must not erase or truncate any16writer/16preRX/24postRX records in either framebuffer.
- Admission projection omissions distinguish no trace/empty trace/hidden older snapshots and typed65535.
- Parent source reversal covers all Rust; native leaf closure preserves existing runtime policy.
- Timing counters are sampled observations; no continuous eligibility or physical acceptance assertion.

### Task 1: Display and verify queued control context

- [ ] Write actual panel test; run before implementation. Expected: functional assertion fails in old projection.
- [ ] Implement pure leaf and overlay; run panel/source plus parent tests. Expected: physical dense/sparse/unknown/full-width cases pass, all parent Rust recovered.
- [ ] Compile all host suites and enabled policy comparisons; compile native, check stack. Expected:2218passes, exact current enabled on/off transcripts, selectedheadroom≥262144.
- [ ] One fresh source reviewer on immutable inputs. Resolve Important findings in one pass; report all Rulings and deferred minors.
- [ ] Pack/audit/verify image, commit/push main and clean byte-identical native rebuild. Expected:304capability negatives, SDK reproduction, parent preserved, manifest hashes independently valid. Final task-done: python3 .cache/sunfish-native-wifi/private/native-elf-queued-control-v1/verify-final.py.
