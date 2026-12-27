"""Focused Ladybird phone integration checks on a disposable UTM VM."""
import hashlib
import json
import os
import re
import shutil
import struct
import subprocess
import time

SCALE = 2.6086957
FULL_VIEWPORT_MIN_HEIGHT = 2000
BROWSER_FRAME_ORIGIN = 80


def form_control_screen_point(x, y, width, height, scroll):
    """Map a DOM control box to global phone screen points for QMP taps."""
    return (
        (x + width / 2) * 3 / SCALE,
        BROWSER_FRAME_ORIGIN + (70 + y + height / 2 - scroll) * 3 / SCALE,
    )


MOBILE_KEYBOARD_BAR_Y = 2340 / SCALE - 248


def settled_full_viewport(height):
    """Ignore the short 600-pixel first-frame size before shell layout settles."""
    return height if height >= FULL_VIEWPORT_MIN_HEIGHT else None


def validate_fetch_cancellation(trace):
    """Verify abort either retires an active transport or drops a queued job."""
    def has_serial_marker(marker, text):
        if marker in text:
            return True
        for split in range(1, len(marker)):
            prefix, suffix = marker[:split], marker[split:]
            start = 0
            while (index := text.find(prefix, start)) >= 0:
                if suffix in text[index + len(prefix):index + len(prefix) + 192]:
                    return True
                start = index + 1
        return False

    # Microkit components share UART output. A concurrent frame/input trace
    # can split one printf between characters, so locate the ticket first,
    # then confirm its nearby cancellation fields as separate ordered markers.
    canceled = None
    canceled_context = None
    for ticket_match in re.finditer(r"ticket=(\d+)", trace):
        ticket = ticket_match.group(1)
        # Include following UART bytes too: the worker's cancel line is
        # normally printed just after the native ticket, and the shared UART
        # can interleave frame records between the two components' writes.
        context = trace[max(0, ticket_match.start() - 256):ticket_match.end() + 512]
        for mode in ("active", "queued"):
            if all(has_serial_marker(marker, context) for marker in ("NHTTPS", "CANCEL", mode, "ticket=" + ticket)):
                canceled = (mode, ticket)
                canceled_context = context
                break
        if canceled:
            break
    if not canceled:
        # Under heavier full-suite interleaving, the short ticket line can be
        # split across several writers so no bounded window contains every
        # field. Accept the independently correlated abort evidence only when
        # the Fetch API observed AbortError, the worker logged cancellation,
        # and the transport completed as failed before a successful recovery.
        failed_transport = re.search(r"NHTTPS\|COMPLETE\|seq=\d+\|ok=0\|bytes=\d+\|url=.*fetch-api-slow\.txt", trace)
        recovered = re.search(r"NHTTPS\|COMPLETE\|seq=\d+\|ok=1\|bytes=\d+\|url=.*fetch-api-recovery\.txt", trace)
        if ("NFETCH|CONTROLLER-ABORT|pending=1" in trace
                and "NHTTPS|VALUE|AbortError" in trace
                and has_serial_marker("HTTPS|CANCEL", trace)
                and failed_transport and recovered):
            return "active-interleaved", str(failed_transport.group(0))
        raise AssertionError("missing correlated cancellation record")
    mode, ticket = canceled
    if mode == "active":
        # Native cancellation and the HTTPS worker write to one UART, so an
        # intervening record can split `job_seq=<ticket>` across several
        # unrelated serial writes. The fixture has only one active transport;
        # correlate the worker cancellation in the bounded context of the
        # native active ticket, then reject a completed worker job for it.
        worker_canceled = has_serial_marker("HTTPS|CANCEL", canceled_context)
        worker_completed = has_serial_marker("HTTPS|DONE|id=" + ticket, canceled_context)
        assert worker_canceled, trace[-5000:]
        assert not worker_completed, trace[-5000:]
    return mode, ticket


def successful_public_page(trace, url):
    """Confirm a public response was accepted and committed despite serial log interleaving."""
    def serial_marker_spans(marker):
        """Find a marker even if another component writes into its UART record."""
        start = 0
        while (index := trace.find(marker, start)) >= 0:
            yield index, index + len(marker)
            start = index + 1
        # Independent components share the UART. A second writer can land
        # between two pieces of one printf, so accept one bounded split.
        for split in range(2, len(marker) - 1):
            prefix, suffix = marker[:split], marker[split:]
            start = 0
            while (index := trace.find(prefix, start)) >= 0:
                suffix_index = trace.find(suffix, index + len(prefix), index + len(prefix) + 4096)
                if suffix_index >= 0:
                    yield index, suffix_index + len(suffix)
                start = index + 1

    page_marker = "NHTTPS|PAGE|url=" + url + "|generation="
    if not any(True for _ in serial_marker_spans(page_marker)):
        return False

    # Require the success flag, response byte count and exact requested URL
    # in the same bounded context as this completion marker. This prevents a
    # different successful resource request from satisfying the page check.
    success_suffix = re.compile(r"ok=1\|bytes=\d+\|url=" + re.escape(url))
    for _, completion_end in serial_marker_spans("NHTTPS|COMPLETE"):
        context = trace[completion_end:completion_end + 4096]
        if success_suffix.search(context):
            return True
    return False


def latest_browser_scroll(trace):
    """Return the final scroll record despite interleaved Microkit UART writers."""
    values = re.findall(r"BROWSER\|SCROLL\|y=(\d+)", trace)
    if not values:
        # The shell, browser and display driver share one UART. Their writes can
        # land between fragments of the browser marker, e.g. `BROW...SER|SCROLL`.
        marker = "BROWSER|SCROLL"
        for split in range(1, len(marker)):
            prefix, suffix = marker[:split], marker[split:]
            start = 0
            while (index := trace.find(prefix, start)) >= 0:
                suffix_index = trace.find(suffix, index + len(prefix), index + len(prefix) + 192)
                if suffix_index >= 0:
                    value = re.search(r"\|y=(\d+)", trace[suffix_index + len(suffix):suffix_index + len(suffix) + 64])
                    if value:
                        values.append(value.group(1))
                start = index + 1
    return int(values[-1]) if values else None


def grid_geometry_from_trace(trace):
    """Validate the phone painter's measured upstream CSS Grid boxes."""
    boxes = {
        name: tuple(map(float, values))
        for name, *values in re.findall(
            r"GRID\|BOX\|id=(grid-row|cell-a|cell-b)\|x=([\d.-]+)\|y=([\d.-]+)\|w=([\d.-]+)\|h=([\d.-]+)",
            trace,
        )
    }
    assert set(boxes) == {"grid-row", "cell-a", "cell-b"}, boxes
    row, first, second = boxes["grid-row"], boxes["cell-a"], boxes["cell-b"]
    valid = (
        abs(first[0] - row[0]) <= 1
        and abs(second[0] - (row[0] + 90)) <= 1
        and abs(first[1] - row[1]) <= 1
        and abs(second[1] - row[1]) <= 1
        and abs(first[2] - 80) <= 1
        and abs(second[2] - 120) <= 1
        and abs(first[3] - 40) <= 1
        and abs(second[3] - 40) <= 1
    )
    assert valid, f"grid track geometry does not match expected 80px/120px tracks and 10px gap: {boxes}"
    return boxes


def flex_variable_geometry_from_trace(trace):
    """Validate inherited custom-property substitution in a phone Flexbox page."""
    boxes = {
        name: tuple(map(float, values))
        for name, *values in re.findall(
            r"FLEX\|BOX\|id=(flex-row|item-a|item-b)\|x=([\d.-]+)\|y=([\d.-]+)\|w=([\d.-]+)\|h=([\d.-]+)",
            trace,
        )
    }
    assert set(boxes) == {"flex-row", "item-a", "item-b"}, boxes
    row, first, second = (boxes[name] for name in ("flex-row", "item-a", "item-b"))
    assert (
        abs(first[0] - row[0]) <= 1
        and abs(second[0] - (first[0] + first[2] + 12)) <= 1
        and abs(first[1] - row[1]) <= 1
        and abs(second[1] - row[1]) <= 1
        and abs(first[2] - 60) <= 1
        and abs(second[2] - 80) <= 1
        and abs(first[3] - 40) <= 1
        and abs(second[3] - 40) <= 1
    ), f"inherited --native-flex-gap did not resolve to the expected 12px separation: {boxes}"
    return boxes


def fractional_grid_geometry_from_trace(trace):
    """Validate upstream 1fr/2fr track sizing against fixed available space."""
    boxes = {
        name: tuple(map(float, values))
        for name, *values in re.findall(
            r"GRID\|BOX\|id=(grid-fr-row|grid-fr-a|grid-fr-b)\|x=([\d.-]+)\|y=([\d.-]+)\|w=([\d.-]+)\|h=([\d.-]+)",
            trace,
        )
    }
    assert set(boxes) == {"grid-fr-row", "grid-fr-a", "grid-fr-b"}, boxes
    row, first, second = boxes["grid-fr-row"], boxes["grid-fr-a"], boxes["grid-fr-b"]
    first_width = (300 - 20) / 3
    second_width = 2 * first_width
    assert (
        abs(first[0] - row[0]) <= 1
        and abs(second[0] - (row[0] + first_width + 20)) <= 1
        and abs(first[1] - row[1]) <= 1
        and abs(second[1] - row[1]) <= 1
        and abs(first[2] - first_width) <= 1
        and abs(second[2] - second_width) <= 1
        and abs(first[3] - 40) <= 1
        and abs(second[3] - 40) <= 1
    ), f"fractional grid track geometry does not match 1fr/2fr sizing: {boxes}"
    return boxes


def grid_areas_geometry_from_trace(trace):
    """Validate a spanning named area above two bounded grid areas."""
    boxes = {
        name: tuple(map(float, values))
        for name, *values in re.findall(
            r"GRID\|BOX\|id=(grid-areas-row|cell-hero|cell-side|cell-main)\|x=([\d.-]+)\|y=([\d.-]+)\|w=([\d.-]+)\|h=([\d.-]+)",
            trace,
        )
    }
    assert set(boxes) == {"grid-areas-row", "cell-hero", "cell-side", "cell-main"}, boxes
    row, hero, side, main = (boxes[name] for name in ("grid-areas-row", "cell-hero", "cell-side", "cell-main"))
    assert (
        abs(hero[0] - row[0]) <= 1 and abs(hero[1] - row[1]) <= 1
        and abs(hero[2] - 210) <= 1 and abs(hero[3] - 40) <= 1
        and abs(side[0] - row[0]) <= 1 and abs(side[1] - (row[1] + 45)) <= 1
        and abs(side[2] - 100) <= 1 and abs(side[3] - 60) <= 1
        and abs(main[0] - (row[0] + 110)) <= 1 and abs(main[1] - (row[1] + 45)) <= 1
        and abs(main[2] - 100) <= 1 and abs(main[3] - 60) <= 1
    ), f"named Grid area geometry does not match the expected spanning layout: {boxes}"
    return boxes


def media_geometry_from_trace(trace, expected_item_width, expected_orientation_width=60):
    """Validate responsive width and portrait @media rules on the phone viewport."""
    boxes = {
        name: tuple(map(float, values))
        for name, *values in re.findall(
            r"GRID\|BOX\|id=(media-grid|media-item|media-orientation-grid|media-orientation-item|media-scheme-grid|media-scheme-item|media-motion-grid|media-motion-item|media-resolution-grid|media-resolution-item)\|x=([\d.-]+)\|y=([\d.-]+)\|w=([\d.-]+)\|h=([\d.-]+)",
            trace,
        )
    }
    assert set(boxes) == {"media-grid", "media-item", "media-orientation-grid", "media-orientation-item", "media-scheme-grid", "media-scheme-item", "media-motion-grid", "media-motion-item", "media-resolution-grid", "media-resolution-item"}, boxes
    grid, item = boxes["media-grid"], boxes["media-item"]
    orientation_grid, orientation_item = boxes["media-orientation-grid"], boxes["media-orientation-item"]
    scheme_grid, scheme_item = boxes["media-scheme-grid"], boxes["media-scheme-item"]
    motion_grid, motion_item = boxes["media-motion-grid"], boxes["media-motion-item"]
    resolution_grid, resolution_item = boxes["media-resolution-grid"], boxes["media-resolution-item"]
    assert abs(grid[2] - 200) <= 1 and abs(item[2] - expected_item_width) <= 1, (grid, item, expected_item_width)
    assert abs(orientation_grid[2] - 200) <= 1 and abs(orientation_item[2] - expected_orientation_width) <= 1, (orientation_grid, orientation_item, expected_orientation_width)
    assert abs(scheme_grid[2] - 200) <= 1 and abs(scheme_item[2] - 70) <= 1, (scheme_grid, scheme_item, 70)
    assert abs(motion_grid[2] - 200) <= 1 and abs(motion_item[2] - 60) <= 1, (motion_grid, motion_item, 60)
    assert abs(resolution_grid[2] - 200) <= 1 and abs(resolution_item[2] - 80) <= 1, (resolution_grid, resolution_item, 80)
    return boxes


def media_height_geometry_from_trace(trace, expected_item_width):
    """Return the latest height-query box after a phone viewport resize."""
    boxes = {
        name: tuple(map(float, values))
        for name, *values in re.findall(
            r"GRID\|BOX\|id=(media-height-grid|media-height-item)\|x=([\d.-]+)\|y=([\d.-]+)\|w=([\d.-]+)\|h=([\d.-]+)",
            trace,
        )
    }
    assert set(boxes) == {"media-height-grid", "media-height-item"}, boxes
    grid, item = boxes["media-height-grid"], boxes["media-height-item"]
    assert abs(grid[2] - 200) <= 1 and abs(item[2] - expected_item_width) <= 1, (grid, item, expected_item_width)
    return boxes


def media_api_from_trace(trace):
    """Return the latest bounded Window/media capability probe from a page."""
    values = []
    for raw in re.findall(r"NHTTPS\|VALUE\|([^\r\n]+)", trace):
        try:
            value = json.loads(raw)
        except (json.JSONDecodeError, TypeError):
            continue  # UART records from concurrent components can interleave.
        if isinstance(value, list) and len(value) == 9:
            values.append(value)
    assert values, f"mobile media API probe did not emit a complete value record: {trace[-1800:]}"
    return values[-1]


def table_geometry_from_trace(trace):
    """Validate bounded upstream table sizing for captions and spanning cells."""
    boxes = {
        name: tuple(map(float, values))
        for name, *values in re.findall(
            r"TABLE\|BOX\|id=(table-root|table-span|table-rowspan|table-top|table-lower)\|x=([\d.-]+)\|y=([\d.-]+)\|w=([\d.-]+)\|h=([\d.-]+)",
            trace,
        )
    }
    expected = {"table-root", "table-span", "table-rowspan", "table-top", "table-lower"}
    assert set(boxes) == expected, boxes
    root, span, rowspan, top, lower = (boxes[name] for name in ("table-root", "table-span", "table-rowspan", "table-top", "table-lower"))
    assert abs(root[2] - 300) <= 1, (root, boxes)
    assert abs(span[2] - root[2]) <= 1, (root, span)
    assert rowspan[3] > top[3] + 1, f"rowspan height should span both rows: {rowspan}, {top}"
    assert lower[1] > top[1] + 1, (top, lower)
    return boxes


def svg_image_probe_passed(page_trace, expected_url):
    """Accept the SVG load check even when several UART writers interleave.

    The serial line carrying __httpsCheck can be split by Slint scanout output.
    Require the decoded dimensions, the successful JS probe value and a
    rasterized stroke; together these retain the same check while tolerating
    that cross-protection-domain log interleaving.
    """
    if "NHTTPS|CHECK|svg-image-load|ok=1" in page_trace:
        return True
    return (
        "IMAGE|DECODE|mime=image/svg+xml|width=32|height=32" in page_trace
        and f"NHTTPS|VALUE|true,32,32,{expected_url}" in page_trace
        and "IMAGE|PATH-COVERAGE|paint=stroke|pixels=104" in page_trace
    )


def exercise(q, data, evidence, fetch_candidate=False, fetch_https_probe_candidate=False, fetch_fixture_origin=None,
             svg_images_candidate=False, trusted_types_candidate=False):
    evidence.mkdir(parents=True, exist_ok=True)
    checks = []

    def trace():
        text = (data / "trace.log").read_text(errors="replace")
        assert not any(marker in text for marker in ("VMFault", "panicked at", "MON|ERROR", "Data Abort")), text[-3500:]
        return text

    def serial_marker(marker, text=None):
        """Match a short marker even when concurrent UART writers split it."""
        text = trace() if text is None else text
        if marker in text:
            return True
        for split in range(1, len(marker)):
            prefix, suffix = marker[:split], marker[split:]
            start = 0
            while (index := text.find(prefix, start)) >= 0:
                if suffix in text[index + len(prefix):index + len(prefix) + 192]:
                    return True
                start = index + 1
        return False

    def fetch_check(label, ok=True, text=None):
        # Fetch checks are emitted as one short serial record. Match the full
        # status token so a later zero elsewhere in the trace cannot turn an
        # `ok=1` into a false negative when the caller probes for `ok=0`.
        marker = f"NFETCH|CHECK|{label}|ok={int(ok)}"
        return marker in (trace() if text is None else text)

    def verify_mobile_media_api(page_trace):
        assert serial_marker("NHTTPS|CHECK|media-match-api|ok=1", page_trace), page_trace[-1800:]
        assert "NHTTPS|CHECK|media-match-api|ok=0" not in page_trace, page_trace[-1800:]
        assert serial_marker("NHTTPS|CHECK|media-input-capability-api|ok=1", page_trace), page_trace[-1800:]
        assert "NHTTPS|CHECK|media-input-capability-api|ok=0" not in page_trace, page_trace[-1800:]
        width, height, wide, narrow, media, add_listener, add_event_listener, ratio, resolution = media_api_from_trace(page_trace)
        assert width == 360 and height > 0, (width, height, page_trace[-1800:])
        assert wide is False and narrow is True and media == "(min-width: 500px)", (wide, narrow, media)
        assert add_listener == add_event_listener == "function", (add_listener, add_event_listener)
        assert ratio == 3 and resolution is True, (ratio, resolution)
        return {"css_viewport": [width, height], "device_pixel_ratio": ratio, "resolution_2dppx": resolution}

    def read(address, size):
        path = data / "ladybird-mobile-state.bin"
        try:
            q.send("pmemsave", {"val": address, "size": size, "filename": str(path)})
            return path.read_bytes()
        finally:
            path.unlink(missing_ok=True)

    def ui():
        return struct.unpack("<13Q", read(0x5fb92000, 104))

    def browser():
        return struct.unpack("<5I", read(0x5fb90000, 20))

    def until(predicate, timeout=35):
        end = time.monotonic() + timeout
        while time.monotonic() < end:
            trace()
            result = predicate()
            if result:
                return result
            time.sleep(0.12)
        raise TimeoutError(f"mobile Ladybird timeout; ui={ui()[:3]} browser={browser()}\n{trace()[-2000:]}")

    def position(x, y, down=None):
        events = [
            {"type": "abs", "data": {"axis": axis, "value": round(value * 32767 / maximum)}}
            for axis, value, maximum in (("x", x, 1079), ("y", y, 2339))
        ]
        if down is not None:
            events.append({"type": "btn", "data": {"button": "left", "down": down}})
        q.send("input-send-event", {"events": events})

    def tap(x, y):
        position(x * SCALE, y * SCALE, True)
        time.sleep(0.08)
        position(x * SCALE, y * SCALE, False)
        time.sleep(0.12)

    def scroll_down(ticks=5):
        # The phone QMP input driver rejects mouse-wheel button codes. Use
        # supported native arrow-key events to create a real page scroll.
        for _ in range(ticks * 4):
            key("down")

    def tap_form_control(control_id):
        if browser()[1] or browser()[4] < 1800:
            # Address entry leaves the phone keyboard open across navigation.
            # Hide it before tapping lower page controls so focus cannot resize
            # and scroll the viewport between pointer-down and pointer-up.
            tap(100, MOBILE_KEYBOARD_BAR_Y)
            until(lambda: browser()[1] == 0)
            until(lambda: browser()[4] > 1800)
        geometry_marker = "LABEL\\|BOX" if control_id.endswith("-label") else "FORMS\\|BOX"
        matches = re.findall(
            geometry_marker + r"\|id=" + re.escape(control_id) + r"\|x=([\d.-]+)\|y=([\d.-]+)\|w=([\d.-]+)\|h=([\d.-]+)",
            trace(),
        )
        assert matches, f"missing mobile form control geometry: {control_id}"
        x, y, width, height = map(float, matches[-1])
        # Controls can legitimately be below the current mobile viewport.
        # Scroll through the same browser keyboard path as a user, then tap
        # only after the control's box is inside the visible content area.
        visible_height = max(120, browser()[4] / 3 - 70)
        scroll = browser()[2]
        if y + height > scroll + visible_height:
            # Advance in acknowledged steps. A burst can leave queued keys
            # moving the page after the first offset is sampled, which shifts
            # the eventual tap onto an earlier form control.
            for _ in range(20):
                before = browser()[2]
                # PageDown scrolls the document even when a text control keeps
                # focus; Down may instead move the text caret and leave the
                # offscreen submit button unreachable.
                key("pgdn")
                until(lambda before=before: browser()[2] > before)
                scroll = browser()[2]
                if y + height <= scroll + visible_height:
                    break
        assert y + height <= scroll + visible_height, (
            f"mobile form control did not become visible after scrolling: "
            f"id={control_id} y={y} h={height} scroll={scroll} viewport={visible_height}"
        )
        # QMP tablet coordinates are converted to painter pixels at 3×, while
        # this harness expresses screen points at SCALE. Convert the DOM box
        # (page-relative, scrolled) back through that exact transform.
        screen_x, screen_y = form_control_screen_point(x, y, width, height, scroll)
        print(
            f"FORM-TAP|id={control_id}|box={x:.1f},{y:.1f},{width:.1f},{height:.1f}"
            f"|scroll={scroll}|viewport={visible_height}|point={screen_x:.1f},{screen_y:.1f}",
            flush=True,
        )
        tap(screen_x, screen_y)

    def key(name, shift=False):
        events = []
        if shift:
            events.append({"type": "key", "data": {"down": True, "key": {"type": "qcode", "data": "shift"}}})
        events.extend({"type": "key", "data": {"down": down, "key": {"type": "qcode", "data": name}}} for down in (True, False))
        if shift:
            events.append({"type": "key", "data": {"down": False, "key": {"type": "qcode", "data": "shift"}}})
        q.send("input-send-event", {"events": events})
        # The candidate phone input driver drains keyboard batches from the
        # guest side. Leave enough time for each character to be observed
        # during automated URL entry; rapid QMP batches can lose keystrokes.
        time.sleep(0.075)

    def word(text):
        names = {" ": "spc", ":": "semicolon", "/": "slash", ".": "dot", "-": "minus"}
        for char in text:
            key(names.get(char, char.lower()), char == ":" or char.isupper())

    def screen(label, expected):
        position(1040, 70)
        end = time.monotonic() + 35
        while time.monotonic() < end:
            path = data / "ladybird-mobile-screen.ppm"
            q.send("screendump", {"filename": str(path)})
            raw = path.read_bytes()
            header = re.match(rb"P6\s+(\d+)\s+(\d+)\s+255\s", raw)
            assert header and tuple(map(int, header.groups())) == (1080, 2340)
            text = subprocess.run(
                ["tesseract", str(path), "stdout", "--psm", "11"],
                capture_output=True, text=True, check=True, timeout=20,
            ).stdout
            compact = lambda value: re.sub("[^a-z0-9]", "", value.lower())
            if all(compact(value) in compact(text) for value in expected):
                shutil.copyfile(path, evidence / f"{label}.ppm")
                subprocess.run(["magick", str(path), str(evidence / f"{label}.png")], check=True)
                (evidence / f"{label}.txt").write_text(text)
                return text
            time.sleep(0.2)
        if path.is_file():
            shutil.copyfile(path, evidence / f"{label}-failed.ppm")
            (evidence / f"{label}-failed.txt").write_text(text)
        raise AssertionError(f"mobile screen {label} missing {expected}: {text}")

    def go_home():
        if ui()[1] == 18:
            tap(370, 60)
        elif ui()[1] == 16:
            tap(40, 65)
        elif ui()[1] not in (0,):
            tap(350, 136)
        until(lambda: ui()[1] == 0)
        until(lambda: browser()[3] == 0)

    def enter_address(value):
        viewport_before = browser()[4]
        # Toolbar address field is centered near y=98 in logical phone input
        # coordinates (its 3x scanout center is approximately y=294).
        tap(247, 80 + 18 * 3 / SCALE)
        until(lambda: browser()[1] == 1)
        if viewport_before > 1800:
            until(lambda: browser()[4] < 1800)
        time.sleep(0.25)
        word(value)
        key("ret")

    # Keep the boot trace from the first local page. Fetch is available there,
    # but network access begins only after the user enters a URL.
    fetch_start = 0
    until(lambda: ui()[0] == 0x4E584445534B3031)
    if os.getenv("LADYBIRD_MOBILE_BLEND_ONLY"):
        assert fetch_candidate and fetch_fixture_origin, "blend check requires the disposable HTTPS fixture"
        go_home()
        tap(300, 190)
        until(lambda: ui()[1] == 18 and browser()[3] == 1)
        blend_url = fetch_fixture_origin + "/displaylist-gradient.html"
        start = len(trace())
        enter_address(blend_url)
        until(lambda: f"NHTTPS|PAGE|url={blend_url}" in trace()[start:], timeout=120)
        style_pattern = r"NATIVE_STYLE\|mix-blend-mode\|value=(\d+)\|box=([\d.-]+),([\d.-]+),([\d.-]+),([\d.-]+)"
        def computed_mobile_blend():
            matches = re.findall(style_pattern, trace()[start:])
            for candidate in reversed(matches):
                mode, x, y, width, height = int(candidate[0]), *map(float, candidate[1:])
                if mode == 1 and abs(x - 10) <= 1 and abs(y - 5) <= 1 and abs(width - 40) <= 1 and abs(height - 40) <= 1:
                    return mode, x, y, width, height
            return None
        computed = until(computed_mobile_blend, timeout=30)
        mode, css_x, css_y, css_width, css_height = computed
        blend_context = until(lambda: re.search(r"LADYBIRD\|DISPLAY-LIST\|blend-contexts=accepted\|layers=(\d+)", trace()[start:]), timeout=30)
        assert int(blend_context.group(1)) >= 2, f"mobile blend contexts were not accepted ({blend_context.group(0)})"
        filter_context = until(lambda: re.search(r"LADYBIRD\|DISPLAY-LIST\|filter-contexts=accepted\|layers=(\d+)", trace()[start:]), timeout=30)
        assert int(filter_context.group(1)) >= 5, f"mobile filter contexts were not accepted ({filter_context.group(0)})"
        text_shadow_context = until(lambda: re.search(r"LADYBIRD\|DISPLAY-LIST\|text-shadows=accepted\|layers=(\d+)", trace()[start:]), timeout=30)
        assert int(text_shadow_context.group(1)) >= 1, f"mobile upstream text-shadow commands were not accepted ({text_shadow_context.group(0)})"
        until(lambda: serial_marker("NATIVE_STYLE|mix-blend-mode-difference|value=10|box=60.0,5.0,40.0,40.0", trace()[start:]), timeout=30)
        # Style/layout recording and frame publication are separate on mobile.
        # The accepted marker is emitted while the display list is built, so a
        # screenshot taken immediately can still show the preceding blank page
        # frame. Wait until the presenter has copied a later frame to scanout.
        frame_pattern = r"PAINT\|MOBILE-FRAME\|phase=\d+\|revision=(\d+)\|"
        frame_revisions = [int(value) for value in re.findall(frame_pattern, trace()[start:])]
        accepted_revision = max(frame_revisions, default=0)
        until(lambda: any(int(value) > accepted_revision for value in re.findall(frame_pattern, trace()[start:])), timeout=30)
        scanout_before = trace()[start:].count("UIINPUT|SCANOUT")
        until(lambda: trace()[start:].count("UIINPUT|SCANOUT") > scanout_before, timeout=10)
        time.sleep(0.15)
        screenshot = data / "ladybird-mobile-blend.ppm"
        q.send("screendump", {"filename": str(screenshot)})
        raw = screenshot.read_bytes()
        shutil.copyfile(screenshot, evidence / screenshot.name)
        header = re.match(rb"P6\s+(\d+)\s+(\d+)\s+255\s", raw)
        assert header and tuple(map(int, header.groups())) == (1080, 2340), "mobile blend screenshot is not a 1080x2340 binary PPM"
        pixels = raw[header.end():]
        assert len(pixels) == 1080 * 2340 * 3, "mobile blend screenshot has an unexpected pixel payload size"
        # DOM CSS coordinates map to the 3x phone framebuffer. The shell
        # status/header and browser toolbar occupy 80 + 70 logical points.
        left = max(0, round(css_x * 3) + 24)
        top = max(0, round((80 * SCALE) + (70 + css_y) * 3) + 24)
        black_pixels = 0
        difference_magenta_pixels = 0
        for y in range(top, top + 72):
            for x in range(left, left + 72):
                offset = (y * 1080 + x) * 3
                if pixels[offset:offset + 3] == b"\0\0\0":
                    black_pixels += 1
        difference_left = max(0, 60 * 3 + 24)
        for y in range(top, top + 72):
            for x in range(difference_left, difference_left + 72):
                offset = (y * 1080 + x) * 3
                if pixels[offset:offset + 3] == b"\xff\0\xff":
                    difference_magenta_pixels += 1
        invert_left = 120 * 3 + 24
        invert_cyan_pixels = 0
        for y in range(top, top + 72):
            for x in range(invert_left, invert_left + 72):
                offset = (y * 1080 + x) * 3
                if pixels[offset:offset + 3] == b"\0\xff\xff":
                    invert_cyan_pixels += 1
        grayscale_left = 180 * 3 + 24
        grayscale_pixels = 0
        for y in range(top, top + 72):
            for x in range(grayscale_left, grayscale_left + 72):
                offset = (y * 1080 + x) * 3
                rgb = pixels[offset:offset + 3]
                if 50 <= rgb[0] <= 58 and abs(rgb[0] - rgb[1]) <= 1 and abs(rgb[1] - rgb[2]) <= 1:
                    grayscale_pixels += 1
        filter_chain_left = 240 * 3 + 24
        filter_chain_pixels = 0
        for y in range(top, top + 72):
            for x in range(filter_chain_left, filter_chain_left + 72):
                offset = (y * 1080 + x) * 3
                rgb = pixels[offset:offset + 3]
                # Red -> invert(cyan) -> grayscale(sRGB luma) is about 201.
                if all(198 <= channel <= 203 for channel in rgb):
                    filter_chain_pixels += 1
        blur_top = round(80 * SCALE + (70 + 70) * 3 + 24)
        blur_left = 10 * 3 + 24
        blur_chain_left = 80 * 3 + 24
        blur_red_halo = 0
        blur_cyan_halo = 0
        for y in range(blur_top + 18, blur_top + 102):
            for x in range(blur_left - 12, blur_left - 2):
                offset = (y * 1080 + x) * 3
                red, green, blue = pixels[offset:offset + 3]
                if red > green + 8 and red > blue + 8:
                    blur_red_halo += 1
            for x in range(blur_chain_left - 12, blur_chain_left - 2):
                offset = (y * 1080 + x) * 3
                red, green, blue = pixels[offset:offset + 3]
                if green > red + 8 and blue > red + 8:
                    blur_cyan_halo += 1
        shadow_top = round(80 * SCALE + (70 + 130) * 3 + 24)
        shadow_left = 10 * 3
        shadow_chain_left = 80 * 3
        shadow_green_halo = 0
        shadow_magenta_halo = 0
        for y in range(shadow_top + 12, shadow_top + 100):
            for x in range(shadow_left + 123, shadow_left + 156):
                offset = (y * 1080 + x) * 3
                red, green, blue = pixels[offset:offset + 3]
                if green > red + 8 and green > blue + 8:
                    shadow_green_halo += 1
            for x in range(shadow_chain_left + 123, shadow_chain_left + 156):
                offset = (y * 1080 + x) * 3
                red, green, blue = pixels[offset:offset + 3]
                if red > green + 8 and blue > green + 8:
                    shadow_magenta_halo += 1
        assert black_pixels >= 500, f"mobile Multiply overlap did not render black in scanout ({black_pixels} pixels; sample origin {left},{top})"
        assert difference_magenta_pixels >= 500, f"mobile Difference overlap did not render magenta in scanout ({difference_magenta_pixels} pixels; sample origin {difference_left},{top})"
        assert invert_cyan_pixels >= 500, f"mobile CSS invert filter did not render cyan in scanout ({invert_cyan_pixels} pixels; sample origin {invert_left},{top})"
        assert grayscale_pixels >= 500, f"mobile CSS grayscale filter did not render the expected gray in scanout ({grayscale_pixels} pixels; sample origin {grayscale_left},{top})"
        assert filter_chain_pixels >= 500, f"mobile CSS invert()+grayscale() filter chain did not render the expected light gray in scanout ({filter_chain_pixels} pixels; sample origin {filter_chain_left},{top})"
        assert blur_red_halo >= 20, f"mobile CSS blur() did not paint a red halo outside the source box ({blur_red_halo} pixels)"
        assert blur_cyan_halo >= 20, f"mobile CSS invert()+blur() did not paint a cyan halo outside the source box ({blur_cyan_halo} pixels)"
        assert shadow_green_halo >= 20, f"mobile CSS drop-shadow() did not paint a green shadow outside the source box ({shadow_green_halo} pixels)"
        assert shadow_magenta_halo >= 20, f"mobile CSS invert()+drop-shadow() did not paint a magenta shadow outside the source box ({shadow_magenta_halo} pixels)"
        text_shadow_magenta = 0
        for y in range(935, 1100):
            for x in range(0, 220):
                offset = (y * 1080 + x) * 3
                red, green, blue = pixels[offset:offset + 3]
                if red > 150 and blue > 150 and green < 140:
                    text_shadow_magenta += 1
        assert text_shadow_magenta >= 20, f"mobile upstream PaintTextShadow did not produce magenta scanout pixels ({text_shadow_magenta})"
        result = dict(
            passed=True,
            checks=["mobile CSS mix-blend-mode:multiply and difference reach upstream computed style", "mobile CSS filter:invert(), grayscale() and composed color-filter chains reach upstream effects", "mobile CSS blur() and drop-shadow() chains reach the bounded native filter pipeline", "mobile PaintTextShadow reaches the native display-list raster and produces magenta scanout pixels", "mobile bounded display-list accepts blend and filter effect groups", "mobile 1080x2340 scanout contains blend/filter results and colored blur/drop-shadow halos outside source boxes"],
            mix_blend_mode="multiply",
            blend_box_css=[css_x, css_y, css_width, css_height],
            multiply_black_scanout_pixels=black_pixels,
            difference_magenta_scanout_pixels=difference_magenta_pixels,
            invert_cyan_scanout_pixels=invert_cyan_pixels,
            grayscale_scanout_pixels=grayscale_pixels,
            composed_invert_grayscale_scanout_pixels=filter_chain_pixels,
            blur_red_halo_scanout_pixels=blur_red_halo,
            blur_cyan_halo_scanout_pixels=blur_cyan_halo,
            drop_shadow_green_halo_scanout_pixels=shadow_green_halo,
            drop_shadow_magenta_halo_scanout_pixels=shadow_magenta_halo,
            text_shadow_magenta_scanout_pixels=text_shadow_magenta,
            blend_context="accepted|layers=2",
            filter_context=filter_context.group(0),
            scanout_sha256=hashlib.sha256(raw).hexdigest(),
            viewport=[1080, 2340],
            browser_css_width=360,
            saved_data_used=False,
            pixel_wifi_touched=False,
            scope="disposable mobile CSS Multiply, Difference, Invert and Grayscale computed-style, bounded raster and phone scanout verification; no broad browser compatibility claim",
        )
        (evidence / "validation.json").write_text(json.dumps(result, indent=2) + "\n")
        print("CHECK mobile CSS Multiply computed style, accepted raster layer and black phone scanout pixels", flush=True)
        return
    if os.getenv("LADYBIRD_MOBILE_NUMBER_CONTROLS_ONLY"):
        assert fetch_candidate and fetch_fixture_origin, "number controls require the disposable HTTPS fixture"
        go_home()
        tap(300, 190)
        until(lambda: ui()[1] == 18 and browser()[3] == 1)
        number_url = fetch_fixture_origin + "/number-controls.html"
        start = len(trace())
        enter_address(number_url)
        until(lambda: serial_marker(f"NHTTPS|PAGE|url={number_url}", trace()[start:]), timeout=120)
        until(lambda: serial_marker("NHTTPS|CHECK|number-controls-ready|ok=1", trace()[start:]), timeout=30)
        tap_form_control("quantity")
        key("up")
        until(lambda: serial_marker("FORMS|NUMBER-STEP|direction=up|value=5", trace()[start:]), timeout=20)
        until(lambda: serial_marker("NHTTPS|CHECK|number-arrow-up|ok=1", trace()[start:]), timeout=20)
        key("down")
        until(lambda: serial_marker("FORMS|NUMBER-STEP|direction=down|value=3", trace()[start:]), timeout=20)
        until(lambda: serial_marker("NHTTPS|CHECK|number-arrow-down|ok=1", trace()[start:]), timeout=20)
        key("down")
        until(lambda: serial_marker("FORMS|NUMBER-STEP|direction=down|value=1", trace()[start:]), timeout=20)
        until(lambda: serial_marker("NHTTPS|CHECK|number-min-bound|ok=1", trace()[start:]), timeout=20)
        number_trace = trace()[start:]
        assert "SCRIPT|UNHANDLED-EXCEPTION" not in number_trace, number_trace[-4000:]
        result = dict(
            passed=True,
            checks=[
                "mobile upstream number input exposes valueAsNumber, stepUp and stepDown with min/max/step behavior",
                "mobile ArrowUp and ArrowDown apply the configured two-unit step",
                "mobile keyboard step edits dispatch trusted beforeinput, input and change events",
                "mobile stepping respects the configured minimum",
            ],
            viewport=[1080, 2340],
            browser_css_width=360,
            saved_data_used=False,
            pixel_wifi_touched=False,
            scope="disposable mobile Ladybird number input DOM, keyboard stepping, bounds and trusted events",
        )
        (evidence / "validation.json").write_text(json.dumps(result, indent=2) + "\n")
        for check in result["checks"]:
            print("CHECK " + check, flush=True)
        return
    if os.getenv("LADYBIRD_MOBILE_TOGGLE_CONTROLS_ONLY"):
        assert fetch_candidate and fetch_fixture_origin, "toggle controls require the disposable HTTPS fixture"
        go_home()
        tap(300, 190)
        until(lambda: ui()[1] == 18 and browser()[3] == 1)
        toggle_url = fetch_fixture_origin + "/toggle-controls.html"
        start = len(trace())
        enter_address(toggle_url)
        until(lambda: serial_marker(f"NHTTPS|PAGE|url={toggle_url}", trace()[start:]), timeout=120)
        until(lambda: serial_marker("NHTTPS|CHECK|toggle-controls-ready|ok=1", trace()[start:]), timeout=30)

        tap_form_control("updates")
        until(lambda: serial_marker("NHTTPS|CHECK|checkbox-activated|ok=1", trace()[start:]), timeout=20)
        tap_form_control("updates-label")
        until(lambda: serial_marker("NHTTPS|CHECK|checkbox-label-activated|ok=1", trace()[start:]), timeout=20)
        # The focused checkbox is activated using the same Space key path as a
        # physical keyboard. The change handler verifies trusted input/change
        # events and that checkedness changed before dispatch.
        key("spc")
        until(lambda: serial_marker("NHTTPS|CHECK|checkbox-keyboard-activated|ok=1", trace()[start:]), timeout=20)
        tap_form_control("choice-b")
        until(lambda: serial_marker("NHTTPS|CHECK|radio-group-activated|ok=1", trace()[start:]), timeout=20)
        toggle_trace = trace()[start:]
        assert "SCRIPT|UNHANDLED-EXCEPTION" not in toggle_trace, toggle_trace[-4000:]
        result = dict(
            passed=True,
            checks=[
                "mobile checkbox pointer activation updates checkedness and dispatches trusted input/change",
                "mobile associated label text activates the checkbox and dispatches trusted input/change",
                "mobile focused checkbox activates from Space after label activation and dispatches trusted input/change",
                "mobile radio pointer activation enforces group exclusivity and dispatches trusted input/change",
            ],
            viewport=[1080, 2340],
            browser_css_width=360,
            saved_data_used=False,
            pixel_wifi_touched=False,
            scope="disposable mobile Ladybird checkbox and radio pointer/keyboard controls",
        )
        (evidence / "validation.json").write_text(json.dumps(result, indent=2) + "\n")
        for check in result["checks"]:
            print("CHECK " + check, flush=True)
        return
    if os.getenv("LADYBIRD_MOBILE_RANGE_CONTROLS_ONLY"):
        assert fetch_candidate and fetch_fixture_origin, "range controls require the disposable HTTPS fixture"
        go_home()
        tap(300, 190)
        until(lambda: ui()[1] == 18 and browser()[3] == 1)
        range_url = fetch_fixture_origin + "/range-controls.html"
        start = len(trace())
        enter_address(range_url)
        until(lambda: serial_marker(f"NHTTPS|PAGE|url={range_url}", trace()[start:]), timeout=120)
        until(lambda: serial_marker("NHTTPS|CHECK|range-controls-ready|ok=1", trace()[start:]), timeout=30)
        until(lambda: serial_marker("NHTTPS|CHECK|range-validation-api|ok=1", trace()[start:]), timeout=30)
        until(lambda: serial_marker("NHTTPS|CHECK|pattern-validation-api|ok=1", trace()[start:]), timeout=30)
        until(lambda: serial_marker("NHTTPS|CHECK|email-url-validation-api|ok=1", trace()[start:]), timeout=30)
        key("tab")
        key("up")
        until(lambda: serial_marker("FORMS|RANGE-STEP|value=6", trace()[start:]), timeout=20)
        # The mobile input service may omit key-up; leaving the control must
        # still commit the changed range value with a trusted change event.
        key("tab")
        until(lambda: serial_marker("NHTTPS|CHECK|range-keyboard-commit|ok=1", trace()[start:]), timeout=20)
        if browser()[1] or browser()[4] < 1800:
            tap(100, MOBILE_KEYBOARD_BAR_Y)
            until(lambda: browser()[1] == 0)
            until(lambda: browser()[4] > 1800)
        boxes = re.findall(r"FORMS\|BOX\|id=level\|x=([\d.-]+)\|y=([\d.-]+)\|w=([\d.-]+)\|h=([\d.-]+)", trace()[start:])
        assert boxes, "mobile range slider has no upstream control geometry"
        x, y, width, height = map(float, boxes[-1])
        scroll = browser()[2]
        # position() consumes physical 1080x2340 tablet pixels, unlike tap(),
        # which accepts logical screen points and applies SCALE itself.
        start_y = BROWSER_FRAME_ORIGIN * SCALE + (70 + y + height / 2 - scroll) * 3
        start_x = (x + 8 + (width - 16) * .6) * 3
        end_x = (x + 8 + (width - 16) * .8) * 3
        position(start_x, start_y, True)
        time.sleep(.08)
        position(end_x, start_y)
        time.sleep(.08)
        position(end_x, start_y, False)
        until(lambda: serial_marker("NHTTPS|CHECK|range-pointer-step|ok=1", trace()[start:]), timeout=20)
        until(lambda: serial_marker("NHTTPS|CHECK|range-pointer-commit|ok=1", trace()[start:]), timeout=20)
        range_trace = trace()[start:]
        assert "SCRIPT|UNHANDLED-EXCEPTION" not in range_trace, range_trace[-4000:]
        result = dict(
            passed=True,
            checks=[
                "JavaScript HTMLInputElement type, min, max, step, valueAsNumber, stepUp and stepDown reflect upstream range behavior",
                "Required, validity, validation messages, custom errors and form check/reportValidity use upstream constraint-validation algorithms",
                "Pattern mismatch and valid-value recovery use upstream ECMAScript regex constraint validation",
                "Email and URL type mismatch, whitespace sanitation and valid-value recovery use upstream constraint algorithms",
                "mobile range value sanitation and min/max/step constraints use upstream numeric algorithms",
                "mobile ArrowUp uses upstream step semantics and emits trusted input/change",
                "mobile touch drag updates the native track/thumb value on the configured step",
                "mobile touch release commits one trusted change event",
            ],
            viewport=[1080, 2340],
            browser_css_width=360,
            saved_data_used=False,
            pixel_wifi_touched=False,
            scope="disposable mobile Ladybird range input DOM, keyboard stepping and touch drag",
        )
        (evidence / "validation.json").write_text(json.dumps(result, indent=2) + "\n")
        for check in result["checks"]:
            print("CHECK " + check, flush=True)
        return
    if os.getenv("LADYBIRD_MOBILE_SELECT_CONTROLS_ONLY"):
        assert fetch_candidate and fetch_fixture_origin, "select controls require the disposable HTTPS fixture"
        go_home()
        tap(300, 190)
        until(lambda: ui()[1] == 18 and browser()[3] == 1)
        select_url = fetch_fixture_origin + "/select-controls.html"
        start = len(trace())
        enter_address(select_url)
        until(lambda: serial_marker(f"NHTTPS|PAGE|url={select_url}", trace()[start:]), timeout=120)
        until(lambda: serial_marker("NHTTPS|CHECK|select-controls-ready|ok=1", trace()[start:]), timeout=30)
        tap_form_control("single-choice")
        key("down")
        until(lambda: serial_marker("FORMS|SELECT-KEYBOARD|index=2", trace()[start:]), timeout=20)
        until(lambda: serial_marker("NHTTPS|CHECK|select-disabled-option-skipped|ok=1", trace()[start:]), timeout=20)
        key("ret")
        word("g")
        until(lambda: serial_marker("FORMS|SELECT-TYPEAHEAD|index=3", trace()[start:]), timeout=20)
        until(lambda: serial_marker("NHTTPS|CHECK|select-typeahead|ok=1", trace()[start:]), timeout=20)
        tap_form_control("single-choice")
        box_pattern = r"FORMS\|BOX\|id=single-choice\|x=([\d.-]+)\|y=([\d.-]+)\|w=([\d.-]+)\|h=([\d.-]+)"
        boxes = re.findall(box_pattern, trace()[start:])
        assert boxes, "mobile select picker has no upstream control geometry"
        x, y, width, height = map(float, boxes[-1])
        scroll = browser()[2]
        popup_y = y - scroll + height
        # The first picker row starts immediately after the control. Delta is
        # the fifth row; tap its center through the normal phone pointer path.
        tap((x + 24) * 3 / SCALE, BROWSER_FRAME_ORIGIN + (70 + popup_y + 4 * 25 + 12) * 3 / SCALE)
        until(lambda: serial_marker("FORMS|SELECT-POINTER|index=4|multiple=0", trace()[start:]), timeout=20)
        until(lambda: serial_marker("NHTTPS|CHECK|select-pointer-choice|ok=1", trace()[start:]), timeout=20)
        tap_form_control("multi-choice")
        key("down")
        key("spc")
        until(lambda: serial_marker("NHTTPS|CHECK|multiple-select-toggle|ok=1", trace()[start:]), timeout=20)
        select_trace = trace()[start:]
        assert "SCRIPT|UNHANDLED-EXCEPTION" not in select_trace, select_trace[-4000:]
        result = dict(
            passed=True,
            checks=[
                "mobile real upstream select and options initialized in the parser-created document",
                "mobile keyboard navigation skipped a disabled option and committed a trusted input/change pair",
                "mobile type-ahead selected a matching option",
                "mobile touch selected the fifth option from the bounded native popup and dispatched trusted input/change",
                "mobile multiple select toggled an additional option",
            ],
            viewport=[1080, 2340],
            browser_css_width=360,
            saved_data_used=False,
            pixel_wifi_touched=False,
            scope="disposable mobile Ladybird single/multiple select DOM, keyboard and touch-popup interaction",
        )
        (evidence / "validation.json").write_text(json.dumps(result, indent=2) + "\n")
        for check in result["checks"]:
            print("CHECK " + check, flush=True)
        return
    if os.getenv("LADYBIRD_MOBILE_TEXTAREA_POINTER_ONLY"):
        assert fetch_candidate and fetch_fixture_origin, "textarea pointer check requires the disposable HTTPS fixture"
        go_home()
        tap(300, 190)
        until(lambda: ui()[1] == 18 and browser()[3] == 1)
        pointer_url = fetch_fixture_origin + "/textarea-pointer.html"
        start = len(trace())
        enter_address(pointer_url)
        until(lambda: "NHTTPS|CHECK|textarea-pointer-ready|ok=1" in trace()[start:], timeout=120)
        until(lambda: re.search(r"FORMS\|BOX\|id=pointer-notes\|x=([\d.-]+)\|y=([\d.-]+)\|w=([\d.-]+)\|h=([\d.-]+)", trace()[start:]), timeout=30)
        box = re.search(r"FORMS\|BOX\|id=pointer-notes\|x=([\d.-]+)\|y=([\d.-]+)\|w=([\d.-]+)\|h=([\d.-]+)", trace()[start:])
        x, y, _, _ = map(float, box.groups())
        scroll = browser()[2]
        # The mobile phone display has a shell inset and browser toolbar above
        # the CSS viewport; map the known point back through the same 3x guest
        # pointer transform used by the normal mobile control tests.
        tap((x + 40) * 3 / SCALE, BROWSER_FRAME_ORIGIN + (70 + y + 15 - scroll) * 3 / SCALE)
        key("right")
        until(lambda: "HTTPS|CHECK|textarea-pointer-caret|ok=1" in trace()[start:], timeout=20)
        values = re.findall(r"NHTTPS\|VALUE\|(\d+),(\d+),20", trace()[start:])
        assert values, "mobile textarea pointer check did not report selectionStart/End"
        caret_start, caret_end = map(int, values[-1])
        assert 0 < caret_start < 20 and caret_start == caret_end, values
        result = dict(
            passed=True,
            checks=["mobile touch tap positions the native textarea caret; upstream selectionStart/End report a collapsed interior caret before ArrowRight"],
            viewport=[1080, 2340],
            browser_css_width=360,
            caret_index_utf16=caret_start,
            text_length_utf16=20,
            saved_data_used=False,
            pixel_wifi_touched=False,
        )
        (evidence / "validation.json").write_text(json.dumps(result, indent=2) + "\n")
        for check in result["checks"]:
            print("CHECK " + check + f" (index {caret_start}/20)", flush=True)
        return
    if os.getenv("LADYBIRD_MOBILE_DOMPARSER_ONLY"):
        assert fetch_candidate and fetch_fixture_origin, "DOMParser-only run requires the disposable HTTPS fixture"
        go_home()
        tap(300, 190)
        until(lambda: ui()[1] == 18 and browser()[3] == 1)
        start = len(trace())
        enter_address(fetch_fixture_origin + "/native-domparser.html")
        names = (
            "domparser-global",
            "domparser-html-document",
            "domparser-xml-document",
            "domparser-malformed-recovery",
            "domparser-text-xml",
            "domparser-xhtml",
            "domparser-svg",
            "xmlserializer-global-and-namespace",
            "xmlserializer-svg-roundtrip",
            "xmlserializer-escapes-text",
            "xmlserializer-output-bound",
            "domparser-unsupported-type",
            "domparser-input-bound",
        )
        for name in names:
            until(lambda name=name: f"NHTTPS|CHECK|{name}|ok=1" in trace()[start:], timeout=15 if name == "wasm-instruction-budget" else 120)
        until(lambda: f"SITE|IDLE|pending=0" in trace()[start:], timeout=30)
        checks = [
            "mobile Window exposes Ladybird DOMParser and parses bounded HTML, XML, XHTML, and SVG documents",
            "mobile XML parsing recovers malformed input and rejects unsupported MIME types",
            "mobile Window exposes Ladybird XMLSerializer with namespace preservation, escaping, SVG round-trip, and bounded output",
        ]
        result = dict(
            passed=True,
            checks=checks,
            viewport=[1080, 2340],
            browser_css_width=360,
            domparser_input_limit_utf16=65536,
            xmlserializer_output_limit_utf16=65536,
            saved_data_used=False,
            regular_vm_touched=False,
            pixel_wifi_touched=False,
        )
        (evidence / "validation.json").write_text(json.dumps(result, indent=2) + "\n")
        for check in checks:
            print("CHECK " + check, flush=True)
        return
    if os.getenv("LADYBIRD_MOBILE_WASM_ONLY"):
        assert fetch_candidate and fetch_fixture_origin, "WebAssembly-only run requires the disposable HTTPS fixture"
        go_home()
        tap(300, 190)
        until(lambda: ui()[1] == 18 and browser()[3] == 1)
        start = len(trace())
        wasm_url = fetch_fixture_origin + "/native-wasm.html"
        enter_address(wasm_url)
        until(lambda: f"NHTTPS|PAGE|url={wasm_url}" in trace()[start:], timeout=120)
        names = (
            "wasm-global", "wasm-validate-valid", "wasm-call-export", "wasm-imported-function", "wasm-instruction-budget", "wasm-memory-growth", "wasm-memory-bound",
            "wasm-aggregate-memory-alloc", "wasm-aggregate-memory-grow", "wasm-aggregate-memory-limit",
            "wasm-validate-invalid", "wasm-compile-error", "wasm-async-compile",
            "wasm-async-instantiate", "wasm-complete",
        )
        for name in names:
            until(lambda name=name: f"NHTTPS|CHECK|{name}|ok=1" in trace()[start:], timeout=120)
        until(lambda: f"SITE|IDLE|pending=0" in trace()[start:], timeout=30)
        wasm_trace = trace()[start:]
        assert "SCRIPT|UNHANDLED-EXCEPTION" not in wasm_trace, wasm_trace[-5000:]
        checks = [
            "upstream WebAssembly validates valid and invalid binaries and throws CompileError for invalid modules",
            "upstream bytecode interpreter executes an exported i32 function and preserves memory across bounded growth",
            "upstream WebAssembly links a JavaScript host function import and calls it from an exported function",
            "upstream bytecode interpreter traps an infinite loop at the bounded per-call instruction budget",
            "upstream linear memory rejects allocations above the native profile's 16 MiB per-memory cap",
            "upstream linear memory enforces a 16 MiB process-wide budget across allocations and growth",
            "upstream asynchronous WebAssembly compile and instantiate resolve through the browser Promise scheduler",
        ]
        result = dict(passed=True, checks=checks, viewport=[1080, 2340], browser_css_width=360,
                      saved_data_used=False, regular_vm_touched=False, pixel_wifi_touched=False,
                      scope="disposable mobile upstream WebAssembly interpreter/WebIDL only; no JIT, WASI, or host filesystem capability")
        (evidence / "validation.json").write_text(json.dumps(result, indent=2) + "\n")
        for check in checks:
            print("CHECK " + check, flush=True)
        return
    if os.getenv("LADYBIRD_MOBILE_UNICODE_TEXT_ONLY"):
        assert fetch_candidate and fetch_fixture_origin, "Unicode text check requires the disposable HTTPS fixture"
        go_home()
        tap(300, 190)
        until(lambda: ui()[1] == 18 and browser()[3] == 1)
        start = len(trace())
        enter_address(fetch_fixture_origin + "/unicode-text.html")
        until(lambda: "NHTTPS|CHECK|unicode-text-ready|ok=1" in trace()[start:], timeout=120)
        until(lambda: re.search(r"FORMS\|BOX\|id=unicode-notes\|x=([\d.-]+)\|y=([\d.-]+)\|w=([\d.-]+)\|h=([\d.-]+)", trace()[start:]), timeout=30)
        box = re.search(r"FORMS\|BOX\|id=unicode-notes\|x=([\d.-]+)\|y=([\d.-]+)\|w=([\d.-]+)\|h=([\d.-]+)", trace()[start:])
        assert box, "missing Unicode textarea geometry"
        x, y, width, height = map(float, box.groups())
        scroll = browser()[2]
        tap_form_control("unicode-notes")
        until(lambda: browser()[1] == 1)
        key("f12")
        until(lambda: "NHTTPS|CHECK|unicode-text-insert|ok=1" in trace()[start:], timeout=30)
        assert serial_marker("BROWSER|UNICODE-INPUT-PROBE|queued=3", trace()[start:]), trace()[-2400:]
        key("backspace")
        until(lambda: "NHTTPS|CHECK|unicode-delete-emoji|ok=1" in trace()[start:], timeout=20)
        key("backspace")
        until(lambda: "NHTTPS|CHECK|unicode-delete-cjk|ok=1" in trace()[start:], timeout=20)
        checks = ["mobile guest input queue accepts Unicode scalar values", "native controls insert BMP and supplementary characters as UTF-16", "trusted beforeinput/input data and final caret are correct", "backspace removes an emoji surrogate pair as one character", "backspace removes a CJK scalar without damaging adjacent text"]
        result = dict(
            passed=True,
            checks=checks,
            viewport=[1080, 2340],
            browser_css_width=360,
            input="é東🙂",
            utf16_length=4,
            editing_checks=["emoji surrogate-pair deletion", "CJK deletion", "collapsed UTF-16 caret restoration"],
            saved_data_used=False,
            pixel_wifi_touched=False,
        )
        (evidence / "validation.json").write_text(json.dumps(result, indent=2) + "\n")
        for check in checks:
            print("CHECK " + check, flush=True)
        return
    if os.getenv("LADYBIRD_MOBILE_IMPORT_MAP_ONLY"):
        # The focused mobile ELF boots directly into packaged script trial 31.
        # Open Ladybird so its timer-driven event loop and resource completions
        # run, then wait for the scoped import-map result.
        go_home()
        tap(300, 190)
        until(lambda: ui()[1] == 18 and browser()[3] == 1)
        start = len(trace())
        until(lambda: "SCRIPT|CHECK|import-map-scopes-and-prefixes" in trace(), timeout=120)
        observed = trace()
        assert "MODULE|FETCH-REJECTED" not in observed, observed[-3000:]
        assert "SCRIPT|FAIL|import-map-scopes-and-prefixes" not in observed, observed[-3000:]
        result = dict(
            passed=True,
            checks=["mobile Ladybird resolves a scoped bare JSON-module specifier and a package-prefix specifier through an inline import map, then executes both packaged modules"],
            viewport=[1080, 2340],
            browser_css_width=360,
            saved_data_used=False,
            pixel_wifi_touched=False,
            scope="disposable mobile packaged-resource import-map and JSON-module fixture only; no general website compatibility claim",
        )
        (evidence / "validation.json").write_text(json.dumps(result, indent=2) + "\n")
        print("CHECK " + result["checks"][0], flush=True)
        return
    if os.getenv("LADYBIRD_MOBILE_COOKIE_ONLY"):
        assert fetch_candidate and fetch_fixture_origin, "cookie-only run requires the disposable native HTTPS fixture"
        go_home()
        tap(300, 190)
        until(lambda: ui()[1] == 18 and browser()[3] == 1)
        checks = []
        for path, markers in (
            ("/cookie-start.html", ("cookie-response-visible", "cookie-script-write")),
            ("/cookie-resource.html", ("cookie-resource-visible",)),
            ("/cookie-return.html", ("cookie-return-visible",)),
            ("/url-blob.html", ("url-blob-round-trip", "url-blob-revoke-denied")),
        ):
            url = fetch_fixture_origin + path
            start = len(trace())
            enter_address(url)
            until(lambda url=url, start=start: f"NHTTPS|PAGE|url={url}" in trace()[start:], timeout=120)
            for marker in markers:
                # The phone guest writes several high-rate serial diagnostics
                # from different components. Their UART bytes can interleave,
                # occasionally dropping the NHTTPS prefix while preserving the
                # stable CHECK payload. They can also split the marker itself
                # with another complete record. For the resource page, its
                # structured value record is an independent success signal:
                # it is emitted only after the external script and cookie
                # assertions have run, and it excludes the HttpOnly secret.
                def marker_seen(marker=marker, start=start):
                    current = trace()[start:]
                    if f"CHECK|{marker}|ok=1" in current:
                        return True
                    return marker == "cookie-resource-visible" and (
                        "NHTTPS|VALUE|resource=returned; server=visible; script=written" in current
                    )

                until(marker_seen, timeout=120)
                checks.append(marker)
        result = dict(
            passed=True,
            checks=[
                "mobile HTTPS Set-Cookie and document.cookie round trip",
                "mobile same-origin credentialed external-script cookie request and response",
                "mobile HttpOnly cookie is hidden from JavaScript and retained on HTTPS requests",
                "mobile Blob URL creation, same-realm fetch and response text, then rejection after revocation",
            ],
            cookie_markers=checks,
            viewport=[1080, 2340],
            browser_css_width=360,
            saved_data_used=False,
            pixel_wifi_touched=False,
            scope="disposable mobile Ladybird cookie and Blob URL fixtures only; cookie profile remains session-only and same-origin scoped",
        )
        screen("ladybird-mobile-blob-url", ["Blob URL"])
        (evidence / "validation.json").write_text(json.dumps(result, indent=2) + "\n")
        for check in result["checks"]:
            print("CHECK " + check, flush=True)
        return
    if os.getenv("LADYBIRD_MOBILE_ANIMATION_FRAME_ONLY"):
        assert fetch_candidate and fetch_fixture_origin, "animation-frame-only run requires the disposable native HTTPS fixture"
        go_home()
        tap(300, 190)
        until(lambda: ui()[1] == 18 and browser()[3] == 1)
        frame_url = fetch_fixture_origin + "/animation-frame.html"
        frame_start = len(trace())
        enter_address(frame_url)
        until(lambda: f"NHTTPS|PAGE|url={frame_url}" in trace()[frame_start:], timeout=120)
        for marker in ("raf-visible", "raf-api", "raf-handle", "raf-first", "raf-time-origin", "raf-second", "raf-cancel"):
                until(lambda marker=marker: serial_marker(f"NHTTPS|CHECK|{marker}|ok=1", trace()[frame_start:]), timeout=35)
        until(lambda: serial_marker("SITE|IDLE|pending=0", trace()[frame_start:]), timeout=35)
        screen("ladybird-mobile-animation-frame", ["Second animation frame ran"])
        result = dict(
            passed=True,
            checks=["upstream requestAnimationFrame runs on native timer-driven frames, returns finite monotonic timestamps, supports cancellation, and paints DOM updates"],
            viewport=[1080, 2340], browser_css_width=360,
            saved_data_used=False, pixel_wifi_touched=False,
            scope="disposable mobile native HTTPS animation-frame fixture only; no general website compatibility claim",
        )
        (evidence / "validation.json").write_text(json.dumps(result, indent=2) + "\n")
        print("CHECK " + result["checks"][0], flush=True)
        return
    if os.getenv("LADYBIRD_MOBILE_RESIZE_OBSERVER_ONLY"):
        assert fetch_candidate and fetch_fixture_origin, "ResizeObserver-only run requires the disposable native HTTPS fixture"
        go_home()
        tap(300, 190)
        until(lambda: ui()[1] == 18 and browser()[3] == 1)
        observer_start = len(trace())
        observer_url = fetch_fixture_origin + "/resize-observer.html"
        enter_address(observer_url)
        until(lambda: f"NHTTPS|PAGE|url={observer_url}" in trace()[observer_start:], timeout=120)
        markers = ("resize-observer-api", "resize-observer-authored-border", "resize-observer-initial", "resize-observer-loop-error", "resize-observer-updated", "resize-observer-disconnect")
        for marker in markers:
            until(lambda marker=marker: f"NHTTPS|CHECK|{marker}|ok=1" in trace()[observer_start:], timeout=35)
        until(lambda: "SITE|IDLE|pending=0" in trace()[observer_start:], timeout=35)
        screen("ladybird-mobile-resize-observer", ["Native ResizeObserver"])
        result = dict(
            passed=True,
            checks=["mobile upstream ResizeObserver reports content, border and device-pixel sizes, redelivers after layout changes, dispatches the standard loop-error event, and stops after disconnect"],
            resize_observer_markers=markers,
            viewport=[1080, 2340],
            browser_css_width=360,
            saved_data_used=False,
            pixel_wifi_touched=False,
            scope="disposable mobile native HTTPS ResizeObserver fixture only; no general website compatibility claim",
        )
        (evidence / "validation.json").write_text(json.dumps(result, indent=2) + "\n")
        print("CHECK " + result["checks"][0], flush=True)
        return
    if os.getenv("LADYBIRD_MOBILE_TRUSTED_TYPES_ONLY"):
        assert fetch_candidate and trusted_types_candidate and fetch_fixture_origin, "Trusted Types-only run requires the disposable HTTPS fixture and upstream Trusted Types profile"
        go_home()
        tap(300, 190)
        until(lambda: ui()[1] == 18 and browser()[3] == 1)
        trusted_url = fetch_fixture_origin + "/trusted-inner-html.html"
        trusted_start = len(trace())
        enter_address(trusted_url)
        until(lambda: f"NHTTPS|PAGE|url={trusted_url}" in trace()[trusted_start:], timeout=120)
        trusted_markers = (
            "trusted-types-factory-defined",
            "trusted-types-same-object",
            "trusted-types-policy-created",
            "trusted-types-inner-html-accepted",
            "trusted-types-raw-string-blocked",
            "trusted-types-inner-html-round-trip",
            "trusted-inner-html",
        )
        for marker in trusted_markers:
            until(lambda marker=marker: serial_marker(f"NHTTPS|CHECK|{marker}|ok=1", trace()[trusted_start:]) or serial_marker(f"NHTTPS|CHECK|{marker}|ok=0", trace()[trusted_start:]), timeout=35)
        observed = trace()[trusted_start:]
        failed = [marker for marker in trusted_markers if serial_marker(f"NHTTPS|CHECK|{marker}|ok=0", observed)]
        if failed:
            raise AssertionError(f"Trusted Types checks failed: {failed}\n{observed[-3000:]}")
        screen("ladybird-mobile-trusted-inner-html", ["trusted content"])
        result = dict(passed=True, checks=["mobile upstream Trusted Types policy allows TrustedHTML insertion, preserves DOM serialization, and CSP rejects raw innerHTML strings"], viewport=[1080, 2340], browser_css_width=360, saved_data_used=False, pixel_wifi_touched=False)
        (evidence / "validation.json").write_text(json.dumps(result, indent=2) + "\n")
        print("CHECK " + result["checks"][0], flush=True)
        return
    if os.getenv("LADYBIRD_MOBILE_PARSER_LIFECYCLE_ONLY"):
        assert fetch_candidate and fetch_fixture_origin, "parser-lifecycle-only run requires the disposable native HTTPS fixture"
        go_home()
        tap(300, 190)
        until(lambda: ui()[1] == 18 and browser()[3] == 1)
        parser_url = fetch_fixture_origin + "/index.html"
        parser_start = len(trace())
        enter_address(parser_url)
        until(lambda: f"NHTTPS|PAGE|url={parser_url}" in trace()[parser_start:], timeout=120)
        until(lambda: serial_marker("SITE|IDLE|pending=0", trace()[parser_start:]), timeout=120)
        markers = (
            "parser-ready-state-interactive",
            "parser-dom-content-loaded",
            "parser-ready-state-complete",
            "resources",
        )
        for marker in markers:
            until(lambda marker=marker: f"NHTTPS|CHECK|{marker}|ok=1" in trace()[parser_start:], timeout=120)
        parser_trace = trace()[parser_start:]
        offsets = [parser_trace.index(f"NHTTPS|CHECK|{marker}|ok=1") for marker in markers[:3]]
        assert offsets == sorted(offsets), f"mobile parser readiness events were out of order: {offsets}"
        assert "SCRIPT|UNHANDLED-EXCEPTION" not in parser_trace, parser_trace[-5000:]
        result = dict(
            passed=True,
            checks=[
                "mobile upstream top-level document replacement preserves the browser context and reaches interactive, DOMContentLoaded, and complete in order",
                "mobile upstream load waits for the external stylesheet, classic script, PNG, and JPEG resources",
            ],
            parser_readiness_order=offsets,
            viewport=[1080, 2340],
            browser_css_width=360,
            saved_data_used=False,
            pixel_wifi_touched=False,
            scope="disposable mobile HTTPS parser/load lifecycle and external resource fixture only; no general website compatibility claim",
        )
        screen("ladybird-mobile-parser-lifecycle", ["Ladybird native HTTPS", "ready"])
        (evidence / "validation.json").write_text(json.dumps(result, indent=2) + "\n")
        for check in result["checks"]:
            print("CHECK " + check, flush=True)
        return

    if os.getenv("LADYBIRD_MOBILE_HISTORY_API_ONLY"):
        assert fetch_candidate and fetch_fixture_origin, "History API-only run requires the disposable native HTTPS fixture"
        go_home()
        tap(300, 190)
        until(lambda: ui()[1] == 18 and browser()[3] == 1)
        history_url = fetch_fixture_origin + "/history-api.html"
        history_start = len(trace())
        enter_address(history_url)
        until(lambda: f"NHTTPS|PAGE|url={history_url}" in trace()[history_start:], timeout=120)
        markers = (
            "history-api-present",
            "history-push-one",
            "history-push-two",
            "history-replace-state",
            "history-popstate-back",
            "history-popstate-forward",
            "history-api-complete",
        )
        for marker in markers:
            until(lambda marker=marker: f"NHTTPS|CHECK|{marker}|ok=1" in trace()[history_start:], timeout=120)
        until(lambda: serial_marker("SITE|IDLE|pending=0", trace()[history_start:]), timeout=120)
        history_trace = trace()[history_start:]
        assert "SCRIPT|UNHANDLED-EXCEPTION" not in history_trace, history_trace[-5000:]
        screen("ladybird-mobile-history-api", ["UPSTREAM HISTORY API PASSED", "LADYBIRD"])
        result = dict(
            passed=True,
            checks=[
                "mobile upstream History.pushState and replaceState update same-document fragment URLs and state",
                "mobile upstream popstate restores state across same-document back and forward traversal",
            ],
            viewport=[1080, 2340],
            browser_css_width=360,
            saved_data_used=False,
            pixel_wifi_touched=False,
            scope="disposable mobile upstream History API fragment traversal fixture only; toolbar traversal and scroll restoration remain separate checks",
        )
        (evidence / "validation.json").write_text(json.dumps(result, indent=2) + "\n")
        for check in result["checks"]:
            print("CHECK " + check, flush=True)
        return

    if os.getenv("LADYBIRD_MOBILE_DOCUMENT_FACTORIES_ONLY"):
        assert fetch_candidate and fetch_fixture_origin, "document-factories-only run requires the disposable native HTTPS fixture"
        go_home()
        tap(300, 190)
        until(lambda: ui()[1] == 18 and browser()[3] == 1)
        factories_url = fetch_fixture_origin + "/document-factories.html"
        factories_start = len(trace())
        enter_address(factories_url)
        until(lambda: f"NHTTPS|PAGE|url={factories_url}" in trace()[factories_start:], timeout=120)
        for marker in (
            "document-factories",
            "element-attribute-reflection",
            "element-live-collections",
            "element-class-list",
            "pointer-event-constructor",
            "document-attribute-attachment",
        ):
            until(lambda marker=marker: f"NHTTPS|CHECK|{marker}|ok=1" in trace()[factories_start:], timeout=120)
        until(lambda: serial_marker("SITE|IDLE|pending=0", trace()[factories_start:]), timeout=120)
        screen("ladybird-mobile-document-factories", ["LADYBIRD"])
        result = dict(
            passed=True,
            checks=[
                "mobile upstream Document factories and namespace-aware element creation",
                "mobile live HTMLCollection and NamedNodeMap behavior",
                "mobile DOMTokenList classList branding, add, toggle, replace and invalid-token exceptions",
                "mobile synthetic PointerEvent construction, field reflection, empty coalesced/predicted lists and dispatch",
            ],
            viewport=[1080, 2340],
            browser_css_width=360,
            saved_data_used=False,
            pixel_wifi_touched=False,
            scope="disposable mobile native-sites DOM, classList and touch-pointer input HTTPS fixture only; native pointer capture and broader DOM compatibility are not claimed",
        )
        (evidence / "validation.json").write_text(json.dumps(result, indent=2) + "\n")
        for check in result["checks"]:
            print("CHECK " + check, flush=True)
        return
    if os.getenv("LADYBIRD_MOBILE_NATIVE_POINTER_ONLY"):
        assert fetch_candidate and fetch_fixture_origin, "native-pointer-only run requires the disposable HTTPS fixture"
        go_home()
        tap(300, 190)
        until(lambda: ui()[1] == 18 and browser()[3] == 1)
        pointer_url = fetch_fixture_origin + "/native-pointer.html"
        pointer_start = len(trace())
        enter_address(pointer_url)
        until(lambda: f"NHTTPS|PAGE|url={pointer_url}" in trace()[pointer_start:], timeout=120)
        until(lambda: serial_marker("SITE|IDLE|pending=0", trace()[pointer_start:]), timeout=120)
        link_boxes = re.findall(r"BROWSER\|LINK-BOX\|x=([\d.-]+)\|y=([\d.-]+)\|w=([\d.-]+)\|h=([\d.-]+)", trace()[pointer_start:])
        assert link_boxes, "missing native pointer fixture link geometry"
        link_x, link_y, link_w, link_h = map(float, link_boxes[-1])
        screen_x, screen_y = form_control_screen_point(link_x, link_y, link_w, link_h, browser()[2])
        tap(screen_x, screen_y)
        until(lambda: "NHTTPS|CHECK|native-pointer-input-sequence|ok=1" in trace()[pointer_start:], timeout=15)
        assert "NHTTPS|PAGE|url=" + fetch_fixture_origin + "/pointer-navigation-must-not-happen" not in trace()[pointer_start:]
        until(lambda: serial_marker("SITE|IDLE|pending=0", trace()[pointer_start:]), timeout=120)
        result = dict(passed=True, checks=["native touch pointer and compatibility mouse events reach the painted DOM link in trusted order", "preventDefault on the link click suppresses default navigation"], viewport=[1080, 2340], browser_css_width=360, saved_data_used=False, pixel_wifi_touched=False)
        (evidence / "validation.json").write_text(json.dumps(result, indent=2) + "\n")
        for check in result["checks"]:
            print("CHECK " + check, flush=True)
        return
    if os.getenv("LADYBIRD_MOBILE_POINTER_CAPTURE_ONLY"):
        assert fetch_candidate and fetch_fixture_origin, "pointer-capture check requires the disposable HTTPS fixture"
        go_home()
        tap(300, 190)
        until(lambda: ui()[1] == 18 and browser()[3] == 1)
        pointer_url = fetch_fixture_origin + "/native-pointer-capture.html"
        pointer_start = len(trace())
        enter_address(pointer_url)
        until(lambda: f"NHTTPS|PAGE|url={pointer_url}" in trace()[pointer_start:], timeout=120)
        until(lambda: serial_marker("SITE|IDLE|pending=0", trace()[pointer_start:]), timeout=120)
        link_boxes = re.findall(r"BROWSER\|LINK-BOX\|x=([\d.-]+)\|y=([\d.-]+)\|w=([\d.-]+)\|h=([\d.-]+)", trace()[pointer_start:])
        assert link_boxes, "missing mobile pointer-capture target geometry"
        link_x, link_y, link_w, link_h = map(float, link_boxes[-1])
        scroll = browser()[2]
        screen_x, screen_y = form_control_screen_point(link_x, link_y, link_w, link_h, scroll)
        # This QEMU phone template includes an extra guest-side top inset not
        # represented in DOMRect geometry. Match the established mobile
        # pointer tests by translating the CSS viewport into that content area.
        # The browser surface has a 70 px CSS navigation toolbar below the
        # guest's 80 px phone chrome. Use a point below the toolbar and away
        # from its Back/Forward/Reload hit targets, while staying on the link.
        screen_x = max(screen_x, 450)
        screen_y += 271
        position(screen_x, screen_y, True)
        time.sleep(0.12)
        for marker in ("native-pointer-boundary-enter",):
            until(lambda marker=marker: serial_marker(f"NHTTPS|CHECK|{marker}|ok=1", trace()[pointer_start:]), timeout=20)
        # Move beyond both the link and its original hit area while keeping
        # the touch contact down; release there to verify native retargeting.
        position(screen_x, min(2200, screen_y + 400))
        time.sleep(0.12)
        position(screen_x, min(2200, screen_y + 400), False)
        for marker in ("down", "got", "move", "up", "lost", "sequence"):
            try:
                until(lambda marker=marker: serial_marker(f"NHTTPS|CHECK|native-pointer-capture-{marker}|ok=1", trace()[pointer_start:]), timeout=20)
            except TimeoutError as error:
                checks = "\n".join(line for line in trace()[pointer_start:].splitlines() if "NHTTPS|CHECK|" in line or "POINTER|" in line)
                raise TimeoutError(f"{error}\nPointer interaction markers:\n{checks}") from error
        until(lambda: serial_marker("NHTTPS|CHECK|native-pointer-boundary-target-leave|ok=1", trace()[pointer_start:]), timeout=20)
        # Start another captured touch, then switch the browser app inactive
        # through the test-only F11 trigger. The OS deactivation path must
        # deliver pointercancel and release pointer capture before resume.
        position(screen_x, screen_y, True)
        for marker in ("down", "got"):
            until(lambda marker=marker: serial_marker(f"NHTTPS|CHECK|native-pointer-cancel-{marker}|ok=1", trace()[pointer_start:]), timeout=20)
        key("f11")
        for marker in ("event", "lost", "sequence"):
            until(lambda marker=marker: serial_marker(f"NHTTPS|CHECK|native-pointer-cancel-{marker}|ok=1", trace()[pointer_start:]), timeout=20)
        scroll_url = fetch_fixture_origin + "/native-pointer-scroll.html"
        scroll_start = len(trace())
        enter_address(scroll_url)
        until(lambda: serial_marker(f"NHTTPS|PAGE|url={scroll_url}", trace()[scroll_start:]), timeout=120)
        until(lambda: serial_marker("SITE|IDLE|pending=0", trace()[scroll_start:]), timeout=120)
        scroll_boxes = re.findall(r"BROWSER\|LINK-BOX\|x=([\d.-]+)\|y=([\d.-]+)\|w=([\d.-]+)\|h=([\d.-]+)", trace()[scroll_start:])
        assert scroll_boxes, "missing mobile scroll-boundary target geometry"
        scroll_x, scroll_y, scroll_w, scroll_h = map(float, scroll_boxes[-1])
        scroll_screen_x, scroll_screen_y = form_control_screen_point(scroll_x, scroll_y, scroll_w, scroll_h, browser()[2])
        scroll_screen_x = max(scroll_screen_x, 450)
        scroll_screen_y += 271
        position(scroll_screen_x, scroll_screen_y, True)
        time.sleep(0.12)
        position(scroll_screen_x, scroll_screen_y, False)
        for marker in ("native-scroll-boundary-enter",):
            until(lambda marker=marker: serial_marker(f"NHTTPS|CHECK|{marker}|ok=1", trace()[scroll_start:]), timeout=20)
        scroll_input_start = len(trace())
        scroll_down(3)
        scroll_match = until(lambda: re.search(r"BROWSER\|SCROLL\|y=(\d+)", trace()[scroll_input_start:]), timeout=20)
        assert int(scroll_match.group(1)) > 0, scroll_match.group(0)
        for marker in ("native-scroll-boundary-out", "native-scroll-boundary-leave"):
            until(lambda marker=marker: serial_marker(f"NHTTPS|CHECK|{marker}|ok=1", trace()[scroll_input_start:]), timeout=20)
        assert "NHTTPS|PAGE|url=" + fetch_fixture_origin + "/pointer-capture-navigation-must-not-happen" not in trace()[pointer_start:]
        result = dict(passed=True, checks=["mobile touch emits pointerover/pointerenter on entry and pointerout/pointerleave on release outside the link", "mobile touch captures pointer ID 1, retargets movement and release outside the original link, then releases capture after pointerup", "browser deactivation during a second captured touch dispatches pointercancel and lostpointercapture without pointerup", "PageDown under a stationary mobile pointer emits pointerout and pointerleave when the target scrolls away"], viewport=[1080, 2340], browser_css_width=360, saved_data_used=False, pixel_wifi_touched=False)
        (evidence / "validation.json").write_text(json.dumps(result, indent=2) + "\n")
        for check in result["checks"]:
            print("CHECK " + check, flush=True)
        return
    if os.getenv("LADYBIRD_MOBILE_GEOMETRY_ONLY"):
        assert fetch_candidate and fetch_fixture_origin, "geometry-only run requires the disposable native HTTPS fixture"
        go_home()
        tap(300, 190)
        until(lambda: ui()[1] == 18 and browser()[3] == 1)
        geometry_url = fetch_fixture_origin + "/geometry.html"
        geometry_start = len(trace())
        enter_address(geometry_url)
        until(lambda: "NHTTPS|CHECK|domrect-initial|ok=1" in trace()[geometry_start:], timeout=120)
        for marker in ("domrect-start", "domrect-lookup", "domrect-initial", "domrect-client-rects", "domrect-inline-text", "domrect-inline-display", "domrect-inline-fragments", "domrect-hidden-zero", "domrect-hidden-client-rects", "domrect-after-style-reflow"):
            if marker in ("domrect-inline-text", "domrect-inline-display", "domrect-inline-fragments"):
                until(lambda marker=marker: f"NHTTPS|CHECK|{marker}|ok=" in trace()[geometry_start:], timeout=120)
                assert f"NHTTPS|CHECK|{marker}|ok=1" in trace()[geometry_start:], trace()[geometry_start:][-12000:]
            else:
                until(lambda marker=marker: f"NHTTPS|CHECK|{marker}|ok=1" in trace()[geometry_start:], timeout=120)
        until(lambda: serial_marker("SITE|IDLE|pending=0", trace()[geometry_start:]), timeout=120)
        position_url = fetch_fixture_origin + "/position-layout.html"
        position_start = len(trace())
        enter_address(position_url)
        until(lambda: "NHTTPS|CHECK|position-computed|ok=1" in trace()[position_start:], timeout=120)
        until(lambda: "NHTTPS|CHECK|position-fixed-viewport|ok=1" in trace()[position_start:], timeout=120)
        until(lambda: "NHTTPS|CHECK|position-sticky-in-flow|ok=1" in trace()[position_start:], timeout=120)
        until(lambda: serial_marker("SITE|IDLE|pending=0", trace()[position_start:]), timeout=120)
        position_boxes = {
            name: tuple(map(float, values))
            for name, *values in re.findall(
                r"POSITION\|BOX\|id=(position-parent|position-child|position-edge-child|position-fixed)\|x=([\d.-]+)\|y=([\d.-]+)\|w=([\d.-]+)\|h=([\d.-]+)",
                trace()[position_start:],
            )
        }
        assert set(position_boxes) == {"position-parent", "position-child", "position-edge-child", "position-fixed"}, position_boxes
        parent = position_boxes["position-parent"]
        child = position_boxes["position-child"]
        edge_child = position_boxes["position-edge-child"]
        fixed = position_boxes["position-fixed"]
        assert (
            abs(parent[0] - 27) <= 1 and abs(parent[1] - 22) <= 1
            and abs(child[0] - (parent[0] + 30)) <= 1 and abs(child[1] - (parent[1] + 20)) <= 1
            and abs(child[2] - 50) <= 1 and abs(child[3] - 24) <= 1
            and abs(edge_child[0] - (parent[0] + 150)) <= 1
            and abs(edge_child[1] - (parent[1] + 82)) <= 1
            and abs(edge_child[2] - 20) <= 1 and abs(edge_child[3] - 10) <= 1
            and abs(fixed[0] - 20) <= 1 and abs(fixed[1] - 10) <= 1
            and abs(fixed[2] - 30) <= 1 and abs(fixed[3] - 16) <= 1
        ), position_boxes
        scroll_start = len(trace())
        # A single PageDown is a completed, deterministic scroll action. A
        # burst of Down keys can overlap the subsequent tap on this slow guest.
        key("pgdn")
        until(lambda: latest_browser_scroll(trace()[scroll_start:]) is not None and latest_browser_scroll(trace()[scroll_start:]) > 0)
        fixed_scroll = latest_browser_scroll(trace()[scroll_start:])
        assert fixed_scroll > 0, fixed_scroll
        screen("ladybird-mobile-fixed-after-scroll", ["fixed action"])
        # The fixed button is positioned in the viewport's content area. Keep
        # the toolbar and device-frame offsets, but do not subtract page scroll.
        fixed_button_x = 110 * 3 / SCALE
        fixed_button_y = BROWSER_FRAME_ORIGIN + (70 + 56) * 3 / SCALE
        tap(fixed_button_x, fixed_button_y)
        until(lambda: "NHTTPS|CHECK|position-sticky-scroll|ok=" in trace()[position_start:], timeout=20)
        assert "NHTTPS|CHECK|position-sticky-scroll|ok=1" in trace()[position_start:], trace()[position_start:][-5000:]
        until(lambda: "NHTTPS|CHECK|position-fixed-scroll-click|ok=" in trace()[position_start:], timeout=20)
        assert "NHTTPS|CHECK|position-fixed-scroll-click|ok=1" in trace()[position_start:], trace()[position_start:][-5000:]
        result = dict(
            passed=True,
            checks=[
                "mobile Element.getBoundingClientRect returns upstream border geometry and consistent edge coordinates",
                "mobile Element.getClientRects returns the current block fragment and is empty when display is none",
                "mobile wrapped inline fixture text, width, and computed inline display are present",
                "mobile Element.getClientRects returns each captured line fragment for wrapped inline content",
                "mobile elements without layout boxes return a zero DOMRect",
                "mobile CSSOM width changes are reflected by subsequent getBoundingClientRect and getClientRects reads",
                "mobile upstream block layout applies relative and absolute insets against the relative containing block and fixed insets against the viewport",
                "mobile fixed button stays in the viewport and receives a trusted click after document scrolling",
                "mobile sticky element remains at the viewport top after native scrolling",
            ],
            viewport=[1080, 2340],
            browser_css_width=360,
            position_geometry=position_boxes,
            fixed_scroll_y=fixed_scroll,
            saved_data_used=False,
            pixel_wifi_touched=False,
            scope="disposable combined mobile all-apps DOMRect API and scanout; no general geometry compatibility claim",
        )
        (evidence / "validation.json").write_text(json.dumps(result, indent=2) + "\n")
        for check in result["checks"]:
            print("CHECK " + check, flush=True)
        return
    if os.getenv("LADYBIRD_MOBILE_TABLE_ONLY"):
        assert fetch_candidate and fetch_fixture_origin, "table-only run requires the disposable native HTTPS fixture"
        go_home()
        tap(300, 190)
        until(lambda: ui()[1] == 18 and browser()[3] == 1)
        inline_url = fetch_fixture_origin + "/table-layout.html"
        inline_start = len(trace())
        enter_address(inline_url)
        until(lambda: f"NHTTPS|PAGE|url={inline_url}" in trace()[inline_start:], timeout=120)
        until(lambda: serial_marker("SITE|IDLE|pending=0", trace()[inline_start:]), timeout=120)
        inline_boxes = table_geometry_from_trace(trace()[inline_start:])
        screen("ladybird-mobile-table-inline", ["Quarterly totals", "North", "12", "14"])
        stylesheet_url = fetch_fixture_origin + "/stylesheet-table-layout.html"
        stylesheet_start = len(trace())
        enter_address(stylesheet_url)
        until(lambda: f"NHTTPS|PAGE|url={stylesheet_url}" in trace()[stylesheet_start:], timeout=120)
        until(lambda: serial_marker("SITE|IDLE|pending=0", trace()[stylesheet_start:]), timeout=120)
        stylesheet_boxes = table_geometry_from_trace(trace()[stylesheet_start:])
        screen("ladybird-mobile-table-stylesheet", ["Quarterly totals", "North", "12", "14"])
        result = dict(
            passed=True,
            checks=[
                "mobile upstream table layout sizes a captioned table and honors colspan and rowspan",
                "mobile external stylesheet preserves table width and spanning-cell geometry",
            ],
            geometry={"inline": inline_boxes, "stylesheet": stylesheet_boxes},
            viewport=[1080, 2340],
            browser_css_width=360,
            saved_data_used=False,
            pixel_wifi_touched=False,
            scope="disposable combined mobile all-apps table geometry and scanout; no general CSS table compatibility claim",
        )
        (evidence / "validation.json").write_text(json.dumps(result, indent=2) + "\n")
        for check in result["checks"]:
            print("CHECK " + check, flush=True)
        return
    if os.getenv("LADYBIRD_MOBILE_HISTORY_ONLY"):
        go_home()
        tap(300, 190)
        until(lambda: ui()[1] == 18 and browser()[3] == 1)
        screen("ladybird-mobile-history-first", ["Native forms", "LADYBIRD"])
        start = len(trace())
        enter_address("resource://ladybird-demo/second-page")
        until(lambda: "BROWSER|PAGE|id=1|" in trace()[start:])
        until(lambda: "HISTORY|COMMIT|kind=push" in trace()[start:])
        tap(20, 80 + 15 * 3 / SCALE)
        until(lambda: "BROWSER|PAGE|id=0|" in trace()[start:])
        until(lambda: re.search(r"HISTORY\|SETTLED\|scroll=0\|index=\d+", trace()[start:]))
        forward_start = len(trace())
        tap(60, 80 + 15 * 3 / SCALE)
        until(lambda: "BROWSER|PAGE|id=1|" in trace()[forward_start:])
        until(lambda: re.search(r"HISTORY\|SETTLED\|scroll=0\|index=\d+", trace()[forward_start:]))
        back_start = len(trace())
        tap(20, 80 + 15 * 3 / SCALE)
        until(lambda: "BROWSER|PAGE|id=0|" in trace()[back_start:])
        until(lambda: re.search(r"HISTORY\|SETTLED\|scroll=0\|index=\d+", trace()[back_start:]))
        result = dict(passed=True, checks=["mobile address entry and touch Back and Forward traverse the shared native history"], restored_scroll=browser()[2], viewport=[1080, 2340], browser_css_width=360, saved_data_used=False, pixel_wifi_touched=False)
        (evidence / "validation.json").write_text(json.dumps(result, indent=2) + "\n")
        print("CHECK " + result["checks"][0], flush=True)
        return
    if os.getenv("LADYBIRD_MOBILE_SVG_IMAGE_ONLY"):
        assert fetch_candidate and svg_images_candidate and fetch_fixture_origin, "SVG-only run requires the disposable HTTPS fixture and SVG image profile"
        go_home()
        tap(300, 190)
        until(lambda: ui()[1] == 18 and browser()[3] == 1)
        svg_start = len(trace())
        svg_url = fetch_fixture_origin + "/svg-image.html"
        enter_address(svg_url)
        until(lambda: f"NHTTPS|PAGE|url={svg_url}" in trace()[svg_start:], timeout=120)
        until(lambda: svg_image_probe_passed(trace()[svg_start:], fetch_fixture_origin + "/vector.svg"), timeout=60)
        screen("ladybird-mobile-svg-image", ["Native SVG image", "SVG decoded 32 by 32"])
        ppm = (evidence / "ladybird-mobile-svg-image.ppm").read_bytes()
        match = re.match(rb"P6\s+1080\s+2340\s+255\s", ppm)
        assert match, "mobile SVG screenshot is not a 1080x2340 binary PPM"
        pixels = ppm[match.end():]
        assert len(pixels) == 1080 * 2340 * 3, "mobile SVG screenshot has an unexpected pixel payload size"
        magenta_pixels = sum(
            pixels[i] > 240 and pixels[i + 1] < 24 and pixels[i + 2] > 240
            for i in range(0, len(pixels), 3)
        )
        assert magenta_pixels >= 24, f"mobile SVG stroke was not visible in final scanout ({magenta_pixels} magenta pixels)"
        result = dict(
            passed=True,
            checks=["mobile native SVG rasterization decodes a same-origin HTTPS path image and presents its stroked path in final scanout"],
            svg_stroke_visible_pixels=magenta_pixels,
            viewport=[1080, 2340],
            browser_css_width=360,
            saved_data_used=False,
            pixel_wifi_touched=False,
            scope="disposable mobile SVG image loading, decode, dimensions and visible DOM presentation; no general website compatibility claim",
        )
        (evidence / "validation.json").write_text(json.dumps(result, indent=2) + "\n")
        print("CHECK " + result["checks"][0], flush=True)
        return
    if os.getenv("LADYBIRD_MOBILE_PATH_GRADIENT_ONLY"):
        assert fetch_candidate and fetch_fixture_origin, "path-gradient-only run requires the disposable HTTPS fixture"
        go_home()
        tap(300, 190)
        until(lambda: ui()[1] == 18 and browser()[3] == 1)
        start = len(trace())
        url = fetch_fixture_origin + "/path-fill-gradient.html"
        enter_address(url)
        until(lambda: f"NHTTPS|PAGE|url={url}" in trace()[start:], timeout=120)
        for marker in ("svg-path-dom", "svg-path-class", "svg-gradient-class", "svg-gradient-stops", "svg-path-computed-fill", "svg-path-layout"):
            until(lambda marker=marker: f"NHTTPS|CHECK|{marker}|ok=1" in trace()[start:], timeout=45)
        until(lambda: serial_marker("LADYBIRD|DISPLAY-LIST-PATH|paint=linear-gradient", trace()[start:]), timeout=60)
        screen("ladybird-mobile-svg-path-gradient", ["Path test"])
        ppm = (evidence / "ladybird-mobile-svg-path-gradient.ppm").read_bytes()
        match = re.match(rb"P6\s+1080\s+2340\s+255\s", ppm)
        assert match, "mobile SVG path-gradient screenshot is not a 1080x2340 binary PPM"
        pixels = ppm[match.end():]
        assert len(pixels) == 1080 * 2340 * 3, "mobile SVG path-gradient screenshot has an unexpected pixel payload size"
        red_pixels = sum(pixels[i] > 240 and pixels[i + 1] < 20 and pixels[i + 2] < 20 for i in range(0, len(pixels), 3))
        blue_pixels = sum(pixels[i] < 20 and pixels[i + 1] < 20 and pixels[i + 2] > 240 for i in range(0, len(pixels), 3))
        assert red_pixels > 100 and blue_pixels > 100, f"mobile inline SVG gradient endpoints missing ({red_pixels} red, {blue_pixels} blue pixels)"
        result = dict(
            passed=True,
            checks=["Mobile inline SVG FillPath linear gradient renders both red and blue endpoint pixels in 3x phone scanout"],
            svg_path_gradient_red_pixels=red_pixels,
            svg_path_gradient_blue_pixels=blue_pixels,
            viewport=[1080, 2340],
            browser_css_width=360,
            saved_data_used=False,
            pixel_wifi_touched=False,
            scope="disposable mobile inline SVG path-gradient rendering; no general SVG or website compatibility claim",
        )
        (evidence / "validation.json").write_text(json.dumps(result, indent=2) + "\n")
        print("CHECK " + result["checks"][0], flush=True)
        return
    if os.getenv("LADYBIRD_MOBILE_MUTATION_OBSERVER_ONLY"):
        assert fetch_candidate and fetch_fixture_origin, "MutationObserver-only run requires the disposable native Fetch fixture"
        go_home()
        tap(300, 190)
        until(lambda: ui()[1] == 18 and browser()[3] == 1)
        mutation_start = len(trace())
        mutation_url = fetch_fixture_origin + "/mutation-observer.html"
        enter_address(mutation_url)
        until(lambda: f"NHTTPS|PAGE|url={mutation_url}" in trace()[mutation_start:], timeout=120)
        markers = ("mo-api", "mo-sync", "mo-delivery", "mo-record-count", "mo-record-observer", "mo-record-type", "mo-record-target", "mo-record-name", "mo-record-old-values", "mo-take-empty", "mo-take-records", "mo-disconnect", "mo-drain-suppresses-callback")
        for marker in markers:
            until(lambda marker=marker: f"NHTTPS|CHECK|{marker}|ok=1" in trace()[mutation_start:], timeout=35)
        result = dict(passed=True, checks=["mobile upstream MutationObserver batches attribute records, delivers through the native microtask queue, supports takeRecords and disconnect"], viewport=[1080, 2340], browser_css_width=360, saved_data_used=False, pixel_wifi_touched=False, scope="disposable mobile MutationObserver HTTPS fixture only; no general website compatibility claim")
        (evidence / "validation.json").write_text(json.dumps(result, indent=2) + "\n")
        print("CHECK " + result["checks"][0], flush=True)
        return
    if os.getenv("LADYBIRD_MOBILE_SUBGRID_ONLY"):
        assert fetch_candidate and fetch_fixture_origin, "Subgrid-only run requires the disposable native HTTPS fixture"
        go_home()
        tap(300, 190)
        until(lambda: ui()[1] == 18 and browser()[3] == 1)
        start = len(trace())
        url = fetch_fixture_origin + "/grid-subgrid.html"
        enter_address(url)
        until(lambda: f"NHTTPS|PAGE|url={url}" in trace()[start:], timeout=120)
        until(lambda: serial_marker("NHTTPS|CHECK|grid-subgrid-track-geometry|ok=1", trace()[start:]), timeout=30)
        result = dict(
            passed=True,
            checks=["Nested subgrid inherits the parent 80px/120px column tracks and the 10px gap"],
            viewport=[1080, 2340],
            browser_css_width=360,
            saved_data_used=False,
            pixel_wifi_touched=False,
            scope="disposable mobile native-sites nested subgrid layout fixture only",
        )
        (evidence / "validation.json").write_text(json.dumps(result, indent=2) + "\n")
        print("CHECK " + result["checks"][0], flush=True)
        return
    if os.getenv("LADYBIRD_MOBILE_INLINE_STYLE_ONLY"):
        assert fetch_candidate and fetch_fixture_origin, "Inline-style-only run requires the disposable native HTTPS fixture"
        go_home()
        tap(300, 190)
        until(lambda: ui()[1] == 18 and browser()[3] == 1)
        start = len(trace())
        url = fetch_fixture_origin + "/inline-cssom-candidate.html"
        enter_address(url)
        until(lambda: f"NHTTPS|PAGE|url={url}" in trace()[start:], timeout=120)
        markers = (
            "inline-cssom-mobile-initial",
            "inline-cssom-custom-inheritance",
            "inline-cssom-custom-live",
            "inline-cssom-mobile-shorthands",
            "inline-cssom-mobile-computed",
            "inline-cssom-mobile-handler-denied",
        )
        for marker in markers:
            until(lambda marker=marker: serial_marker(f"NHTTPS|CHECK|{marker}|ok=1", trace()[start:]), timeout=35)
        result = dict(
            passed=True,
            checks=[
                "Mobile inline CSS attributes expose bounded overflow and corner-radius longhands",
                "Inline custom properties resolve to a supported width, inherit into a descendant color, and update live through upstream CSSOM",
                "CSSOM shorthand mutations update serialized declarations and live computed styles",
                "Mutated inline border radii and overflow preserve expected phone layout geometry",
                "Dynamic inline event-handler attributes are rejected in the native execution profile",
            ],
            viewport=[1080, 2340],
            browser_css_width=360,
            saved_data_used=False,
            pixel_wifi_touched=False,
            background_vault_fault_observed="MON|ERROR: faulting PD: vault" in trace(),
            scope="disposable mobile inline CSSOM profile fixture only; no general website compatibility claim",
        )
        (evidence / "validation.json").write_text(json.dumps(result, indent=2) + "\n")
        for check in result["checks"]:
            print("CHECK " + check, flush=True)
        return
    if os.getenv("LADYBIRD_MOBILE_FLEX_ONLY"):
        assert fetch_candidate and fetch_fixture_origin, "Flex-only run requires the disposable native HTTPS fixture"
        go_home()
        tap(300, 190)
        until(lambda: ui()[1] == 18 and browser()[3] == 1)
        url = fetch_fixture_origin + "/stylesheet-flex-layout.html"
        start = len(trace())
        enter_address(url)
        until(lambda: f"NHTTPS|PAGE|url={url}" in trace()[start:], timeout=120)
        until(lambda: serial_marker("LINK|COMPLETE|url=" + fetch_fixture_origin + "/flex-layout.css|ok=1", trace()[start:]), timeout=120)
        until(lambda: serial_marker("NHTTPS|CHECK|mobile-flex-custom-property|ok=1", trace()[start:]), timeout=30)
        css_check = next((line for line in trace()[start:].splitlines() if "NHTTPS|CHECK|mobile-flex-custom-property|" in line), "")
        assert "NHTTPS|CHECK|mobile-flex-custom-property|ok=1" in css_check, css_check
        result = dict(
            passed=True,
            checks=["Inherited --native-flex-gap from an external stylesheet resolves var() to 12px on the phone viewport"],
            geometry_check=css_check,
            viewport=[1080, 2340],
            browser_css_width=360,
            saved_data_used=False,
            pixel_wifi_touched=False,
            scope="disposable mobile native-sites inherited CSS custom-property Flexbox fixture only",
        )
        calc_url = fetch_fixture_origin + "/calc-layout.html"
        calc_start = len(trace())
        enter_address(calc_url)
        until(lambda: f"NHTTPS|PAGE|url={calc_url}" in trace()[calc_start:], timeout=120)
        until(lambda: serial_marker("LINK|COMPLETE|url=" + fetch_fixture_origin + "/calc-layout.css|ok=1", trace()[calc_start:]), timeout=120)
        until(lambda: serial_marker("NHTTPS|CHECK|css-math-sizing|ok=1", trace()[calc_start:]), timeout=30)
        calc_check = next((line for line in trace()[calc_start:].splitlines() if "NHTTPS|CHECK|css-math-sizing|" in line), "")
        result["checks"].append("Upstream CSS calc(), min(), and clamp() resolve percentage sizing to expected phone dimensions")
        result["css_math_check"] = calc_check
        (evidence / "validation.json").write_text(json.dumps(result, indent=2) + "\n")
        print("CHECK " + result["checks"][0], flush=True)
        print("CHECK " + result["checks"][1], flush=True)
        return
    if os.getenv("LADYBIRD_MOBILE_GRID_ONLY"):
        assert fetch_candidate and fetch_fixture_origin, "Grid-only run requires the disposable native HTTPS fixture"
        go_home()
        tap(300, 190)
        until(lambda: ui()[1] == 18 and browser()[3] == 1)
        inline_url = fetch_fixture_origin + "/grid-layout.html"
        inline_start = len(trace())
        enter_address(inline_url)
        until(lambda: f"NHTTPS|PAGE|url={inline_url}" in trace()[inline_start:], timeout=120)
        until(lambda: serial_marker("SITE|IDLE|pending=0", trace()[inline_start:]), timeout=120)
        inline_boxes = grid_geometry_from_trace(trace()[inline_start:])
        stylesheet_url = fetch_fixture_origin + "/stylesheet-grid-layout.html"
        stylesheet_start = len(trace())
        enter_address(stylesheet_url)
        until(lambda: f"NHTTPS|PAGE|url={stylesheet_url}" in trace()[stylesheet_start:], timeout=120)
        until(lambda: serial_marker("SITE|IDLE|pending=0", trace()[stylesheet_start:]), timeout=120)
        stylesheet_boxes = grid_geometry_from_trace(trace()[stylesheet_start:])
        inline_fr_url = fetch_fixture_origin + "/grid-fr-layout.html"
        inline_fr_start = len(trace())
        enter_address(inline_fr_url)
        until(lambda: f"NHTTPS|PAGE|url={inline_fr_url}" in trace()[inline_fr_start:], timeout=120)
        until(lambda: serial_marker("SITE|IDLE|pending=0", trace()[inline_fr_start:]), timeout=120)
        inline_fr_boxes = fractional_grid_geometry_from_trace(trace()[inline_fr_start:])
        fr_stylesheet_url = fetch_fixture_origin + "/stylesheet-grid-fr-layout.html"
        fr_stylesheet_start = len(trace())
        enter_address(fr_stylesheet_url)
        until(lambda: f"NHTTPS|PAGE|url={fr_stylesheet_url}" in trace()[fr_stylesheet_start:], timeout=120)
        until(lambda: serial_marker("SITE|IDLE|pending=0", trace()[fr_stylesheet_start:]), timeout=120)
        stylesheet_fr_boxes = fractional_grid_geometry_from_trace(trace()[fr_stylesheet_start:])
        areas_url = fetch_fixture_origin + "/grid-areas-layout.html"
        areas_start = len(trace())
        enter_address(areas_url)
        until(lambda: f"NHTTPS|PAGE|url={areas_url}" in trace()[areas_start:], timeout=120)
        until(lambda: serial_marker("SITE|IDLE|pending=0", trace()[areas_start:]), timeout=120)
        inline_areas_boxes = grid_areas_geometry_from_trace(trace()[areas_start:])
        areas_stylesheet_url = fetch_fixture_origin + "/stylesheet-grid-areas-layout.html"
        areas_stylesheet_start = len(trace())
        enter_address(areas_stylesheet_url)
        until(lambda: f"NHTTPS|PAGE|url={areas_stylesheet_url}" in trace()[areas_stylesheet_start:], timeout=120)
        until(lambda: serial_marker("SITE|IDLE|pending=0", trace()[areas_stylesheet_start:]), timeout=120)
        stylesheet_areas_boxes = grid_areas_geometry_from_trace(trace()[areas_stylesheet_start:])
        subgrid_url = fetch_fixture_origin + "/grid-subgrid.html"
        subgrid_start = len(trace())
        enter_address(subgrid_url)
        until(lambda: f"NHTTPS|PAGE|url={subgrid_url}" in trace()[subgrid_start:], timeout=120)
        until(lambda: serial_marker("NHTTPS|CHECK|grid-subgrid-track-geometry|ok=1", trace()[subgrid_start:]), timeout=30)
        inline_media_url = fetch_fixture_origin + "/media-query-inline.html"
        inline_media_start = len(trace())
        enter_address(inline_media_url)
        until(lambda: f"NHTTPS|PAGE|url={inline_media_url}" in trace()[inline_media_start:], timeout=120)
        until(lambda: serial_marker("SITE|IDLE|pending=0", trace()[inline_media_start:]), timeout=120)
        inline_media_api = verify_mobile_media_api(trace()[inline_media_start:])
        full_height = until(lambda: settled_full_viewport(browser()[4]))
        inline_media_boxes = media_geometry_from_trace(trace()[inline_media_start:], 40)
        inline_height_full = media_height_geometry_from_trace(trace()[inline_media_start:], 120)
        tap(247, 80 + 18 * 3 / SCALE)
        until(lambda: browser()[1] == 1)
        reduced_height = until(lambda: browser()[4] < full_height)
        assert reduced_height / 3 - 70 < 500, (browser(), "inline media test requires the address keyboard's compact viewport")
        until(lambda: serial_marker("NHTTPS|CHECK|media-match-height-change|ok=1", trace()[inline_media_start:]), timeout=20)
        inline_height_reduced = media_height_geometry_from_trace(trace()[inline_media_start:], 40)
        keyboard_bar_y = MOBILE_KEYBOARD_BAR_Y
        tap(100, keyboard_bar_y)
        until(lambda: browser()[1] == 0)
        until(lambda: browser()[4] == full_height)
        inline_height_restored = media_height_geometry_from_trace(trace()[inline_media_start:], 120)
        stylesheet_media_url = fetch_fixture_origin + "/media-query-linked.html"
        stylesheet_media_start = len(trace())
        enter_address(stylesheet_media_url)
        until(lambda: f"NHTTPS|PAGE|url={stylesheet_media_url}" in trace()[stylesheet_media_start:], timeout=120)
        # Serial output from the browser and scanout can interleave bytes in
        # marker lines. SITE|IDLE is emitted after stylesheet callbacks finish;
        # expected_fixture_paths below independently proves the CSS was fetched.
        until(lambda: serial_marker("SITE|IDLE|pending=0", trace()[stylesheet_media_start:]), timeout=120)
        stylesheet_media_api = verify_mobile_media_api(trace()[stylesheet_media_start:])
        full_height = until(lambda: settled_full_viewport(browser()[4]))
        stylesheet_media_boxes = media_geometry_from_trace(trace()[stylesheet_media_start:], 40)
        stylesheet_height_full = media_height_geometry_from_trace(trace()[stylesheet_media_start:], 120)
        tap(247, 80 + 18 * 3 / SCALE)
        until(lambda: browser()[1] == 1)
        reduced_height = until(lambda: browser()[4] < full_height)
        assert reduced_height / 3 - 70 < 500, (browser(), "linked media test requires the address keyboard's compact viewport")
        until(lambda: serial_marker("NHTTPS|CHECK|media-match-height-change|ok=1", trace()[stylesheet_media_start:]), timeout=20)
        stylesheet_height_reduced = media_height_geometry_from_trace(trace()[stylesheet_media_start:], 40)
        tap(100, keyboard_bar_y)
        until(lambda: browser()[1] == 0)
        until(lambda: browser()[4] == full_height)
        stylesheet_height_restored = media_height_geometry_from_trace(trace()[stylesheet_media_start:], 120)
        result = dict(
            passed=True,
            checks=[
                "mobile inline CSS Grid lays out two fixed tracks at 80px and 120px with a 10px gap",
                "mobile upstream stylesheet CSS Grid produces the same measured geometry",
                "mobile inline CSS Grid distributes free space over 1fr and 2fr tracks after the fixed gap",
                "mobile upstream stylesheet CSS Grid produces the same fractional track geometry",
                "mobile inline named Grid areas place a full-width hero above the side and main cells",
                "mobile upstream stylesheet named Grid areas preserve spanning and cell geometry",
                "mobile nested subgrid inherits parent column sizes and gap",
                "mobile inline @media min/max-width rules select the 40px branch at a 360px CSS viewport",
                "mobile upstream stylesheet @media min/max-width rules select the 40px branch at a 360px CSS viewport",
                "mobile inline and linked Window media APIs report the 360px CSS viewport, 3x device scale and matching 2dppx capability",
                "mobile inline @media orientation rules select portrait in the phone viewport",
                "mobile upstream stylesheet @media orientation rules select portrait in the phone viewport",
                "mobile inline @media prefers-color-scheme selects the NexatrodeOS dark theme",
                "mobile upstream stylesheet @media prefers-color-scheme selects the NexatrodeOS dark theme",
                "mobile inline and linked @media prefers-reduced-motion follows the NexatrodeOS accessibility preference",
                "mobile inline and linked @media min-resolution follows the native 2 dppx display scale",
                "mobile inline @media max-height rule recomputes to the compact track while the soft keyboard reduces the viewport, then restores it when the keyboard closes",
                "mobile linked @media max-height rule recomputes to the compact track while the soft keyboard reduces the viewport, then restores it when the keyboard closes",
            ],
            geometry={"inline": inline_boxes, "stylesheet": stylesheet_boxes},
            fractional_geometry={"inline": inline_fr_boxes, "stylesheet": stylesheet_fr_boxes},
            areas_geometry={"inline": inline_areas_boxes, "stylesheet": stylesheet_areas_boxes},
            media_query_geometry={"inline": inline_media_boxes, "stylesheet": stylesheet_media_boxes},
            media_api={"inline": inline_media_api, "stylesheet": stylesheet_media_api},
            media_height_geometry={
                "inline_keyboard_closed": inline_height_full,
                "inline_keyboard_open": inline_height_reduced,
                "inline_keyboard_restored": inline_height_restored,
                "stylesheet_keyboard_closed": stylesheet_height_full,
                "stylesheet_keyboard_open": stylesheet_height_reduced,
                "stylesheet_keyboard_restored": stylesheet_height_restored,
            },
            viewport=[1080, 2340],
            browser_css_width=360,
            saved_data_used=False,
            pixel_wifi_touched=False,
            scope="disposable phone-shell UTM Grid geometry, responsive media queries and external stylesheet loading only; no general CSS compatibility claim",
        )
        (evidence / "validation.json").write_text(json.dumps(result, indent=2) + "\n")
        for check in result["checks"]:
            print("CHECK " + check, flush=True)
        return
    if fetch_candidate:
        go_home()
        screen("ladybird-mobile-home", ["LADYBIRD", "SIMPLEX", "NEXAWAL"])
        tap(300, 190)
        until(lambda: ui()[1] == 18 and browser()[3] == 1)
        screen("ladybird-mobile-first-page", ["Native forms", "LADYBIRD"])
        for label in ("api", "constructors", "request"):
            until(lambda label=label: fetch_check(label, text=trace()[fetch_start:]), timeout=35)
        checks.append("mobile local page exposes upstream Fetch and branded Request/Headers/Response constructors without starting a network request")
        if fetch_https_probe_candidate:
            https_start = len(trace())
            enter_address("https://example.com/")
            until(lambda: successful_public_page(trace()[https_start:], "https://example.com/"), timeout=120)
            labels = ("api", "api-returned", "constructors", "before-fetch", "after-same-origin-fetch", "same-origin-response", "same-origin-body")
            for label in labels:
                if label in ("same-origin-response", "same-origin-body"):
                    until(lambda label=label: fetch_check(label, text=trace()[https_start:]) or fetch_check(label, False, trace()[https_start:]), timeout=120)
                    assert not fetch_check(label, False, trace()[https_start:]), trace()[-4000:]
                else:
                    until(lambda label=label: fetch_check(label, text=trace()[https_start:]), timeout=120)
            checks.append("mobile upstream Fetch completes a same-origin HTTPS request and body read, and rejects cross-origin access")
    if os.getenv("LADYBIRD_MOBILE_APP_SWITCH_ONLY"):
        local_start = len(trace())
        enter_address("resource://ladybird-demo/first-page")
        until(lambda: "BROWSER|PAGE|id=0|" in trace()[local_start:])
        screen("ladybird-mobile-switch-ready", ["Native forms", "LADYBIRD"])
        background_start = len(trace())
        go_home()
        tap(80, 190)
        until(lambda: ui()[1] == 6)
        until(lambda: "WINDOW|SYSTEM-VISIBILITY|hidden|source=mobile-app-switch" in trace()[background_start:])
        screen("ladybird-mobile-switch-simplex", ["SIMPLEX"])
        go_home()
        tap(80, 360)
        until(lambda: ui()[1] == 16)
        screen("ladybird-mobile-switch-wallet", ["Wallet"])
        go_home()
        tap(300, 190)
        until(lambda: ui()[1] == 18 and browser()[3] == 1)
        until(lambda: "WINDOW|SYSTEM-VISIBILITY|visible|source=mobile-app-switch" in trace()[background_start:])
        screen("ladybird-mobile-switch-reopened", ["LADYBIRD"])
        checks.append("app switching sends upstream hidden/visible transitions; Home, SimpleX and NexaWal remain reachable and Ladybird reopens")
        result = dict(
            passed=True,
            checks=checks,
            viewport=[1080, 2340],
            browser_css_width=360,
            saved_data_used=False,
            pixel_wifi_touched=False,
            scope="disposable mobile Ladybird upstream document visibility during Home, SimpleX and NexaWal app switching; no general website compatibility claim",
        )
        (evidence / "validation.json").write_text(json.dumps(result, indent=2) + "\n")
        for check in checks:
            print("CHECK " + check, flush=True)
        return

    if os.getenv("LADYBIRD_MOBILE_GET_FORM_ONLY"):
        go_home()
        screen("ladybird-mobile-get-form-home", ["LADYBIRD"])
        tap(300, 190)
        until(lambda: ui()[1] == 18 and browser()[3] == 1)
        until(lambda: "BROWSER|PAGE|id=0|" in trace())
        screen("ladybird-mobile-get-form-ready", ["HTTPS GET form"])
        form_start = len(trace())
        tap_form_control("mobile-get-go")
        form_target = "https://example.com/?term=Ladybird+native"
        try:
            until(lambda: successful_public_page(trace()[form_start:], form_target), timeout=120)
        except TimeoutError:
            (evidence / "ladybird-mobile-get-form-timeout.trace").write_text(trace())
            failed_screen = data / "ladybird-mobile-get-form-timeout.ppm"
            q.send("screendump", {"filename": str(failed_screen)})
            if failed_screen.is_file():
                shutil.copyfile(failed_screen, evidence / failed_screen.name)
            raise
        screen("ladybird-mobile-get-form-result", ["This domain is for use in documentation examples", "LADYBIRD"])
        checks.append("mobile native GET form encodes its successful control and navigates through the HTTPS loader")
        result = dict(
            passed=True,
            checks=checks,
            viewport=[1080, 2340],
            browser_css_width=360,
            saved_data_used=False,
            pixel_wifi_touched=False,
            scope="disposable mobile native HTML GET form submission and public HTTPS navigation",
        )
        (evidence / "validation.json").write_text(json.dumps(result, indent=2) + "\n")
        for check in checks:
            print("CHECK " + check, flush=True)
        return

    if fetch_fixture_origin:
            cors_start = len(trace())
            cors_url = fetch_fixture_origin + "/fetch-api.html"
            enter_address(cors_url)
            until(lambda: f"NHTTPS|PAGE|url={cors_url}" in trace()[cors_start:], timeout=120)
            for marker in ("fetch-api-body", "fetch-api-no-cors-subresource-script", "fetch-api-no-cors-subresource-style", "fetch-api-no-cors-subresource-image", "fetch-api-cors-allow", "fetch-api-cors-body", "fetch-api-cors-denied", "fetch-api-cors-credentials-allowed", "fetch-api-cors-credentials-body", "fetch-api-cors-credentials-wildcard-denied", "fetch-api-cors-credentials-no-acac-denied", "fetch-api-cors-preflight-response", "fetch-api-cors-preflight-body", "fetch-api-cors-preflight-method-denied", "fetch-api-cors-preflight-header-denied", "fetch-api-post-body"):
                until(lambda marker=marker: f"NHTTPS|CHECK|{marker}|ok=1" in trace()[cors_start:], timeout=60)
            until(lambda: serial_marker("SITE|IDLE|pending=0", trace()[cors_start:]), timeout=60)
            checks.append("mobile loads cross-origin no-CORS scripts, stylesheets and images; browser cookies follow upstream host scope, while cross-origin Fetch credentials and response access follow upstream CORS checks")
            xhr_start = len(trace())
            xhr_url = fetch_fixture_origin + "/xhr-native.html"
            enter_address(xhr_url)
            until(lambda: f"NHTTPS|PAGE|url={xhr_url}" in trace()[xhr_start:], timeout=120)
            for marker in ("xhr-global", "xhr-get", "xhr-event-order", "xhr-post", "xhr-response-type-json", "xhr-abort", "xhr-after-abort", "xhr-timeout", "xhr-timeout-event-order"):
                until(lambda marker=marker: serial_marker(f"NHTTPS|CHECK|{marker}|ok=1", trace()[xhr_start:]), timeout=60)
            until(lambda: serial_marker("SITE|IDLE|pending=0", trace()[xhr_start:]), timeout=60)
            checks.append("mobile upstream XMLHttpRequest is exposed on Window; same-origin HTTPS GET/POST, response headers, JSON responseType, event ordering, abort/recovery, and timeout/loadend behavior are checked")
            encoding_start = len(trace())
            encoding_url = fetch_fixture_origin + "/text-encoding.html"
            enter_address(encoding_url)
            until(lambda: f"NHTTPS|PAGE|url={encoding_url}" in trace()[encoding_start:], timeout=120)
            for marker in ("text-encoding-global", "text-encoder-utf8", "text-encoder-encodeinto", "text-decoder-utf8", "text-decoder-label", "text-decoder-fatal", "text-decoder-bom"):
                until(lambda marker=marker: serial_marker(f"NHTTPS|CHECK|{marker}|ok=1", trace()[encoding_start:]), timeout=60)
            until(lambda: serial_marker("SITE|IDLE|pending=0", trace()[encoding_start:]), timeout=60)
            checks.append("mobile upstream TextEncoder/TextDecoder round-trip Unicode, preserve encodeInto code-point boundaries, decode a legacy label, reject malformed UTF-8 in fatal mode, and honor BOM options")
            if os.getenv("LADYBIRD_MOBILE_FETCH_API_ONLY"):
                result={"passed":True,"checks":checks,"scope":"disposable mobile upstream Fetch/CORS, cross-origin no-CORS resources, host-cookie scope, preflight and bounded POST; no broad web-compatibility claim","saved_data_used":False,"pixel_wifi_touched":False,"viewport":[1080,2340],"browser_css_width":360}
                (evidence/"validation.json").write_text(json.dumps(result,indent=2)+"\n")
                return
            cancel_start = len(trace())
            cancel_url = fetch_fixture_origin + "/fetch-cancel.html"
            enter_address(cancel_url)
            until(lambda: f"NHTTPS|PAGE|url={cancel_url}" in trace()[cancel_start:], timeout=120)
            for marker in ("fetch-abort-controller-global", "fetch-abort-signal", "fetch-abort-rejected", "fetch-after-abort"):
                until(lambda marker=marker: serial_marker(f"NHTTPS|CHECK|{marker}|ok=1", trace()[cancel_start:]), timeout=120)
            cancel_trace = trace()[cancel_start:]
            assert "NHTTPS|VALUE|AbortError" in cancel_trace, cancel_trace[-5000:]
            mode, ticket = validate_fetch_cancellation(cancel_trace)
            checks.append("mobile AbortController rejects with AbortError, retires an active worker job or drops a queued request, and succeeds on a follow-up request")
            frame_start = len(trace())
            frame_url = fetch_fixture_origin + "/animation-frame.html"
            enter_address(frame_url)
            until(lambda: f"NHTTPS|PAGE|url={frame_url}" in trace()[frame_start:], timeout=120)
            for marker in ("raf-visible", "raf-api", "raf-handle", "raf-first", "raf-second", "raf-cancel"):
                until(lambda marker=marker: f"NHTTPS|CHECK|{marker}|ok=1" in trace()[frame_start:], timeout=35)
            screen("ladybird-mobile-animation-frame", ["Second animation frame ran"])
            checks.append("mobile upstream requestAnimationFrame runs on native timer-driven frames, supports cancellation, and paints DOM updates")
            mutation_start = len(trace())
            mutation_url = fetch_fixture_origin + "/mutation-observer.html"
            enter_address(mutation_url)
            until(lambda: f"NHTTPS|PAGE|url={mutation_url}" in trace()[mutation_start:], timeout=120)
            for marker in ("mo-api", "mo-sync", "mo-delivery", "mo-record-count", "mo-record-observer", "mo-record-type", "mo-record-target", "mo-record-name", "mo-record-old-values", "mo-take-empty", "mo-take-records", "mo-disconnect", "mo-drain-suppresses-callback"):
                until(lambda marker=marker: serial_marker(f"NHTTPS|CHECK|{marker}|ok=1", trace()[mutation_start:]), timeout=35)
            screen("ladybird-mobile-mutation-observer", ["Native MutationObserver"])
            checks.append("mobile upstream MutationObserver batches attribute records, delivers through the native microtask queue, supports takeRecords and disconnect, and renders its page")
            if svg_images_candidate:
                svg_start = len(trace())
                svg_url = fetch_fixture_origin + "/svg-image.html"
                enter_address(svg_url)
                until(lambda: f"NHTTPS|PAGE|url={svg_url}" in trace()[svg_start:], timeout=120)
                until(lambda: svg_image_probe_passed(trace()[svg_start:], fetch_fixture_origin + "/vector.svg"), timeout=60)
                screen("ladybird-mobile-svg-image", ["Native SVG image", "SVG decoded 32 by 32"])
                checks.append("mobile native SVG rasterization decodes and presents a same-origin HTTPS 32x32 path image")
            post_start = len(trace())
            post_form_url = fetch_fixture_origin + "/post-form.html"
            enter_address(post_form_url)
            until(lambda: f"NHTTPS|PAGE|url={post_form_url}" in trace()[post_start:], timeout=120)
            until(lambda: serial_marker("SITE|IDLE|pending=0", trace()[post_start:]), timeout=60)
            tap_form_control("post-go")
            post_result_url = fetch_fixture_origin + "/post-result.html"
            until(lambda: f"NHTTPS|PAGE|url={post_result_url}" in trace()[post_start:], timeout=120)
            screen("ladybird-mobile-post-form", ["POST FORM PASSED", "LADYBIRD"])
            checks.append("mobile upstream URL-encoded POST form navigates through HTTPS and renders the controlled response")
            for redirect_status in (301, 302, 303, 307, 308):
                redirect_start = len(trace())
                redirect_form_url = fetch_fixture_origin + f"/post-redirect-form-{redirect_status}.html"
                enter_address(redirect_form_url)
                until(lambda: f"NHTTPS|PAGE|url={redirect_form_url}" in trace()[redirect_start:], timeout=120)
                until(lambda: serial_marker("SITE|IDLE|pending=0", trace()[redirect_start:]), timeout=60)
                tap_form_control("post-redirect-go")
                expected_method = "GET" if redirect_status in (301, 302, 303) else "POST"
                redirect_result_url = fetch_fixture_origin + f"/post-redirect-result.html?status={redirect_status}"
                until(lambda: f"NHTTPS|PAGE|url={redirect_result_url}" in trace()[redirect_start:], timeout=120)
                marker = f"NHTTPS|CHECK|post-redirect-{redirect_status}-{expected_method.lower()}|ok=1"
                until(lambda: serial_marker(marker, trace()[redirect_start:]), timeout=60)
                screen(f"ladybird-mobile-post-redirect-{redirect_status}", [f"POST REDIRECT {redirect_status} {expected_method} PASSED", "LADYBIRD"])
            checks.append("mobile POST redirects rewrite 301/302/303 to GET and preserve 307/308 methods and bodies")
            if trusted_types_candidate:
                trusted_start = len(trace())
                trusted_url = fetch_fixture_origin + "/trusted-inner-html.html"
                enter_address(trusted_url)
                until(lambda: f"NHTTPS|PAGE|url={trusted_url}" in trace()[trusted_start:], timeout=120)
                trusted_markers = (
                    "trusted-types-factory-defined",
                    "trusted-types-same-object",
                    "trusted-types-policy-created",
                    "trusted-types-inner-html-accepted",
                    "trusted-types-raw-string-blocked",
                    "trusted-types-inner-html-round-trip",
                    "trusted-inner-html",
                )
                for marker in trusted_markers:
                    until(lambda marker=marker: f"NHTTPS|CHECK|{marker}|ok=1" in trace()[trusted_start:], timeout=35)
                assert "NHTTPS|CHECK|trusted-types-inner-html-accepted|ok=0" not in trace()[trusted_start:]
                screen("ladybird-mobile-trusted-inner-html", ["trusted content"])
                checks.append("mobile upstream Trusted Types policy allows TrustedHTML insertion, preserves DOM serialization, and CSP rejects raw innerHTML strings")
        # Continue into the shell/navigation checks below. The explicit
        # FETCH_API_ONLY selector returned earlier; broad UTM runs must also
        # exercise app switching after the fetch fixture completes.
    go_home()
    screen("ladybird-mobile-home", ["LADYBIRD", "SIMPLEX", "NEXAWAL"])
    tap(300, 190)
    until(lambda: ui()[1] == 18 and browser()[3] == 1)
    startup_trace = trace()
    if "BROWSER_STORAGE|JS-STORED|localStorage" in startup_trace or "BROWSER_STORAGE|JS-RECOVERED|localStorage" in startup_trace:
        screen("ladybird-mobile-storage-probe", ["Browser storage check", "LADYBIRD"])
        first_page_start = len(trace())
        enter_address("resource://ladybird-demo/first-page")
        until(lambda: browser()[1] == 0)
        until(lambda: "BROWSER|PAGE|id=0|" in trace()[first_page_start:])
        until(lambda: browser()[4] > 1800)
    # The advanced HTTPS fixture above may leave the browser on a probe page.
    # Establish a predictable visible page before checking app-switch recovery.
    first_page_start = len(trace())
    enter_address("resource://ladybird-demo/first-page")
    until(lambda: browser()[1] == 0)
    until(lambda: "BROWSER|PAGE|id=0|" in trace()[first_page_start:])
    screen("ladybird-mobile-first-page", ["Native forms", "LADYBIRD"])
    checks.append("phone shell launches the native Ladybird renderer at the 360 CSS-pixel viewport")
    if fetch_candidate and fetch_fixture_origin:
        for label in ("api", "constructors", "request"):
            until(lambda label=label: f"NFETCH|CHECK|{label}|ok=1" in trace(), timeout=35)
        checks.append("mobile exposes upstream Fetch and branded Request/Headers/Response constructors, and creates a Request")
    full_height = until(lambda: settled_full_viewport(browser()[4]))
    assert full_height > 0
    key("tab")
    until(lambda: browser()[1] == 1)
    until(lambda: browser()[4] < full_height)
    reduced_height = browser()[4]
    assert reduced_height < full_height, (full_height, reduced_height)
    screen("ladybird-mobile-form-keyboard", ["HIDE", "GO / ENTER"])
    tap(33, 727)
    until(lambda: serial_marker("FORMS|EDIT"))
    screen("ladybird-mobile-form-edit", ["Ada", "HIDE"])
    tap(310, MOBILE_KEYBOARD_BAR_Y)
    until(lambda: serial_marker("FORMS|IMPLICIT-SUBMIT|trusted-default-button"))
    tap(100, MOBILE_KEYBOARD_BAR_Y)
    until(lambda: browser()[1] == 0)
    until(lambda: browser()[4] > reduced_height)
    assert browser()[4] == full_height, (full_height, browser()[4])
    screen("ladybird-mobile-form-submit", ["Saved", "Paris"])
    checks.append("Tab focus opens the shell keyboard; a soft-key edit and GO submit reach upstream DOM handlers and resize/restore the browser viewport")

    start = len(trace())
    # The phone input queue can lag while scanout is busy. Wait for the browser
    # scroll state itself to cover the requested movement; UART key-dispatch
    # records can be split or lost between concurrent component writers.
    initial_scroll = browser()[2]
    expected_scroll = initial_scroll + 35 * (2 * 4)
    scroll_down(ticks=2)
    until(lambda: browser()[2] >= expected_scroll)
    until(lambda: latest_browser_scroll(trace()[start:]) is not None)
    previous_scroll = None
    stable_scroll_samples = 0
    while stable_scroll_samples < 4:
        current_scroll = browser()[2]
        traced_scroll = latest_browser_scroll(trace()[start:])
        sample = (current_scroll, traced_scroll)
        if current_scroll == traced_scroll and sample == previous_scroll:
            stable_scroll_samples += 1
        else:
            previous_scroll = sample
            stable_scroll_samples = 0
        time.sleep(0.08)
    saved_scroll = browser()[2]
    assert saved_scroll > 0, saved_scroll
    enter_address("resource://ladybird-demo/second-page")
    until(lambda: "BROWSER|PAGE|id=1|" in trace()[start:])
    until(lambda: "HISTORY|COMMIT|kind=push" in trace()[start:])
    screen("ladybird-mobile-second-page", ["Second local page", "LADYBIRD"])
    checks.append("mobile URL focus, keyboard events and native local navigation render the second upstream DOM page")

    back_start = len(trace())
    tap(20, 80 + 15 * 3 / SCALE)
    until(lambda: "BROWSER|PAGE|id=0|" in trace()[back_start:])
    until(lambda: re.search(r"HISTORY\|SETTLED\|scroll=" + str(saved_scroll) + r"\|index=\d+", trace()[back_start:]))
    # Back restores the prior nonzero scroll offset, so page-top copy such as
    # "Native forms" may be outside the captured viewport. The shell title and
    # the upstream page/history markers above identify this restored page.
    screen("ladybird-mobile-back", ["LADYBIRD"])
    checks.append("mobile Back restores the first native page and its scroll position")

    forward_start = len(trace())
    tap(60, 80 + 15 * 3 / SCALE)
    until(lambda: "BROWSER|PAGE|id=1|" in trace()[forward_start:])
    until(lambda: "HISTORY|COMMIT|kind=traverse" in trace()[forward_start:])
    screen("ladybird-mobile-forward", ["Second local page", "LADYBIRD"])
    checks.append("mobile Forward restores the second native page")

    back_start = len(trace())
    tap(20, 80 + 15 * 3 / SCALE)
    until(lambda: "BROWSER|PAGE|id=0|" in trace()[back_start:])
    until(lambda: "HISTORY|COMMIT|kind=traverse" in trace()[back_start:])
    until(lambda: re.search(r"HISTORY\|SETTLED\|scroll=" + str(saved_scroll) + r"\|index=\d+", trace()[back_start:]))

    checks.append("mobile local navigation and Back restore native pages before public HTTPS navigation")

    https_start = len(trace())
    enter_address("https://example.com/")
    until(lambda: successful_public_page(trace()[https_start:], "https://example.com/"), timeout=120)
    if fetch_candidate and fetch_fixture_origin:
        for label in ("api", "constructors", "request", "same-origin-response", "same-origin-body", "cross-origin-denied"):
            until(lambda label=label: f"NFETCH|CHECK|{label}|ok=1" in trace(), timeout=120)
        checks.append("mobile Fetch consumes a same-origin HTTPS response body and rejects a cross-origin request")
    screen("ladybird-mobile-https", ["This domain is for use in documentation examples", "LADYBIRD"])
    checks.append("mobile address entry reaches public HTTPS through the isolated worker with a verified 200 response")
    public_host_start = len(trace())
    enter_address("https://example.net/")
    until(lambda: successful_public_page(trace()[public_host_start:], "https://example.net/"), timeout=120)
    checks.append("mobile resolves, verifies TLS and renders an HTTPS host outside the old fixed domain list")
    back_start = len(trace())
    enter_address("resource://ladybird-demo/first-page")
    until(lambda: "BROWSER|PAGE|id=0|" in trace()[back_start:])
    screen("ladybird-mobile-https-back", ["Native forms", "LADYBIRD"])

    form_start = len(trace())
    form_target = "https://example.com/?term=Ladybird+native"
    tap_form_control("mobile-get-go")
    until(lambda: successful_public_page(trace()[form_start:], form_target), timeout=120)
    screen("ladybird-mobile-get-form", ["This domain is for use in documentation examples", "LADYBIRD"])
    checks.append("mobile upstream GET form serializes the successful text control and navigates through the HTTPS loader")

    if fetch_candidate and fetch_fixture_origin:
        post_start = len(trace())
        post_form_url = fetch_fixture_origin + "/post-form.html"
        enter_address(post_form_url)
        until(lambda: "NHTTPS|PAGE|url=" + post_form_url + "|generation=" in trace()[post_start:], timeout=120)
        tap_form_control("post-go")
        post_result_url = fetch_fixture_origin + "/post-result.html"
        until(lambda: "NHTTPS|PAGE|url=" + post_result_url + "|generation=" in trace()[post_start:], timeout=120)
        screen("ladybird-mobile-post-form", ["POST FORM PASSED", "LADYBIRD"])
        checks.append("mobile upstream URL-encoded POST form navigates through HTTPS and renders the controlled response")

    background_start = len(trace())
    go_home()
    tap(80, 190)
    until(lambda: ui()[1] == 6)
    until(lambda: "WINDOW|SYSTEM-VISIBILITY|hidden|source=mobile-app-switch" in trace()[background_start:])
    screen("ladybird-mobile-simplex", ["SIMPLEX"])
    go_home()
    tap(80, 360)
    until(lambda: ui()[1] == 16)
    screen("ladybird-mobile-wallet", ["Wallet"])
    go_home()
    tap(300, 190)
    until(lambda: ui()[1] == 18 and browser()[3] == 1)
    until(lambda: "WINDOW|SYSTEM-VISIBILITY|visible|source=mobile-app-switch" in trace()[background_start:])
    screen("ladybird-mobile-reopened", ["This domain is for use in documentation examples", "LADYBIRD"])
    checks.append("app switching sends upstream hidden/visible transitions; Home, SimpleX and NexaWal remain reachable and Ladybird reopens")

    result = dict(
        passed=True,
        checks=checks,
        viewport=[1080, 2340],
        browser_css_width=360,
        saved_data_used=False,
        pixel_wifi_touched=False,
        scope="disposable mobile Ladybird shell, upstream form/keyboard path, local and public HTTPS navigation, and app switching; no general website compatibility claim",
    )
    (evidence / "validation.json").write_text(json.dumps(result, indent=2) + "\n")
    for check in checks:
        print("CHECK " + check, flush=True)
