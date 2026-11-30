# Native upstream HTML parser controller

Continue the real Ladybird port by replacing the direct Rust parser handoff with the pinned upstream HTML::HTMLParser and HTMLTokenizer GC-owned controller. Preserve native HTMLScriptElement/ClassicScript, DOM, Rust tree builder, source limits, existing resource authority, actual keyboard/tablet input, history and painting. No Linux/POSIX runtime or guest compatibility VM.

## Approaches and builder choices

The existing direct Rust host already uses the real tree builder but duplicates controller lifetime and ignores script source lines. Extending that bridge leaves the duplicate in place. The selected builder approach ports the actual upstream controller and tokenizer and adapts the native boundary for limits, transport and retirement. Keep unsupported shadow/custom/SVG/streaming features explicitly rejected rather than inventing successful stubs. No class field/layout changes in inherited objects.

## Required behavior

Real parser objects must be attached to Document while parsing and collected on retirement; actual source-line information reaches native ErrorEvent. Inline errors recover and following content parses. Reentrant navigation stops the retired parser before further tokens. Node/text/depth/formatting/attribute/source quotas remain enforced before unsafe operations. Existing native source preparation stays bounded. Preserve all history, focus, forms, selection, globals, inline/external callbacks and cleanup regressions. Bring upstream scheduling/completion paths into use where their prerequisites exist; document any remaining native coordinator rather than claiming full HTML loading semantics.

## Verification and exclusions

First reproduce source-line error loss with the immutable predecessor loader in a diskless disposable runtime. Strictly compile and link each introduced upstream unit; no ignored unresolved symbols. Run host tests and the complete inherited runtime gate plus new controller/lifecycle/source-line predicates, twice from cold boot; inspect actual 2x scanouts and verify exact source/artifact/runtime hashes and cleanup. Use only this worktree and disposable test artifacts. Do not touch saved wallet/chats, regular VMs, shared main or Pixel/Wi-Fi. Do not commit/push or alter index/branches. The standing user instruction delegates continued implementation and automated testing, so no design/manual-test pauses. This is a bounded browser port, not a production browser security claim.
