# Native parser-blocking classic scripts

Continue the actual Ladybird port by enabling ordinary external classic scripts through upstream HTMLParser pause/resume. Preserve the tested parser/controller, DOM, WebIDL, script records, resource broker and bounded renderer. No Linux/POSIX runtime or guest compatibility VM.

## Builder choice and alternatives

Blocking the UI while fetching would break responsiveness; a second handwritten script scheduler would duplicate the upstream controller. Use its pending parser-script fields and asynchronous resume callbacks, retaining native per-document quota/lifetime state in GC-traced cells until completion or cancellation. NativeScripts continues the existing readiness coordinator; full HTMLParserEndState/modules/fragments/document.write remain separate work.

## Behavior

An ordinary parser-inserted external classic script pauses tokenization, runs once when ready and stylesheet blockers permit it, then resumes the same Document with the same admission counters. Later scripts and DOM tail must stay unavailable before resume. Inline classics also honor preceding blocking stylesheets. Promise jobs run at appropriate idle script boundaries while genuine reentrant JavaScript contexts retain their ordering. Async/defer/dynamic scripts retain their existing semantics.

The current partial page remains usable during download. EOF frontend setup and inline CSS collection wait for actual parsing completion. Loading/status/scroll restoration must not settle during a paused parser. Stop cancels the parser and pending script work while keeping usable partial content; navigation/reload/back retire the old parser and suppress late callbacks. Failures resume or show recoverable errors, never hang or abort. Rooting and source/node/script/resource limits survive pauses and forced GC.

## Evidence and exclusions

First observe unsupported ordinary src on the immutable parser build. Use explicit loopback fixture barriers to prove partial DOM ordering and clickable UI before release, then test repeated blockers, stylesheet waits, failures, Stop, navigation inside a blocking script error callback, GC, quotas and retirement. Strictly link the new owned units, run all111 inherited host checks plus focused additions, then every inherited native test and the new cases in two normal4vCPU/HVF diskless disposable cold boots with actual VirtIO input and1600x1000/2x scanouts. One fresh whole-change review, one RED/GREEN fix pass, no review loop. Verify source/artifact/command/cleanup hashes before publishing evidence. The previous parser stage and all earlier source/evidence stay immutable.

Keep this existing separate worktree uncommitted. No saved wallet/chats, regular VM, shared-main, Pixel/Wi-Fi writes, or manual testing/unlock questions. Standing user delegation waives design/question approval pauses. This is a bounded native browser port, not a production browser security claim.
