# Native Ladybird selection experiment

Owned overlay over the immutable verified native-controls profile. The actual upstream FormAssociatedTextControlElement algorithms and generated HTMLInputElement bindings own selection state. Native keyboard/pointer defaults consume that state, actual Rust Unicode grapheme boundaries and real Gfx glyph advances.

Supports range APIs, Left/Right/Home/End, Shift selection, Ctrl+A, replacement, grapheme deletion, readonly selection, cancelable beforeinput, reentrant value/range/focus/document changes, clipped selection/caret and bounded horizontal windows. Active font/width changes follow the caret without requiring a focus change. Programmatic DOM range changes preserve the existing horizontal view, matching the pinned engine’s UI-only scroll policy. Per-control view caches use rooted DOM identity, prune detached/unboxed owners and clear on navigation; values and selection are not duplicated.

Activation and focus admission are revalidated after callbacks and fresh layout; detached, unboxed or retired targets cannot receive later default dispatches.

The optional clipboard tail of selectionchange dispatch is omitted explicitly because this profile has no clipboard capability. Genuine queued/coalesced events remain. HTMLElement focus/blur WebIDL bindings route to the admitted input/button native backend; this is not the upstream nested-frame/shadow focus service.

Limits: fonts4..96px;4096 UTF16 units per shape call;65536 units for active grapheme work;96-unit resulting interactive growth;16 controls. DOM range methods keep code-unit semantics. Malformed UTF16 renders replacement glyphs without changing DOM data. Oversized edit values/clusters recover to page errors. Forced-LTR; interpolated ligature carets; steady caret; ASCII hardware key map; no bidi editing, IME, password widget, clipboard or rich contenteditable.

Run prepare.py, build.py, verify.py, compose.py, runtime_utm.py --boots 2, then record.py. Normal mode runs every predecessor and new case on two diskless4-vCPU/HVF cold boots through the installed UTM runtime. Development phases selected with LADYBIRD_SELECTION_PHASE cannot satisfy acceptance. The recorder checks independent normative flags, actual2x scanout hashes/pixel samples, generated/compiler/Rust dependency seals, configuration, runtime identity and exact process/bundle cleanup. No regular/data-bearing VM, disk, shared directory, clipboard, USB, audio, wallet, chats or Pixel/Wi-Fi are used.

Known unresolved evidence: an earlier automated address submission stalled; cause unclassified. An earlier fixture top-level named function could not resolve a top-level cases binding; cause uninvestigated. Explicit lexical IIFE fixtures are used for retained event handlers; this experiment does not claim a general global-environment fix. Failure snapshots and exact matching source/image archives remain in the ignored stage.
