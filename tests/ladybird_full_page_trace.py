#!/usr/bin/env python3
# SPDX-License-Identifier: BSD-2-Clause
"""Check End/Home on the native large-text and large-tree HTTPS fixtures.

After each fixture settles, send End, wait for a frame and send Home. Run
this checker on the resulting desktop or mobile UTM trace. Neither check
requires a new VM, a screenshot, or a copy of a guest storage image.
"""
import argparse
from pathlib import Path
import re


FRAME = re.compile(r"PAINT\|(?:MOBILE-)?FRAME\|[^\n]*?\|scroll=(\d+)\|render_us=(\d+)")
CAPTURE = re.compile(r"PAINT\|CAPTURE\|(\d+)\|boxes=")
REPLAY = re.compile(r"PAINT\|REPLAY\|capture=(\d+)\|scroll=(\d+)\|runs=(\d+)\|glyphs=(\d+)")


def normalize_trace(trace):
    # These status lines can interrupt a serial write in the middle of a
    # frame marker. Strip only the known diagnostics, including their newline.
    return re.sub(r"(?:UIINPUT\|SCANOUT|GPU\|SLINT COPY rev=\d+ y=\d+ h=\d+)\r?\n", "", trace)


def check_page(trace, name, minimum, check):
    pages = list(re.finditer(rf"NHTTPS\|PAGE\|url=https://[^/\n]+/{name}\.html\|", trace))
    if not pages:
        raise ValueError(f"Missing {name} navigation")
    page = trace[pages[-1].end():].split("NHTTPS|LOADING|", 1)[0]
    if "SITE|PAGE-ERROR" in page:
        raise ValueError(f"{name} reported a page error")
    top, moved, rest = page.partition("BROWSER|SCROLL|y=")
    if not moved or "SITE|IDLE|pending=0" not in top:
        raise ValueError(f"{name} must settle before scrolling")
    # Initial capture and inline script execution can precede page commit.
    prefix = trace[:pages[-1].start()].rsplit("NHTTPS|LOADING|", 1)[-1] + top
    captures = CAPTURE.findall(prefix)
    if not captures or f"NHTTPS|CHECK|{check}|ok=1" not in prefix:
        raise ValueError(f"Missing {name} geometry or text check")
    bottom, home, returned = rest.partition("BROWSER|SCROLL|y=0\n")
    end_frame = FRAME.search(bottom)
    top_frame = FRAME.search(returned)
    if not home or not end_frame or not top_frame or int(top_frame[1]) != 0:
        raise ValueError(f"Missing {name} End or Home frame")
    y = int(end_frame[1])
    if y < minimum or bottom.splitlines()[0] != str(y):
        raise ValueError(f"{name} End did not reach the expected page depth")
    if CAPTURE.search(bottom) or CAPTURE.search(returned[:top_frame.end()]):
        raise ValueError(f"{name} rebuilt layout while scrolling")
    # These fixtures intentionally exceed the command budget of the native
    # display-list player. A frame with a changed scroll offset can be blank.
    replay = REPLAY.search(bottom[:end_frame.start()])
    if not replay or replay[1] != captures[-1] or int(replay[2]) != y:
        raise ValueError(f"Missing {name} replay of the settled capture")
    if not int(replay[3]) or not 0 < int(replay[4]) < 32768:
        raise ValueError(f"Empty or over-budget {name} glyph replay")
    # Desktop logs the frame hash, which should change at End and recover
    # exactly at Home. The mobile surface only logs revision and geometry.
    hashes = re.findall(r"PAINT\|FRAME\|[^\n]*?\|hash=(\d+)\|", top)
    if hashes:
        def frame_hash(frame):
            match = re.search(r"\|hash=(\d+)\|", frame[0])
            if not match:
                raise ValueError(f"Missing {name} desktop frame hash")
            return match[1]

        if frame_hash(end_frame) == hashes[-1] or frame_hash(top_frame) != hashes[-1]:
            raise ValueError(f"{name} frame did not change and restore")
    if "DISPLAY-LIST|recorded|" in (bottom + returned[:top_frame.start()]):
        raise ValueError(f"{name} retried a rejected display list on viewport scroll")
    return y, int(replay[4]), int(end_frame[2])


def check_input_priority(trace):
    """PageDown, tap the mobile URL field while loading, type and Stop."""
    after_scroll = trace.split("BROWSER|SCROLL|y=220\n", 1)
    if len(after_scroll) != 2:
        raise ValueError("Missing PageDown during load")
    before_focus, focused, rest = after_scroll[1].partition("BROWSER|ADDRESS-FOCUS")
    queued = before_focus.find("BROWSER|INPUT_QUEUED|down=1|up=1")
    if not focused or queued < 0 or "NHTTPS|STOPPED" not in rest:
        raise ValueError("Missing queued tap, focus or Stop")
    # Dispatch may precede the first frame. The scroll frame already in
    # flight may finish, but another layout or frame must not jump the queue.
    waiting = before_focus[queued:]
    frames = FRAME.findall(waiting)
    if CAPTURE.search(waiting) or len(frames) > 1:
        raise ValueError("Queued address tap waited behind another layout or frame")


def check_local_layout(trace):
    """A checkbox state change must preserve unrelated paragraphs."""
    start = re.search(r"NATIVE-CSS\|INDEX\|[^\n]+\|reused=[1-9]\d*", trace)
    if not start:
        raise ValueError("Missing local style update")
    local = trace[start.end():].split("NHTTPS|LOADING|", 1)[0]
    if "LAYOUT|TREE|partial" not in local or "LAYOUT|TREE|rebuilt" in local:
        raise ValueError("Local checkbox edit rebuilt the layout tree")
    for check in ("local-state", "local-siblings"):
        if f"NHTTPS|CHECK|{check}|ok=1" not in local:
            raise ValueError(f"Missing {check} check")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("trace", type=Path)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--loading-input", action="store_true",
                      help="Check a single mobile PageDown, address tap and Stop trace")
    mode.add_argument("--local-layout", action="store_true",
                      help="Check a queue-check.html trace in isolation")
    args = parser.parse_args()
    trace = normalize_trace(args.trace.read_text(errors="replace"))
    if args.local_layout:
        check_local_layout(trace)
        print("PASS local layout")
        return
    if args.loading_input:
        check_input_priority(trace)
        print("PASS queued input priority")
        return
    for case in (("large-text", 1000, "large-text-content"),
                 ("large-tree", 35000, "large-tree-mutated-geometry")):
        y, glyphs, micros = check_page(trace, *case)
        print(f"PASS {case[0]}  scroll={y}  glyphs={glyphs}  render_us={micros}")


if __name__ == "__main__":
    main()
