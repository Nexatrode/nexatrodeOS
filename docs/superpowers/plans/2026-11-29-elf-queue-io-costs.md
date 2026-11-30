# ELF Queue and IO Costs Plan

**Spec:** docs/superpowers/specs/2026-11-29-elf-queue-io-costs-design.md
**Global constraints:** main explicitly requested; manual Pixel workflow; preserve113parent artifacts. No new clocks/device operations or protocol/check changes.
**Review focus:** exact watch identity/freeze/reset; positive/missing/saturated/regressed counter snapshots; map all six detail and two domain categories correctly; full writer field widths, synthetic/no-callback marker and omissions; no packet-count inference from mixed category3; framebuffer/native stack.

### Task1: Offline replay and diagnostic
- [x] Reconcile captured counts and inspect existing slow/fast writer replays; record what remains unknowable from9863.
- [x] RED→GREEN actual-adapter snapshot/freeze/fault tests, producer/delta and physical panel tests; add marked default-off feature and pure getters. Existing writer trace is reused.
- [ ] Fresh whole-change review; one fix pass for Important/Critical; full selected suites and wire/IO parity. Commit.

### Task2: Verified image
- [ ] New isolated private profile; native build, stack, boot/payload,304capability mutations and complete pinned SDK/actual NC archive reproduction.
- [ ] Committed-source byte-identical rebuild, clean/pushed main and bound manifest; independent artifact/source/parent rehash. Deliver manual cold temporary fastboot command.
