# Native default controls Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans task-by-task.

**Goal:** Readable, font-sized default text inputs/buttons, actual intrinsic sizing and native interaction without author dimensions.
**Architecture:** Owned checked overlays over verified native-flex. Compile upstream TextInputBox and restore real size reflection/helper methods; generated WebIDL, native UA styles and computed control-value painting use existing DOM/cascade/layout. No replacement layout algorithm.
**Tech Stack:** Freestanding C++ LibWeb/LibJS/WebIDL/Gfx, Microkit/VirtIO, Python/QMP, Rust TLS.
**Spec:** docs/superpowers/specs/2026-11-30-ladybird-native-controls-design.md

## Global Constraints
- Prerequisite: successful native-flex final record and exact disposable removal. Preserve that source/stage; own experiments/ladybird-native-controls and build/ladybird-native-controls.
- Text inputs/buttons only, existing96-code-unit edit limit,45 longhands (44 plus line-height), metadata-complete shorthands,4096-byte inline/value/serialized text,64 declarations,32 CSS-component levels,8 flex containers.
- No saved wallet/chats/regular VMs, Pixel/Wi-Fi/shared main, new authority/storage, manual test prompts, commit or push. Diskless disposable fixtures only.
- Upstream positive input-size semantics and font metrics; default20, positive attribute bound2147483647, set_size(0) IndexSizeError. No invented fixed intrinsic height.

## Review Focus
- Restoring size() must not expose remaining unprovided specialized-input services; display:none/contents and author size/font overrides retain meaningful behavior.
- Huge/invalid `size`, dimensions and font metrics must not cause traps, unbounded allocation, or rasterization beyond the content/viewport clip.
- UA defaults must use real cascade precedence; old controlled-fixture resets must not mask absence of defaults in new tests.
- Value/focus painting must retain stable flex order and actual computed font/color/content origin; Tab remains DOM order, disabled/readonly honored.
- Full evidence must include predecessor regressions and new unstyled cases, two normal boots, exact compile/generated/configuration/scanout hashes and confirmed cleanup.

### Task 1: Upstream intrinsic sizing, size reflection and native UA
Files: experiments/ladybird-native-controls/{prepare.py,controls_profile.py,profile_test.py,control_ua.h,build.py,compose.py}.
Interfaces: properties() returns exact45 IDs/names; prepare(stage) emits checked input/FormattingContext/NativeCSS overlays, inherited flex/parser/style overlays and generated bindings including HTMLInputElement.size. validate(stage) attests all generator inputs/outputs; inherited fingerprint APIs attest real compiler dependencies and link outputs.
- [x] Write RED host tests for45-property policy/shorthand closure, upstream input size/getter/setter/is_single_line selection and source invariance. Verify generated size and lineHeight accessors; reject provider drift.
- [x] Implement owned generation. Restore actual pinned size/getter/setter/is_single_line and text-input sizing helper; use upstream TextInputBox for admitted native text controls. Native host has no shadow-tree widget backend, so this box provides the font-derived primitive field geometry. Set size-change invalidation through existing conservative style/layout path. Keep unsupported input types gated.
- [x] Generate native UA defaults with supported physical border/padding declarations, light theme input white/#23374f, button #e8eef6/#23374f, border #8d9ca8 and readable disabled colors. Input content-box, button border-box; author-origin declarations win. Keep UA under4096 bytes/32 rules and native stylesheet budgets unchanged.
- [x] Rebuild inherited16 owned units plus actual HTMLInputElement implementation/binding and upstream TextInputBox, plus the owned raster and checked native-font provider, along with all changed generated-header users. Strict link/compose and parent/generated/compile seals PASS without catchall stubs. Restore pure upstream methods when new dependencies surface.

### Task 2: Computed text paint and actual default-control tests
Files: control_metrics.h,metrics_test.cpp,raster.c,raster_work.h,raster_test.py,raster_test.c,painter.cpp,fixture_server.py,fixtures.py,exercise.py,utm.py,runtime_utm.py,runtime_test.py,acceptance.py,acceptance_test.py.
Interfaces: content/viewport clip intersection helper returns bounded CSS rectangle; captured controls carry real content origin, current font metrics and foreground. Actual value glyphs/focus stay in control paint command order. result.controls contains normative true flags and actual scanout hashes.
- [x] Add RED clipping-boundary tests under ASan/UBSan (negative origin, partial/offscreen/empty and extreme finite rectangles); implement intersection before pixel conversion. Derive control text position/font/color from real used layout/computed style and Gfx shaping; never copy value/keystrokes to automatic diagnostics.
- [x] Add disposable current-browser RED for unstyled input geometry/readability. Own fixtures must have no author width/height/padding reset in these cases. Observe actual failure and exact deletion before GREEN acceptance.
- [x] Test default20/size10/dynamic30 widths against independent zero-glyph and line-height metrics; invalid attributes, size0 exception and huge values; font/line-height mutation, author widths/heights/padding/borders/box sizing/colors; inline/block/flex placement and text clipping. Assert actual used geometry and2x scanout pixels.
- [x] Test actual typing, button activation, focus/Tab, disabled/readonly, overlap ordering, navigation/history and retired-document cleanup. Only owned wrapper CSS explicitly normalizes author-sized controls in inherited geometry fixtures; test new unstyled/default pages independently. Focused GREEN cannot publish final acceptance.

### Task 3: Full verification and one final review
Files: verify.py,record.py,README.md; docs/ladybird-native-controls-verification.json.
Interfaces: independent require_evidence requires every predecessor/new flag and scanout. Recorder rejects development/stale or incomplete results and verifies exact source/compile/generated/configuration/scanout hashes and cleanup. Runtime-only automation additionally binds the installed UTM binaries, explicit command authority, process exits and unregistered UUID/bundle removal.
- [x] Add negative acceptance tests for missing controls flags/scanout and stale provenance/configuration; RED→GREEN. Run whole host suite.
- [x] Two normal cold boots with complete predecessor+controls suite. One fresh whole-milestone reviewer; one Critical/Important RED→GREEN fix pass and whole green suites. Record/defer minors and make explicit rulings for set-aside behaviors; no redundant re-review.
- [x] Run recorder, inspect exact evidence and independent UUID/bundle absence. Preserve reviewable uncommitted worktree/ledger and protected data; broader Ladybird goal stays active.
