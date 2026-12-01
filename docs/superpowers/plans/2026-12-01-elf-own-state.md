# ELF own-return state plan

Execute inline using executing-plans. Spec: docs/superpowers/specs/2026-12-01-elf-own-state-design.md. Base6f83e936, permanent main, no device commands. Preserve previous artifacts.

## Review Focus

Passive first gate4 state must bind the exact operational request, distinguish every false conjunct and retain original intent after migration. It cannot affect arbiter choices or use observations as authority. Freeze/reset and partial/uncertain writer behavior remain unchanged. Display must account for producer and projection omissions, distinguish absent/zero and unknown clocks, and preserve physical header widths and DEL_CLIENT payload identity. Admission sequence and timestamps are not a continuous history when records are omitted. Native stack/package/hash verification and handset timing remain independently scoped.

### Task 1: Capture exact rejection, combine admission context, verify next image

- Write failing producer tests around real admitted Session prefix plus on/off complete wire/I/O schedules; observe RED then implement passive hook/getters/reset.
- Write failing actual two-buffer renderer tests; implement compact first/last admission/exact-state overlay with explicit writer display omissions, preserve prior journals.
- Run all suites/current enabled tests/on-off replay/pixel/source checks, fresh controls and117inherited origins. Build native/scoped stack. One fresh final source review then one Important fix pass.
- Package304/SDK8NC, commit/push main, clean committed byte-identical rebuild, sealed source/evidence/artifacts and independent full hash proof. Give exact cold-fastboot command only when ready.
