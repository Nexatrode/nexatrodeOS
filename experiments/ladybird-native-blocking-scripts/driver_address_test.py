# SPDX-License-Identifier: BSD-2-Clause
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "experiments/ladybird-native-sites"))
sys.path.insert(0, str(ROOT / "experiments/ladybird-native-inline-style"))
from driver import Driver


class SingleFramePerTypedCharacter(Driver):
    def __init__(self, stage):
        self.stage = stage
        self.buffer = ""
        self.typed = []

    def output(self):
        return self.buffer

    def keys(self, names):
        if names == ["ctrl", "l"]:
            self.buffer += "BROWSER|ADDRESS-FOCUS\n"
        elif names == ["ret"]:
            pass
        else:
            self.typed.append(names)
        self.buffer += "PAINT|FRAME|phase=100|revision=1|hash=1|width=696|scroll=0\n"

    def wait(self, pattern, start=0, timeout=55):
        import re
        match = re.search(pattern, self.buffer[start:])
        if match is None:
            raise TimeoutError(pattern)
        return start + match.end()


class DriverAddressTest(unittest.TestCase):
    def test_shifted_character_needs_one_redraw_not_one_per_qcode(self):
        with tempfile.TemporaryDirectory() as temp:
            stage = Path(temp)
            (stage / "fixture.json").write_text(json.dumps({"good_port": 443, "bad_port": 444}))
            driver = SingleFramePerTypedCharacter(stage)
            driver.address("/")
            self.assertIn(("shift", "semicolon"), driver.typed)

    def test_shifted_punctuation_address_does_not_wait_for_extra_redraws(self):
        with tempfile.TemporaryDirectory() as temp:
            stage = Path(temp)
            (stage / "fixture.json").write_text(json.dumps({"good_port": 443, "bad_port": 444}))
            driver = SingleFramePerTypedCharacter(stage)
            driver.address("/cookie-vault-persist-first.html")
            self.assertGreater(len(driver.typed), len("/cookie-vault-persist-first.html"))


if __name__ == "__main__":
    unittest.main()
