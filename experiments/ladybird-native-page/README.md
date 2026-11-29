# Native headless Page and platform event-loop support

This is the next native ARM64 seL4/Microkit prerequisite for upstream LibWeb
`Document`. It runs **the actual upstream `Web::Page`**, with a native
`PageClient`, real platform timers and cooperative deferred callbacks.

**It does not yet run upstream `Web::DOM::Document` or the HTML task/microtask
processing model.** The unmodified upstream Document and HTML EventLoop sources
now compile, but their runtime link is still incomplete. The parser/mutation
regressions continue to use the previous explicit experimental backing tree.

## Implemented and executed

- Unmodified upstream `Page.cpp`, `Platform/Timer.cpp`,
  `Platform/EventLoopPlugin.cpp` and `Loader/FileRequest.cpp` at revision
  `162412c81a44f37b9aa5686a431c1c5b0f9dd31c`.
- A GC-managed `HeadlessPageClient`: an in-process client, a configured virtual
  viewport and 2x coordinate conversion, frame/title/document notifications,
  and explicit errors for file requests. It has no compositor. Palette/display
  list/compositor-context requests fail closed rather than fabricating output.
- A native **subset** of `Core::EventLoop`: FIFO deferred callbacks, work added
  during dispatch deferred to a later pump, nested loop restoration, quit
  handling and a bounded spin. The unchanged upstream event-loop plugin calls
  this backend. Deferred GC callback roots survive collection while queued.
- Extended native cooperative timer support, including start/restart intervals,
  single-shot/repeating modes, active-state changes and cancellation. Due timers
  rescheduled by another callback cannot fire using an obsolete due snapshot.
- Upstream platform timers survive GC while active and can be collected after
  firing. The unrooted Page/client reference cycle is also collected.
- Checked mutexes for the single mutator; nonrecursive acquisition is checked,
  recursive locks track depth, and interprocess locks cannot be instantiated.
  Blocking condition-variable waits explicitly fail closed. This provides no
  thread creation, wait or signal dispatcher.

The event queue is limited to 256 callbacks, nesting to 16 and each spin to five
seconds. The fixture pumps a native monotonic-counter timer list; it does not use
host `select`, pthreads or a guest POSIX event service. This is an experimental
backend, not a phone power-management or production scheduler implementation.

## Native source and ABI boundary

All staging is under `build/ladybird-native-page`. Pristine pinned source and
generated headers are copied from the verified DOM stage and checked against it.
The user's edited Ladybird checkout is not used as source.

`Core::SocketAddress` keeps its upstream class layout and API but uses
declaration-only transport types instead of OS socket includes. No socket
implementation or network capability is provided. Checked synchronization and
the native Core event loop remove incidental pthread-header dependencies.

Every prior DOM C++ object is recompiled against this backend. The two borrowed
GC units that define/use the native Core timer, `Heap.cpp` and `Timer.cpp`, are
also recompiled so timer definitions agree. Other borrowed VM headers only
forward-declare that type. Previously tested build outputs are not overwritten.

The linker uses genuine upstream destructor bodies for bitmap, anonymous-buffer
and IPC-file ownership types pulled in by Page's fields. Those bodies are
extracted verbatim with their copyright notices. They do not provide rendering,
shared memory or file constructors; actual unavailable fd operations still
return errors through the pre-existing native runtime. There are no fabricated
vtables, placeholder data, automatic unresolved-import stubs or success stubs.

## Document audit and remaining work

`document_link_audit.py` compiles the unmodified Document, Node, Element,
EventTarget, ParentNode, PrincipalHostDefined, HTML EventLoop, Task and TaskQueue
sources. It forces a reference to real `Document::create` into a separate link
with unresolved-symbol errors enabled. This audit does **not** boot an image.

The initial audit reports 49 unresolved imports. These include style/font
construction, stylesheet parsing, document realm/agent setup, event dispatch,
selection, navigation helpers and generated Document/EventTarget intrinsics.
Resolving an import can reveal further dependencies; 49 is not an estimate of
the total remaining port. The Page and platform-loop tests do not prove those
services work or that Document construction succeeds.

The next work is native document-realm setup plus a real font/style service
boundary, then execution of the HTML event loop with real document registration,
tasks, microtasks and finalization. Eager font/style startup must either be
supported or deliberately deferred with unavailable APIs rejected. Fake fonts
or fake Document constructors would not satisfy this milestone.

## Build and test

Prerequisites are the existing verified native GC, VM, parser and DOM stages and
their recorded SDK/toolchain/library inputs. The shared UTM harness has an exact
fingerprinted extension for two new negative cases; other changes to old build
inputs remain rejected.

```sh
python3 experiments/ladybird-native-page/prepare.py
python3 experiments/ladybird-native-page/compile.py
python3 experiments/ladybird-native-page/build.py
python3 experiments/ladybird-native-page/compose.py
python3 tests/ladybird_page_contract_test.py
python3 tests/ladybird_page_utm.py --template build/ladybird-native-web/config-positive.plist
python3 experiments/ladybird-native-page/document_link_audit.py
```

For negative fixtures, rebuild with `build.py --denial-test queue-limit` or
`build.py --denial-test thread-wait`, compose, and use the same UTM runner. Each
must complete the normal checks before the expected denial and fault, without
printing a success marker. Restore the normal profile afterward.

The exact diskless Microkit authority/memory contract is unchanged: one PD,
32 MiB general heap, 32 MiB GC pool and 8 MiB VM mapping arena; no device, storage
or network channels. UTM has no drives, network, shared directory, clipboard or
USB sharing. Only fresh disposable fixture UUIDs are started/stopped/deleted.
No regular VM, saved wallet/chats, installed image/key or Pixel/Wi-Fi files are
read or modified. Public SDK files are read-only prerequisites.

Results are recorded in `docs/ladybird-native-page-verification.json`; the
separate Document link report is `docs/ladybird-native-document-link-audit.json`.
