# Native inline-script realm repair

The disposable selection regression exposed a real port defect: top-level named
functions created by the inline parser driver inherit the bootstrap realm. Its
direct `JS::VM::run` calls global declaration instantiation before pushing the
script execution context; upstream `Script::global_declaration_instantiation`
uses the currently entered realm. Arrow functions created during evaluation get
the correct page realm. Two immutable-loader native diagnostics reproduced it;
the second additionally proved `realmGlobal() !== globalThis` and failed separate
var, let and const lookups. Their bytes, commands and terminated guests are under
`build/ladybird-native-globals/diagnostic-*`.

Repair the inline parser's native host entry with upstream
`HTML::TemporaryExecutionContext`, and bind the actual parsed ScriptOrModule
during execution. Preserve the generic headless parser path, existing syntax and
exception recovery, bounded resources and genuine DOM/Window/LibJS algorithms.

Approaches considered: patching LibJS global lookup would mask the host error;
replacing the whole inline lifecycle with ClassicScript would also change error
reporting and parser currentScript behavior. My choice is the smaller host-entry
repair, retaining the existing driver. Full inline ClassicScript/currentScript
integration remains later work.

Acceptance: named functions and lexical closures share correct page globals
immediately, from genuine DOM clicks, timers and Promises; separate inline and
deferred external scripts share bindings; reads/writes and lexical-vs-Window
semantics remain correct. Navigation isolates new realms and retires old work.
Run all predecessor browser interactions and two normal 4-vCPU/HVF cold boots at
1600×1000/2×; inspect scanouts. Bind source/compiler/loader/commands to evidence.

All work stays in this existing separate worktree. Read immutable predecessors,
emit only owned new source/build artifacts, no commit/push unless requested.
Diskless disposable UTM runtime only; no saved wallet/chats, regular VMs, Pixel
or Wi-Fi changes. No new authority or compatibility layer. No user testing.
