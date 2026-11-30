# Real native inline classic scripts

Continue the native Ladybird port from the verified globals image. The current
HTML parser handoff calls a bare JS::Script evaluator after preparing the real
HTMLScriptElement. That bypasses ClassicScript identity, currentScript,
Window ErrorEvent reporting and dynamic inline execution.

My choice is to restore the upstream inline ClassicScript::create/mark_as_ready
branch and existing HTMLScriptElement::execute_script path. The Rust parser
handoff prepares the element exactly once and never evaluates its text twice.
Generic headless Elements retain their existing explicit interpreter path.
This is preferable to emulating currentScript in JavaScript or adding a second
inline lifecycle alongside the upstream cell and GC state.

Support parser and dynamically inserted inline classics, nested execution with
currentScript restoration, real cancelable Window error events, named callback
ScriptOrModule attribution, timers/Promises, and safe retirement. Bound inline
admissions separately to16 per document and source to16384 UTF8 bytes, keeping
the existing8 external admissions and16 outstanding loads unchanged. Exceeding
the inline budget gives a recoverable page error. Preserve MIME/nomodule/empty/
already-started rules. Inline elements do not gain external-file load events.
No modules, CSP/Trusted Types implementation, external parser blocking, workers
or production security claim are added here.

Native assertions must inspect the real current JS Script record, its actual
ClassicScript host object, realm and settings, in addition to DOM currentScript.
A fixture-only native Boolean utility may expose those predicates without
addresses or new I/O authority. Literal tests cover success, errors, nesting,
mutation/reinsert, inert types, budgets and navigation cleanup. Intentional
legacy script-error fixtures should explicitly cancel their real ErrorEvents;
unexpected unhandled exceptions must continue to fail acceptance.

Use only this existing worktree and disposable diskless UTM runtimes,4vCPU/HVF,
1600x1000 at2x. No user testing, commits/pushes, saved wallet/chats, regular VMs,
shared main or Pixel/Wi-Fi changes. Keep every completed predecessor immutable.
Verify the entire prior native browser gate plus new cases in two cold boots.
