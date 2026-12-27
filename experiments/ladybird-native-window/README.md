# Native Ladybird Window and scheduling experiment

This builds a diskless ARM64 Microkit fixture from the pinned Ladybird revision
`162412c81a44f37b9aa5686a431c1c5b0f9dd31c`. It extends the verified forms
experiment with genuine upstream `Window`, `WindowProxy` and
`WindowEnvironmentSettingsObject` objects. Upstream timer algorithms, HTML task
objects, `queueMicrotask`, event dispatch and the actual LibJS Promise engine run
on the native cooperative backend. No Linux, POSIX runtime or browser VM is added.

Each packaged local navigation creates a fresh realm, page, document and native
context. Retirement clears the actual timer map, discards environment settings,
clears focus and removes the old navigable. The native scheduler suppresses old
microtasks/jobs and removes permanently unrunnable tasks. Weak references and two
genuine garbage collections audit retired Window lifetimes. This tests object
cleanup; it does not prove secure erasure of every released heap byte.

Native Promise jobs enter the HTML microtask queue with their realm and active
script/module. Temporary execution contexts provide script/callback setup and
cleanup. The backend orders overdue timers by deadline then registration order.
All existing users of the layout-neutral native Core timer are recompiled.
Timers drive layout and scanout without requiring an input event.

## Reproduce

The prerequisite forms, layout, paint, page and DOM stages must exist and match
their recorded fingerprints. The upstream source archive, generator, headers,
public-suffix input and dependent objects are local pinned inputs. `prepare.py`
only writes this experiment's ignored build stage.

```sh
python3 experiments/ladybird-native-window/prepare.py
python3 experiments/ladybird-native-window/build.py
python3 experiments/ladybird-native-window/compose.py
python3 experiments/ladybird-native-window/verify.py
/usr/bin/caffeinate -di python3 experiments/ladybird-native-window/utm.py \
  --template build/ladybird-native-web/config-positive.plist --boots 2 --keep-running
```

Run each command only after the previous one succeeds. A new UTM UUID is generated;
there are no drives, networks, shares, clipboard or host USB sharing. The browser
has only heap, GC pool, VM stack and its frame handoff. Existing input/display
brokers retain their own devices; the timer PD adds only a notify capability.
Saved wallet/chat VMs and the Pixel checkout are not inputs or test targets.

The automated test checks timer-driven visible JavaScript/style updates, timer
FIFO/cancellation, interval termination, callback `this`/extra arguments,
Promise chains and microtask ordering, genuine Window identity/current-event,
focus and all previous form interactions. F7 deliberately queues stale work and
navigates in the same input turn. F8 audits collection of retired Window realms.
The scanout test reads pixels through QEMU, not the renderer's command list.
Results and fingerprints are saved to the ignored build stage, with a failed
result written before every run so an interruption cannot inherit a prior pass.

## Scope

This is a bounded native integration experiment, not a general browser yet.
The actual Window class headers and GC fields are unchanged, but only the narrow
Window bindings used here are exposed. Unprovided services fail explicitly.
Named window collections, subframes and full cross-origin navigation are absent.
A fresh WindowProxy is created on each native local load; full upstream browser
navigation/history and persistent WindowProxy semantics are future work. Native
host focus/editing policy is still used rather than the complete Page input path.

Function timers are bounded to 64 per global; string timers are unprovided. The
microtask checkpoint and native timer registry have finite bounds. A one-shot
sDDF timer request wakes the browser; the low-priority timer poller services
deadlines using the architectural counter. Painting remains CPU/full-frame at fixed 2×
1600×1000. There is no network, storage or hostile-page sandbox claim.

Upstream copyrights and BSD-2-Clause notices are retained in adapted sources;
composition copies the prerequisite dependency license bundle into the build.
