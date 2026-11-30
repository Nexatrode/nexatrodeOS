# ELF TX4 IO Work Plan

**Spec:** docs/superpowers/specs/2026-11-29-elf-tx4-io-work-design.md
**Global constraints:** Main explicitly authorized; offline only; preserve current114 delivered artifacts; FIFO validation, grant ordering, credits, retirement unchanged; no added clocks/device IO.
**Review focus:** Failed/blocked writes cannot appear committed; exact receipt freeze/reset and late OPEN remain correct; counter saturation/regression unknown; bounded TX/RX/view omissions explicit; native stack and actual renderer.

### Task1: Replay and passive capture
- [x] Replay real [1,1,0] publication gate and eight genuine owners/returns with representative DEL_CLIENT recipients; do not invent historical deleted IDs.
- [x] RED then GREEN producer/actual adapter/panel tests. Add feature, committed TX hook, pure call snapshots, getter, new panel, parent-source recovery. Compare complete wire/IO on/off.
- [ ] Commit and fresh whole-change review; one RED→GREEN fix pass if required.

### Task2: Verified image
- [ ] Fresh selected Owner/IRQ/Core suites; native build, stack, boot/payload,304capability mutations, pinned SDK/actual NC archive reproduction.
- [ ] Commit/push, byte-identical committed rebuild, source/parent/artifact bindings and verified manifest. Deliver manual cold-fastboot command.
