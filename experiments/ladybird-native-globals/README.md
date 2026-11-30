# Native inline-script realm repair

The inline HTML parser driver previously called `VM::run` without entering the
page's host realm. LibJS instantiates top-level function declarations before it
pushes its Script context, so those functions got the bootstrap realm. They
could not resolve page var/let/const bindings. Arrow functions created during
evaluation worked, making the defect easy to miss.

One owned parser bridge enters upstream `TemporaryExecutionContext` for Window
documents and scopes the actual ScriptOrModule. Generic headless documents keep
their existing path. LibJS, WindowProxy, the Rust compiler and prior verified
stages are unchanged.

Run prepare.py, build.py, compose.py, verify.py, runtime_utm.py, then record.py
from this directory with Python3. Normal verification requires two complete cold
boots. `LADYBIRD_GLOBALS_FOCUSED=1` is development only and cannot publish normal
acceptance. `diagnose.py` preserves the immutable-loader reproduction separately.

Tests cover shared bindings and writes, named/arrow/nested functions, actual
clicks, timers, Promises, multiple inline and deferred external scripts,
syntax/throw recovery, fresh navigation and pending-timer realm collection. The
full history, offscreen Tab, control editing and all prior native browser tests
are retained. Direct UTM QEMU runtime with HVF, diskless disposable data, real
VirtIO keyboard/tablet and actual 2× scanouts; no application GUI automation.

This is still a bounded native port. Full inline ClassicScript/currentScript
lifecycle, modern web compatibility and production browser security are not
claimed. Saved wallet/chats, regular VMs, Pixel and Wi-Fi work are not accessed.
