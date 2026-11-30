# Native inline ClassicScript lifecycle

Real HTMLScriptElement instances now create ClassicScript records and use the
upstream execution path, including currentScript, nested restoration and
cancelable Window error events. Dynamically inserted inline classics run
synchronously once. Generic headless elements keep the previous evaluator.

The pinned VM instantiates declared functions before pushing its Script frame.
The native ClassicScript host scopes the real ScriptOrModule during evaluation;
native assertions inspect actual records, host objects, realms and settings,
including directly registered named timers and click listeners.
Expected records are captured once per slot and compared by pointer, including
distinct inline/external records within one realm and deliberately wrong slots.

Separate inline quotas admit16 scripts/document and16384 UTF8 bytes/script.
The8 external admissions and16 outstanding loads stay unchanged. Source and
recursive/count exhaustion produce a recoverable page error. Tests cover
exact boundaries, Unicode byte accounting, inert MIME/nomodule, empty scripts
filled later, reinsertion, nested errors, callback navigation and realm cleanup.
Preparation copies at most16384 UTF16 units and checks the exact UTF8 budget;
disconnected, inert and admission-rejected scripts avoid that copy. Parser
state belongs to each invocation, and retirement stops the old parse before
another token. Tests navigate during parsing, not only from a later click.
Sixteen parser tags followed by visible content and mixed inline/inert/external
scripts are tested separately from dynamic-script admission boundaries.

Run prepare.py, build.py, compose.py, verify.py, runtime_utm.py, record.py with
Python3. Normal acceptance requires all predecessor tests and two normal cold
boots. LADYBIRD_INLINE_SCRIPTS_PHASE=core or focused is development only.
diagnose.py preserves immutable-loader RED evidence. Native probe utilities
return only Boolean identity observations or use the existing native navigation
boundary after an explicit synthetic Alt+F3 event; they add no public JS API.

Diskless disposable UTM QEMU runtime/HVF, actual VirtIO input and2x scanouts.
No saved wallet/chats, regular VM, shared main, Pixel or Wi-Fi access. Still a
bounded port, not full HTMLParser/CSP/modules/document.write or production
browser security. No Linux/POSIX runtime or VM compatibility layer was added.
