# SPDX-License-Identifier: BSD-2-Clause
"""Shared desktop and mobile checks for bounded browser HTTPS scheduling."""

import json
import re
import time


def exercise_script_admission(address, trace, until, marker):
    for suffix in ("-cap", ""):
        start = len(trace())
        address(f"/queue-script-admission{suffix}.html")

        def passed():
            output = trace()[start:]
            prefix = f"|queue-script-admission{suffix}|ok="
            assert prefix + "0" not in output, output[-6500:]
            return marker(prefix + "1", output)

        until(passed, 90)
        until(lambda: marker("SITE|IDLE|pending=0", trace()[start:]), 60)
        hit_limit = marker("SCRIPT|LIMIT|document-admission", trace()[start:])
        assert hit_limit == bool(suffix), trace()[start:][-6500:]
    print("PASS mixed classic/module script admission and recovery at the 32-element cap", flush=True)


def exercise_input_types(address, trace, until, marker, key):
    start = len(trace())
    address("/queue-input-types.html")

    def check(name):
        prefix = f"|queue-input-{name}|ok="

        def passed():
            output = trace()[start:]
            assert prefix + "0" not in output, output[-6500:]
            return marker(prefix + "1", output)

        until(passed, 90)

    for name in ("parsed", "sanitized", "hidden", "shadow-search", "transition-hidden", "transition-search", "file", "reset", "ready"):
        check(name)
    until(lambda: marker("SITE|IDLE|pending=0", trace()[start:]), 60)
    key("tab")
    until(lambda: marker("FORMS|FOCUS", trace()[start:]), 60)
    for character in "native":
        key(character)
    check("keyboard")
    key("ret")
    check("submit")
    check("result")
    print("PASS search editing, hidden fields, input type changes, reset and submit", flush=True)


def exercise_web_platform(address, trace, until, marker):
    start = len(trace())
    address("/queue-web-platform.html")
    names = ("anchor", "anchor-mutation", "shadow-identity", "shadow-errors", "custom-shadow", "media", "ready")

    def passed():
        output = trace()[start:]
        for name in names:
            assert f"|queue-web-platform-{name}|ok=0" not in output, output[-6500:]
        return all(marker(f"|queue-web-platform-{name}|ok=1", output) for name in names)

    until(passed, 90)
    print("PASS native anchor URL properties, imperative shadow roots, and matchMedia", flush=True)
    return start


def exercise_constructed_stylesheet(address, trace, until, marker):
    start = len(trace())
    address("/queue-constructed-css.html")
    checks = ("constructor", "adoption", "replace", "rules", "enabled", "removal", "origin", "limits", "ready")

    def passed():
        output = trace()[start:]
        for check in checks:
            assert f"|queue-constructed-{check}|ok=0" not in output, output[-6000:]
        return all(marker(f"|queue-constructed-{check}|ok=1", output) for check in checks)

    until(passed, 90)
    print("PASS constructed stylesheets, document and shadow adoption, updates, and origin limits", flush=True)


def exercise_scroll_api(address, trace, until, marker):
    start = len(trace())
    address("/queue-scroll-api.html")
    for check in ("metrics", "element", "relative", "clamped", "detached", "viewport", "events"):
        prefix = f"|queue-scroll-api-{check}|ok="

        def passed():
            output = trace()[start:]
            assert prefix + "0" not in output, output[-3500:]
            return marker(prefix + "1", output)

        until(passed, 45)
    def presented():
        output = trace()[start:]
        # GPU and input diagnostics can interrupt a single UART frame record.
        return re.search(r"PAINT\|(?:MOBILE-)?FRAME\|.{0,240}?\|scroll=124\b", output, re.S)

    until(presented, 45)
    print("PASS upstream element and viewport scrolling, scroll events, and presentation", flush=True)


def exercise_loading_input(address, trace, until, marker, key, scroll):
    start = len(trace())
    address("/queue-responsive.html")
    frame = r"PAINT\|(?:MOBILE-)?FRAME\|[^\n]*"

    def checked(name, offset):
        tag = f"|queue-responsive-{name}|ok="

        def check():
            output = trace()[offset:]
            assert tag + "0" not in output, output[-3000:]
            return marker(tag + "1", output)

        until(check, 25)

    until(lambda: re.search(r"FORMS\|BOX\|id=typing\|", trace()[start:]), 45)
    until(lambda: re.search(frame, trace()[start:]), 45)
    key("tab")
    until(lambda: marker("FORMS|FOCUS", trace()[start:]), 15)

    typed = len(trace())
    started = time.monotonic()
    for character in "abc":
        key(character)
    checked("typing", typed)
    until(lambda: re.search(r"queue-responsive-typing\|ok=1[\s\S]*?" + frame, trace()[typed:]), 15)
    typing_time = time.monotonic() - started

    moved = len(trace())
    started = time.monotonic()
    scroll()
    checked("scroll", moved)
    until(lambda: re.search(frame + r"\|scroll=[1-9]\d*", trace()[moved:]), 15)
    scrolling_time = time.monotonic() - started
    assert not marker("|queue-responsive-settled|ok=1", trace()[moved:]), trace()[moved:][-3000:]
    checked("settled", moved)
    until(lambda: marker("SITE|IDLE|pending=0", trace()[moved:]), 45)
    print(f"PASS while HTTPS response was pending: typed three characters and painted in {typing_time:.2f}s, "
          f"scrolled and painted in {scrolling_time:.2f}s", flush=True)


def exercise_resource_queue(stage, address, stop, trace, until, marker, *, dialog_keys=None, dialog_close_key="esc", resize_viewport=None):
    request_log = stage / "requests.jsonl"

    def checkpoint():
        return request_log.stat().st_size if request_log.exists() else 0

    def requests_since(offset):
        if not request_log.exists():
            return []
        with request_log.open("rb") as log:
            log.seek(offset)
            return [json.loads(row) for row in log if row.endswith(b"\n")]

    def requested(offset, path):
        return next((row for row in requests_since(offset) if row["path"] == path), None)

    offset = checkpoint()
    start = len(trace())
    address("/queue-burst.html")
    def burst_passed():
        output = trace()[start:]
        for component in ("styles", "modules", "fetches"):
            assert f"|queue-burst-{component}|ok=0" not in output, output[-3000:]
        return requested(offset, "/queue-burst/pass.txt")

    until(burst_passed, 180)
    until(lambda: marker("SITE|IDLE|pending=0", trace()[start:]), 60)
    paths = {row["path"] for row in requests_since(offset)}
    expected = {f"/queue-burst/style-{index}.css" for index in range(18)}
    expected.update(f"/queue-burst/module-{index}.js" for index in range(4))
    expected.update(f"/queue-burst/asset-{index}.txt" for index in range(40))
    assert expected <= paths, f"Missing resource burst requests: {expected - paths}"
    print("PASS resource burst applied 18 stylesheets, ran 4 modules and read 40 Fetch bodies", flush=True)

    start = len(trace())
    address("/queue-pseudo.html")
    until(lambda: marker("|queue-pseudo|ok=1", trace()[start:]), 90)
    print("PASS linked CSS generated content and pseudo-element selector matching", flush=True)

    exercise_script_admission(address, trace, until, marker)

    start = len(trace())
    address("/queue-large-script.html")
    for check in ("queue-large-classic", "queue-large-module", "queue-oversize-rejected", "queue-large-recovery"):
        until(lambda: marker(f"|{check}|ok=1", trace()[start:]), 150)
    until(lambda: marker("SITE|IDLE|pending=0", trace()[start:]), 90)
    print("PASS 96 KiB classic script, 128 KiB module, 256 KiB dependency, and recovery from oversized import", flush=True)

    start = len(trace())
    address("/queue-tree.html")
    for check in ("queue-tree-walker", "queue-node-iterator"):
        until(lambda: marker(f"|{check}|ok=1", trace()[start:]), 90)
    print("PASS DOM walkers filter nodes, traverse in both directions, and stay within their root", flush=True)

    start = len(trace())
    address("/queue-timezone.html")
    for check in ("queue-timezone-date", "queue-timezone-local", "queue-timezone-clock"):
        until(lambda: marker(f"|{check}|ok=1", trace()[start:]), 90)
    print("PASS native Date timezone offsets, local date construction and RTC time", flush=True)

    offset = checkpoint()
    start = len(trace())
    address("/queue-navigator.html")
    for check in ("object", "identity", "language", "capabilities"):
        marker_text = f"|queue-navigator-{check}|ok="

        def navigator_check():
            output = trace()[start:]
            assert marker_text + "0" not in output, output[-3000:]
            return marker(marker_text + "1", output)

        until(navigator_check, 90)
    request = requested(offset, "/queue-navigator.html")
    assert request is not None and request["user_agent"] == "Ladybird-NexatrodeOS/0.1", request
    print("PASS upstream Navigator identity, language, and matching HTTPS User-Agent", flush=True)

    if dialog_keys is not None:
        def dialog_check(check, start):
            prefix = f"|queue-dialog-{check}|ok="

            def passed():
                output = trace()[start:]
                assert prefix + "0" not in output, output[-3000:]
                return marker(prefix + "1", output)

            until(passed, 45)

        start = len(trace())
        address("/queue-dialog.html")
        for check in ("interface", "hidden", "show", "close", "modal", "cancel", "return", "ready"):
            dialog_check(check, start)
        until(lambda: marker("SITE|IDLE|pending=0", trace()[start:]), 45)
        dialog_keys("tab")
        dialog_check("keyboard-focus", start)
        start = len(trace())
        dialog_keys(dialog_close_key)
        dialog_check("keyboard-close", start)
        print("PASS HTML dialogs show, close, cancel, and keep and restore keyboard focus", flush=True)

    exercise_scroll_api(address, trace, until, marker)
    exercise_constructed_stylesheet(address, trace, until, marker)
    start = exercise_web_platform(address, trace, until, marker)
    if resize_viewport is not None:
        resize_viewport()
        until(lambda: marker("|queue-web-platform-media-change|ok=1", trace()[start:]), 30)
        print("PASS media query change on viewport resize", flush=True)
    if dialog_keys is not None:
        exercise_input_types(address, trace, until, marker, dialog_keys)
        exercise_loading_input(address, trace, until, marker, dialog_keys, lambda: dialog_keys("pgdn"))

    for mode in ("stop", "replace"):
        offset = checkpoint()
        start = len(trace())
        address(f"/queue-{mode}.html")
        until(lambda: marker(f"|queue-{mode}-issued|ok=1", trace()[start:]), 90)
        held = until(lambda: requested(offset, f"/queue-{mode}-held.txt"), 30)
        cancellation_start = len(trace())
        if mode == "stop":
            stop()
            until(lambda: marker("NHTTPS|STOPPED", trace()[cancellation_start:]), 10)
        destination = f"/queue-{mode}-result.html"
        address(destination)
        submitted_at = time.time()
        arrival = until(lambda: requested(offset, destination), 65)
        until(lambda: marker(f"|queue-{mode}-result|ok=1", trace()[cancellation_start:]), 90)
        until(lambda: marker("SITE|IDLE|pending=0", trace()[cancellation_start:]), 90)
        canceled = trace()[cancellation_start:]
        assert marker("NHTTPS|CANCELED|count=64", canceled), canceled[-3000:]
        assert not marker("|queue-held-delivered|ok=1", canceled)
        assert all(not row["path"].startswith(f"/queue-{mode}-stale.txt")
                   for row in requests_since(offset)), "A retired queued request reached HTTPS"
        elapsed = arrival["time"] - held["time"]
        assert 0 <= elapsed < 75, f"{mode} waited {elapsed:.1f}s for the held response"
        after_submit = max(0, arrival["time"] - submitted_at)
        print(f"PASS {mode} cleared 64 transfers; destination reached the server {after_submit:.1f}s after submission",
              flush=True)
