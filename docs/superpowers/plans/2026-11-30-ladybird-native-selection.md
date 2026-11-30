# Native Ladybird selection Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Continuous native execution is already authorized; do not ask the user to run disposable tests.

**Goal:** Real upstream text-control selection APIs plus visible caret/selection and native range editing.
**Architecture:** A new owned native-selection overlay over the immutable, finally verified native-controls engine. Restore actual range methods/IDL and adapt its native TextInputBox boundary; frontend events/default actions, Unicode segmentation and computed glyph geometry consume the same DOM state.
**Tech Stack:** Freestanding C++/LibWeb/LibJS, Rust Unicode/shaping service, existing CPU raster, Microkit/VirtIO, Python and installed UTM runtime.
**Spec:** docs/superpowers/specs/2026-11-30-ladybird-native-selection-design.md

## Global Constraints
- No saved data/regular VM/shared main/Pixel/Wi-Fi changes or commit/push. Preserve backup branches and all current uncommitted milestones.
- Existing isolated worktree; own experiments/ladybird-native-selection and build/ladybird-native-selection. Wait for final native-controls verification before copying/consuming that prerequisite; never mutate ancestors.
- Preserve 96-unit interactive growth policy; actual edited grapheme work max65,536 UTF-16 units, shape calls max4,096 and16,384 glyphs, fonts4..96. Pure DOM range operations do not use the segmentation bound.
- Same authority as controls; no clipboard/IME/POSIX/new network authority. Preserve documented LTR backend limits, real DOM indices/exceptions and bounded memory.
- Two complete normal cold boots, current seals/scanouts, all host tests and exact process/fixture cleanup. No focused run publishes acceptance.

## Review Focus
- beforeinput/selection handlers mutate value/range, detach, focus elsewhere or navigate: no stale edit, bounds error or old-document callback.
- Script values include split/isolated surrogates, combining sequences, ZWJ and long clusters: preserve DOM values, safe rendered replacement, no trap or incorrect native grapheme deletion.
- Author font/padding/border/flex/width changes: caret/highlight/value share real geometry and paint order; no offscreen raster allocation.
- Duplicate/absent IDs, readonly/disabled/hidden inputs and navigation: root identity governs state; selection and edit authority stay distinct.
- Pure upstream range APIs, native user edits and queued events differ: clamping, exceptions, modes, event order and canceled operations remain correct.

### Task 1: Genuine range APIs and safe Unicode service
Files: new prepare.py, selection_profile.py, profile_test.py, unicode/ Cargo sources/tests, build.py, compose.py and thin parent import helpers in experiments/ladybird-native-selection.
Interfaces: selection_profile.prepare(stage)/validate(stage) generate checked real HTMLInputElement/FormAssociatedElement/IDL overlays. NativeEditing::boundaries accepts a UTF-16 view and produces validated u32 offsets through the actual Rust service or a recoverable error. Existing shaper ABI/bounds remain unchanged; a new editing-boundary entry point admits65,536 units.
- [x] Write profile/provider-drift and real Rust Unicode tests RED, then implement restoration and safe U+FFFD shaping with stable UTF-16 cluster offsets. Preserve licensing and pinned dependencies; no live downloads or catchall stubs.
- [x] Restore actual upstream selection getters/setters/select/setSelectionRange/setRangeText and type applicability methods. Retain task events; explicitly adapt absent native shadow paint/value move-to-end boundary and generated bindings. Strict link restores any newly genuine pure dependency.
- [x] Add independent fixture assertions for code-unit clamping/null/direction/range modes, invalid start>end exceptions, SameObject/value semantics, queued select/selectionchange, no input event on script changes, and surrogate DOM preservation.
- [x] Demonstrate native baseline RED for missing range binding and malformed/split-surrogate render in disposable development mode, with exact cleanup. Build all own/changed-header users and real Unicode archive, strict link/compose and source/generated/compiler seals.

### Task 2: Caret geometry and native editing
Files: selection_metrics.h/selection_metrics_test.cpp/metrics_test.py, painter.cpp, forms.inc, fixtures.py in the owned experiment.
Interfaces: bounded grapheme/window/cluster geometry consumes actual UTF-16 ranges and Gfx advances; frontend default actions call restored DOM range methods and expose no duplicate selection state. Actual control roots carry only horizontal view state and active document identity.
- [x] Write sanitizer RED tests for reversed/empty ranges, cluster spans/ligatures, offscreen/intersected geometry, surrogate-safe windows and extreme lengths; implement helpers and run GREEN.
- [x] Add actual DOM keyboard names and range defaults for arrows/Home/End/Shift/Ctrl+A/Backspace/Delete/typing, preserving event cancellation and applying96-unit limit after replacement. Test combining/ZWJ/surrogate deletion, readonly selection, canceled/reentrant mutation/focus/navigation and repeat/key-up behavior.
- [x] Paint actual shaped value window, clipped highlight and steady caret from computed font/baseline and rooted identity; horizontal following and pointer caret placement use the same geometry. Test actual scanout for narrow/long fields, font/width changes, author padding/flex/order, duplicate IDs and offscreen focus.
- [x] Run focused native tests and cleanup, including navigation/GC and input handlers that detach or navigate. Development evidence cannot satisfy final acceptance.

### Task 3: Complete native acceptance and handoff
Files: owned exercise.py, fixture_server.py, acceptance.py/acceptance_test.py, runtime_utm.py/runtime_test.py, utm.py/harness_test.py, verify.py, record.py, README.md; docs/ladybird-native-selection-verification.json.
Interfaces: result.selection contains every normative API/edit/geometry/recovery flag; independent require_evidence additionally requires every predecessor flag and actual scanout. Record binds full provenance and exact disposable cleanup.
- [x] Add RED negative evidence gates for missing flags/scanouts, stale Unicode/archive/generated/configuration/source hashes, focused runs and incomplete cleanup; implement GREEN. Use the proven runtime boundary and failure capture; retain original failure on capture errors.
- [x] Run the full host suite and two complete normal native cold boots. Inspect actual scanout and logs for range API behavior, keyboard/pointer edits and highlight/caret clipping; no native failure/monitor fault or stale callback may be hidden.
- [x] One fresh complete owned-source review; classify findings, one Critical/Important RED→GREEN fix pass plus whole green suites. Record all deferred minors and rulings; no repeated re-review.
- [x] Run recorder, inspect actual evidence/config/commands/hashes and process/UUID/bundle absence. Leave changes reviewable and uncommitted, preserve the worktree/ledger and keep the full browser goal active.
