# Native flex layout Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans task-by-task. Steps use checkbox syntax.

**Goal:** Real upstream flex geometry, CSSOM mutations and native input, verified in disposable UTM.
**Architecture:** Checked overlays over immutable inline-style parent. Restore real Box and FlexFormattingContext selection, compile pinned upstream algorithm, expand one metadata-checked property policy and generated bindings. Retain real LayoutState/CPU paint.
**Tech Stack:** Freestanding C++ LibWeb/LibJS/WebIDL; Rust TLS; Microkit/VirtIO; Python/QMP.
**Spec:** docs/superpowers/specs/2026-11-30-ladybird-native-flex-design.md

## Global Constraints
- Own experiments/ladybird-native-flex and build/ladybird-native-flex. Preserve all predecessor sources/stages and shared main.
- No saved data, regular VMs, Pixel/Wi-Fi, storage or new authority. Fresh diskless disposable UUIDs only.
-44 longhands (prior27 plus17 named in spec); derive safe shorthands from complete metadata expansion. Existing4096/256/64/32 CSS bounds;8 nested flex contexts maximum before layout.
- No manual test prompts. No commit/push requested. Two normal cold boots and exact cleanup postconditions.

## Review Focus
- Parser, setters, serialization and generated accessors must agree on every admitted property and shorthand.
- Restore actual linked Forms context/Element and retain tree-builder text/anonymous-wrapper handling; never fake geometry.
- Auto/percentage/intrinsic flex children, inline-flex, nested flex and controls must not enter unprovided layout services or fault.
- Nested flex depth must be bounded before any layout; CSS recursion/resource exclusions remain effective.
- Recorder must require normative results/scanouts and verified parent/generated/compile/configuration/cleanup evidence.

### Task 1: Actual flex providers and consistent style bindings
Files: experiments/ladybird-native-flex/{prepare.py,flex_profile.py,flex_limits.h,flex_limits_test.cpp,profile_test.py,inline_properties.inc,build.py,compose.py}.
Interfaces: flex_profile.properties() returns exact44 IDs/names; prepare(stage) emits owned Element/FormattingContext/NativeCSS overlays plus existing guarded parser and expanded bindings; validate(stage) verifies generated inputs/outputs. Inherited fingerprint APIs attest all compiled inputs/output/dependencies.
- [x] Write profile tests for exact44 policy, complete shorthand closure, original provider invariance and precise flex restoration. Write ASan/UBSan bound test accepting8/rejecting9; observe RED missing APIs/files.
- [x] Implement checked overlays and upstream binding generation. Retain all parent declaration/recursion/resource guards; gate nesting before layout. Run host GREEN.
- [x] Compile parent13 units with expanded headers plus FormattingContext, unmodified FlexFormattingContext and NativeCSS. Rebuild configured worker. Strict link/compose; never add catchall missing-symbol stubs. Expected no unresolved symbols and sealed parent/owned inputs.

### Task 2: Actual geometry, pixels, interaction and recovery
Files: fixtures.py,fixture_server.py,painter.cpp,exercise.py,utm.py,acceptance.py and acceptance_test.py in owned source.
Interfaces: result.flex contains normative named booleans; real used-box logs FLEX|BOX|id=...|x/y/w/h feed independent numeric expectations; actual2× scanouts validate colors/positions/dimensions.
- [x] Run same flex fixture retaining immutable parent NativeCSS rejection; observe existing unsupported-display RED and delete exact fixture.
- [x] Add row/column/reversals, wrap/width-mutation rewrap, growth/shrink, alignment/gap/order, min/max and padding/border/box-sizing, nested/inline-flex/text fixtures. Assert real numeric geometry and pixels, not test-generated geometry. Check CSSOM parity and invalid/resource properties remain ignored.
- [x] Add real controls typing/button events, nested8/9 boundary and recovery, unsupported-grid recovery, navigation/Back/Forward and retired-realm/resource GC. Focused guest GREEN; full inherited regressions remain Task3 gate. Development subsets cannot publish acceptance.

### Task 3: Full two-boot verification and one review
Files: record.py,verify.py,README.md; docs/ladybird-native-flex-verification.json.
Interfaces: require_evidence independently requires every predecessor and new result/scanout; recorder verifies every hashed source/artifact and two normal boots with exact fixture deletion.
- [x] Add negative recorder tests for incomplete evidence and inherited stale configuration/source/generated seals; run RED→GREEN.
- [x] Run normal full two-cold-boot suite. Fresh whole-milestone review, then one Important/Critical RED→GREEN fix pass and whole green suites; defer minors transparently.
- [x] Run recorder, inspect hashes/result counts and independently confirm exact UUID/bundle absent. Preserve reviewable uncommitted worktree and ledger; broader port goal stays active.
