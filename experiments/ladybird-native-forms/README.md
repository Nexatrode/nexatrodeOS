# Native Ladybird DOM events and text forms

This separate disposable fixture extends the verified native input experiment
with genuine upstream `HTMLInputElement`, `HTMLButtonElement`, `HTMLFormElement`,
`Event`, `MouseEvent`, `KeyboardEvent`, `FocusEvent`, `InputEvent` and `SubmitEvent`
objects. Generated WebIDL bindings expose a deliberately limited interface.
The classes retain their real headers, fields, initialization and GC tracing.
The form constructor omits legacy named/indexed-property flags because those
collections are not exposed. Input `set_value`, form-owner association, and form reset retain their upstream
algorithms. The text-state newline sanitization uses the upstream text algorithm.

The real `EventDispatcher` handles path building, capturing, target listeners,
bubbling, cancellation, once/removal semantics and default button activation.
It calls JavaScript listeners through upstream WebIDL callback operations. The
native realm is an actual JS Object global, not a counterfeit Window. Window
current-event reporting, Shadow DOM slot dispatch, and handler exception reporting
have explicit native adaptations. Listener exceptions are recorded as test failures.
AbortSignal listener options and compositor wheel-listener integration are absent.

The native host supplies focused single-document platform policy: keyboard mapping,
Tab/Shift+Tab order, mouse hit testing, focus transitions, append/backspace editing,
and immediate redraw. It sets the real Document focused/active-element state and
dispatches actual focus/blur/focusin/focusout, keydown/keyup, beforeinput/input/change and
mouse button events. Only native-origin events are marked trusted by the host; JavaScript dispatchEvent
clears the trust flag through its upstream implementation. The host
does not connect the complete upstream Window/Page EventHandler or focusing steps.

Widget visuals use the native software painter over upstream block/line layout.
Text is read from the real input value, not a substitute JS object or display-only
buffer. Native styling replaces shadow-tree text widgets and the button's anonymous
flex wrapper. No claim is made of full upstream form painting, GPU rasterization,
full CSS support, complete text selection or production performance.

The two packaged pages are still the only navigation destinations. The first
contains two text fields, a submit button, Reset, a readonly field, a disabled
button and JavaScript listeners. Submission fires a cancelable real SubmitEvent;
the fixture's listener cancels it and updates the local DOM. Uncanceled submission
is blocked without networking. Constraint validation, general form serialization,
HTTP submission, form collections, fieldset semantics, non-text input types,
pickers, contenteditable, IME, international keyboard layouts, clipboard and
general cursor/selection editing are unprovided. Unsupported specialised native
services fail explicitly. This trusted local fixture is not a hostile-web sandbox.

## Build and verification

```sh
python3 experiments/ladybird-native-forms/prepare.py
python3 experiments/ladybird-native-forms/build.py
python3 experiments/ladybird-native-forms/compose.py
python3 experiments/ladybird-native-forms/verify.py
python3 experiments/ladybird-native-forms/utm.py --template build/ladybird-native-web/config-positive.plist --boots 2 --keep-running
```

Five host contracts check authority, real cells and retained algorithms, dispatcher
and binding ABI, immutable baseline/input fingerprints, and strict linking. Guest
tests use real QMP keyboard/tablet events through the existing VirtIO driver and
trusted router. They check actual screen captures as well as DOM/JS invariants.
The original 26 HTML/CSS/layout checks and five malformed-frame rejections remain.

The browser maps its private heap/GC/stack and one frame, with input/display
endpoints. It cannot map the raw input ring, input DMA or hardware MMIO. Trusted
drivers retain the earlier shared MMIO range; this is not an IOMMU claim. The
fixture has no disk, network, USB passthrough, clipboard or directory share. It
never opens the regular VM, saved wallet/chats, or Pixel Wi-Fi worktree. Typed
content and actual pointer coordinates are not serial-logged. Build artifacts,
upstream/dependency license notices, scanout captures and serial logs remain in
the ignored `build/ladybird-native-forms` directory.

The harness refuses to start while the Mac console is locked. It records a new
failed/incomplete result before starting, saves each successful boot, and persists
failure details even if UTM cleanup times out. A lock interruption can leave only
the recorded disposable UUID pending cleanup after unlocking; it never closes all
VMs or reports an older run as the current success.
