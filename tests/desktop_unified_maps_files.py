"""Unified desktop offline Maps + trusted Files picker + encrypted saved-place checks."""
import json
import re
import shutil
import struct
import subprocess
import time
from pathlib import Path

from desktop_dock_geometry import item_center as dock_item_center
from desktop_gpu_capture import capture

SAVED_PLACE_NAME = "fileskeep27"


class UnifiedMapsFilesCase:
    def __init__(self, monitor, data, evidence, *, gpu=True, map_files=False, lifecycle=None):
        self.q = monitor
        self.data = Path(data)
        self.evidence = Path(evidence)
        self.gpu = gpu
        self.map_files = map_files
        self.lifecycle = lifecycle
        self.checks = []
        self.private_banks = None
        self.label_frames = []

    def read(self, address, size):
        p = self.data / "unified-maps-read.bin"
        try:
            self.q.send("pmemsave", {"val": address, "size": size, "filename": str(p)})
            return p.read_bytes()
        finally:
            p.unlink(missing_ok=True)

    def mode(self):
        return struct.unpack("<6I", self.read(0x5fb92000, 24))

    def scene(self):
        for _ in range(200):
            a = struct.unpack("<20I", self.read(0x5fbb4000, 80))
            b = struct.unpack("<I", self.read(0x5fbb4000, 4))[0]
            if a[0] and not (a[0] & 1) and a[0] == b:
                return a
            time.sleep(0.002)
        raise TimeoutError("no stable four-window desktop scene state")

    def st(self):
        for _ in range(40):
            raw = self.read(0x5fb96000, 8192)
            s = struct.unpack("<1024Q", raw)
            if s[0] and not (s[0] & 1) and s[0] == struct.unpack("<Q", self.read(0x5fb96000, 8))[0]:
                return s
            time.sleep(0.002)
        return (0,) * 1024

    def window(self):
        return self.scene()[16:20]

    def until(self, predicate, seconds=120):
        end = time.monotonic() + seconds
        while time.monotonic() < end:
            text = (self.data / "trace.log").read_text(errors="replace")
            for bad in ("DESKTOP_GPU|FAIL|", "MAPS_LOCK|FAIL|", "TRIO|FAIL|",
                        "COMAPS|FAIL|", "MON|ERROR", "VMFault", "panicked at", "ERASURE_FAILED"):
                if bad in text:
                    raise RuntimeError("desktop Maps/Files fault: " + text[-4000:])
            v = predicate()
            if v:
                return v
            if self.lifecycle is not None:
                self.lifecycle.activity()
            time.sleep(0.05)
        raise TimeoutError("Maps/Files timeout: " + str(self.st()[960:982]) + " " + str(self.st()[4:16]))

    def pos(self, x, y, down=None):
        m = self.mode()
        w, h = m[2] // 2, m[3] // 2
        events = [
            {"type": "abs", "data": {"axis": axis, "value": round(v * 32767 / (limit - 1))}}
            for axis, v, limit in (("x", x, w), ("y", y, h))
        ]
        if down is not None:
            events.append({"type": "btn", "data": {"button": "left", "down": down}})
        self.q.send("input-send-event", {"events": events})

    def tap_p(self, x, y):
        self.pos(x, y, True)
        time.sleep(0.08)
        self.pos(x, y, False)
        time.sleep(0.1)

    def tap(self, x, y):
        s = self.scene()
        self.tap_p(s[16] + x, s[17] + y)

    def key(self, code):
        self.q.send("input-send-event", {"events": [
            {"type": "key", "data": {"down": d, "key": {"type": "qcode", "data": code}}}
            for d in (True, False)
        ]})

    def word(self, text):
        if self.lifecycle is not None:
            self.lifecycle.activity()
        for c in text:
            self.key(c)
            time.sleep(0.05)

    def stable_gpu(self):
        target = self.scene()[0]
        def done():
            a = struct.unpack("<32I", self.read(0x5fba0000, 128))
            b = struct.unpack("<I", self.read(0x5fba0000, 4))[0]
            return a[0] and not (a[0] & 1) and a[0] == b and a[1] >= target and a[2] > 0
        self.until(done, seconds=45)

    def open_maps(self):
        self.until(lambda: self.st()[1] == 0x4E584D4150303031 and self.st()[13] == 0)
        m = self.mode()
        viewport = (m[2], m[3])
        self.tap_p(*dock_item_center(viewport, 4, 4))
        self.until(lambda: self.scene()[2] == 4 and self.window()[3] == 1 and self.st()[4] == 1 and self.st()[3] > 0)

    def minimize_maps(self):
        x, y, _, visible = self.window()
        if visible:
            self.tap_p(x + 490, y - 22)
            self.until(lambda: self.window()[3] == 0 and self.st()[4] == 0)

    def screen_crop(self, name, words=()):
        norm = lambda x: re.sub("[^a-z0-9]", "", x.lower())
        end = time.monotonic() + 40
        last_text = ""
        while time.monotonic() < end:
            if self.lifecycle is not None:
                self.lifecycle.activity()
            p = self.data / "unified-maps-screen.ppm"
            capture(self.q, p, self.gpu)
            target = self.evidence / (name + ".png")
            subprocess.run(["magick", str(p), str(target)], check=True)
            sc = self.scene()
            crop = self.data / "unified-maps-crop.png"
            subprocess.run([
                "magick", str(target),
                "-crop", f"1120x{self.st()[9] * 2}+{sc[16] * 2}+{sc[17] * 2}",
                "+repage", "-colorspace", "Gray", "-negate", str(crop),
            ], check=True)
            last_text = subprocess.run(
                ["tesseract", str(crop), "stdout", "--psm", "11"],
                text=True, capture_output=True, check=True, timeout=25,
            ).stdout
            (self.evidence / (name + ".ocr.txt")).write_text(last_text)
            if all(norm(w) in norm(last_text) for w in words):
                return p.read_bytes()
            time.sleep(0.2)
        raise AssertionError((name, words, last_text))

    def check_labels(self, name):
        s = self.st()
        count = s[10]
        assert 0 < count <= 24, (name, count)
        raw = b"".join(struct.pack("<Q", v) for v in s[464:512])
        boxes = [struct.unpack_from("<4I", raw, i * 16) for i in range(count)]
        for i, (l, t, r, b) in enumerate(boxes):
            assert 0 <= l < r <= 1120 and 64 * 2 <= t < b <= (s[9] - 36) * 2, (name, boxes[i], s[9])
            for ll, tt, rr, bb in boxes[:i]:
                assert not (l < rr and ll < r and t < bb and tt < b), (name, boxes[i], (ll, tt, rr, bb))
        self.label_frames.append({"name": name, "frame": s[3], "zoom": s[8], "count": count})

    def banks(self):
        with (self.data / "maps.img").open("rb") as f:
            f.seek(1024 * 1024)
            return f.read(8192)

    def open_saved(self):
        if self.st()[880]:
            if self.st()[961]:
                self.tap(80, 264)
                self.until(lambda: self.st()[961] == 0)
            self.tap(85, 26)
            self.until(lambda: not self.st()[880])
        self.tap(430, self.st()[9] - 16)
        self.until(lambda: self.st()[849] == 1 and self.st()[850] and not self.st()[852])

    def close_saved(self):
        if self.st()[849]:
            self.tap(535, 92)
            self.until(lambda: self.st()[849] == 0)

    def check_saved(self, label):
        self.open_saved()
        assert self.st()[851] == 1
        self.screen_crop(label, [SAVED_PLACE_NAME, "Saved places"])
        assert self.banks() == self.private_banks
        self.close_saved()

    def initial(self):
        self.open_maps()
        self.stable_gpu()
        raw = self.screen_crop("desktop-maps-open", ["Gibraltar", "CoMaps", "Maps"])
        head = re.match(rb"P6\s+(\d+)\s+(\d+)\s+255\s", raw)
        assert head
        import numpy as np
        p = np.frombuffer(raw[head.end():], dtype=np.uint8).reshape(int(head[2]), int(head[1]), 3)
        x, y, _, _ = self.window()
        region = p[(y + 64) * 2:(y + self.mode()[5] - 36) * 2, x * 2:(x + 560) * 2]
        counts = {
            n: int(np.sum(np.all(region == c, axis=2)))
            for n, c in {
                "water": (155, 203, 214),
                "green": (182, 211, 171),
                "building": (185, 179, 171),
                "street": (255, 255, 255),
            }.items()
        }
        assert min(counts.values()) > 200, counts
        initial_state = self.st()
        self.check_labels("overview")

        # Zoom + drag-pan + reset zoom
        self.tap(470, 35)
        self.until(lambda: self.st()[8] == 1)
        self.screen_crop("desktop-maps-zoomed", ["Gibraltar", "Zoom 1"])
        self.check_labels("zoom")

        before = self.st()
        wx, wy, _, _ = self.window()
        self.pos(wx + 200, wy + 220, True)
        for i in range(1, 13):
            self.pos(wx + 200 + 8 * i, wy + 220 + 2 * i)
            time.sleep(0.03)
        self.pos(wx + 296, wy + 244, False)
        self.until(lambda: self.st()[5] != before[5] and self.st()[6] != before[6])
        self.check_labels("pan")

        self.tap(525, 35)
        self.until(lambda: self.st()[8] == 0 and self.st()[5:8] == initial_state[5:8])

        # Held window drag preserves retained texture without rerasterizing
        wx, wy, _, _ = self.window()
        old_frame = self.st()[3]
        dx = -24 if wx > 48 else 24
        self.pos(wx + 180, wy - 22, True)
        self.pos(wx + 180 + dx, wy - 22)
        self.until(lambda: self.window()[0] != wx and abs(self.window()[0] - (wx + dx)) <= 1)
        self.stable_gpu()
        self.pos(wx + 180 + dx, wy - 22, False)
        assert self.st()[3] == old_frame
        self.checks.append("offline Maps dock window renders Gibraltar vector layers/labels, zooms, pans, and drags without rerasterizing")

        if self.map_files:
            assert self.st()[960] == 0x4E584D494D503031 and self.st()[968] == 7
            # Search and save encrypted place
            self.tap(369, 35)
            self.until(lambda: self.st()[705])
            self.word("gibraltar")
            self.until(lambda: self.st()[707] > 0)
            self.key("ret")
            self.until(lambda: not self.st()[705] and self.st()[513])
            self.tap(505, self.st()[9] - 58)
            self.until(lambda: self.st()[849] == 1 and self.st()[851] == 1 and not self.st()[852])
            self.tap(470, 148)
            self.until(lambda: self.st()[849] == 6)
            self.word(SAVED_PLACE_NAME)
            self.key("ret")
            self.until(lambda: self.st()[849] == 1 and not self.st()[852])
            self.screen_crop("desktop-maps-saved-place", [SAVED_PLACE_NAME])
            self.close_saved()
            self.private_banks = self.banks()
            assert any(m in self.private_banks for m in (b"NXMPS004", b"NXMPS002")), self.private_banks[:16]
            assert SAVED_PLACE_NAME.encode() not in (self.data / "maps.img").read_bytes()

            # Open trusted Files picker, verify forged-grant/enumeration denials, and import v1 -> v2
            if not self.st()[880]:
                self.tap(85, 26)
                self.until(lambda: self.st()[880])
            self.tap(460, 258)
            self.until(lambda: self.st()[976] == 1, 60)
            self.screen_crop("desktop-files-picker", ["Files", "Choose one offline region", "gibraltar-v1", "gibraltar-v2"])
            self.tap(60, 138)
            self.until(lambda: self.st()[961] in (2, 6), 120)
            assert self.st()[961] == 2 and self.st()[980] >= 4
            self.tap(100, 220)
            self.until(lambda: self.st()[961] == 5 and self.st()[13] == 0, 150)
            assert self.st()[968] == 15 and self.st()[967] == 1
            self.check_saved("desktop-saved-after-file-import")

            if not self.st()[880]:
                self.tap(85, 26)
                self.until(lambda: self.st()[880])
            if self.st()[961] in (5, 6, 7):
                self.tap(80, 264)
                self.until(lambda: self.st()[961] == 0)
            self.tap(460, 258)
            self.until(lambda: self.st()[976] == 1, 60)
            self.tap(60, 138 + 62)
            self.until(lambda: self.st()[961] in (2, 6), 120)
            assert self.st()[961] == 2
            self.tap(100, 220)
            self.until(lambda: self.st()[961] == 5 and self.st()[13] == 0, 150)
            assert self.st()[964] == 2 and self.st()[967] == 1
            self.check_saved("desktop-saved-after-file-update")
            self.checks.append("trusted Files selected-file picker denies forged/enumeration access, imports/updates offline regions, and preserves encrypted saved places")

        self.minimize_maps()
        m = self.mode()
        self.tap_p(*dock_item_center((m[2], m[3]), 4, 1))

    def verify_recovered(self, label):
        self.open_maps()
        if self.map_files:
            assert self.st()[964] == 2 and self.st()[967] == 1 and not self.st()[976]
            self.check_saved(f"desktop-saved-{label}")
        else:
            self.screen_crop(f"desktop-maps-{label}", ["Gibraltar", "Maps"])
        self.minimize_maps()
        m = self.mode()
        self.tap_p(*dock_item_center((m[2], m[3]), 4, 1))
        report = {
            "passed": True,
            "map_files": self.map_files,
            "checks": self.checks,
            "label_frames": self.label_frames,
            "region_versions": list(self.st()[964:968]) if self.map_files else None,
            "saved_data_used": False,
        }
        (self.evidence / "desktop-maps-files-validation.json").write_text(json.dumps(report, indent=2) + "\n")
