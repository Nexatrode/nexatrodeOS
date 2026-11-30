# Native Ladybird text selection and caret editing

The persistent goal authorizes continued native Ladybird porting and automated disposable testing. This is the next agent-chosen implementation step, not a claim that the user approved a particular widget architecture. The current native-controls milestone must finish its canonical verification before its source/stage becomes this experiment's immutable prerequisite.

## Result

An admitted text input has real DOM selection state, a visible caret or selected range, horizontal following of that caret, and useful keyboard editing. JavaScript can use upstream selectionStart, selectionEnd, selectionDirection, select(), setSelectionRange() and setRangeText(). Native Left/Right, Home/End, Shift combinations, Ctrl+A, Backspace, Delete and printable input operate on that same state. Readonly fields allow selection but no edits. Disabled or unboxed controls remain outside the input path. Pointer focus continues to work and chooses a caret from actual shaped text geometry.

The storage/network/input authority stays exactly the verified native-controls profile: no saved wallet/chats, regular/data-bearing VM, Pixel hardware/Wi-Fi, shared main checkout/index/branches, clipboard, host font service, POSIX service or Linux guest. Work stays in this isolated worktree, under a new native-selection experiment/stage; no commit or push is requested.

## Engine and platform boundary

Restore the pinned upstream FormAssociatedTextControlElement range algorithms and genuine generated WebIDL bindings, and the HTMLInputElement type applicability helpers they consume. Do not emulate those JavaScript methods in fixture scripts or keep a second frontend selection model. The actual native TextInputBox backend has no shadow text node; adapt the value-setting move-to-end and selection-change repaint boundaries explicitly, preserving upstream events, exceptions, clamping, direction and range modes. Do not fabricate a shadow text node just to bypass absent widget services.

The frontend supplies keyboard/pointer default actions after real DOM events. Beforeinput remains cancelable; reread value, range and focus/document identity after script callbacks. Navigation, detachment or focus replacement must not edit a stale target. A readonly navigation key can change a range but cannot produce beforeinput/input edits. Programmatic value/range changes do not generate user input events. Selection events use the existing real Window/global-task queue; old document tasks must retire safely.

Use the actual Rust Unicode segmentation service and real Gfx glyph runs. Native movement/deletion follows grapheme boundaries, including surrogate pairs, combining marks, CRLF and emoji ZWJ. JavaScript indices remain UTF-16 code units, including intentionally split pairs. Isolated surrogates display as U+FFFD without changing DOM values; a bounded shaped prefix must never end in a dangling high surrogate. No native assertion is acceptable for malformed text supplied by JavaScript.

## Bounds and rendering

Preserve the existing 96-code-unit interactive growth policy, but apply it to the resulting replacement length: replacing selected text is allowed when the result fits; deletion and Ctrl+A replacement of an initially long value remain possible. Programmatic DOM values retain their existing semantics. Grapheme work for an actively edited value is bounded to 65,536 UTF-16 units, with validation before allocation; values beyond the active editing bound must fail recoverably on an operation needing segmentation, rather than trap or silently split a grapheme. Pure range API clamping, select-all and range replacement do not acquire this segmentation bound.

Keep each actual Gfx shaping call at 4,096 units and glyph capacity16,384. A visible editing window around the active endpoint is chosen at grapheme boundaries and follows long values, rather than always painting the beginning. A cluster too large for that window produces a recoverable page error. Memory used for segmentation/window geometry is bounded; no per-keystroke full transcript/document copy or unbounded glyph bitmap work is introduced.

Derive caret and selection geometry from the same computed font, content box, cluster advances and baseline as value glyphs. Interpolate positions inside a ligature cluster where the current font backend provides no GDEF caret data. Keep the selection highlight behind its actual glyphs in control paint order, clipped to both field content and viewport. Horizontal offset belongs to the rooted control/document identity and resets on navigation; neither IDs nor an array index identify selection owners. A steady caret is sufficient; no new animation timer is required. Current forced-LTR painter remains a limitation: this step does not claim bidirectional editing, IME, rich contenteditable, full shadow widgets, password widgets, clipboard or a complete Ladybird display-list renderer.

## Evidence

TDD must cover restored upstream/IDL methods and provider drift; UTF-16 sanitization and actual Unicode grapheme boundaries; shape-window/cluster/selection geometry under ASan/UBSan; range exceptions/modes and events; canceled/reentrant input; readonly/disabled; long values, font/width changes and clipping; pointer hit and keyboard selection; navigation and retired realm cleanup. Use real engine/segmentation/raster components, not a hand-written test tree.

Observe the current native browser's missing range API and malformed/split-surrogate rendering failure in disposable development fixtures before claiming recovery. The final gate needs two full normal cold boots with every predecessor and new normative flag, actual 2× scanout evidence of caret/selection/clipping, all host suites, current compiler/generated/source/configuration/binary hashes and confirmed exact fixture/process cleanup. Partial/focused runs cannot publish acceptance. One fresh whole-milestone review, one Critical/Important fix pass, and explicit deferred-minor/ruling records follow the existing workflow. Keep the overall native browser goal active.
