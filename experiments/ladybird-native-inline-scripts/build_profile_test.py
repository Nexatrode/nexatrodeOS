# SPDX-License-Identifier: BSD-2-Clause
import importlib.util
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("inline_build_profile", HERE / "build.py")
build = importlib.util.module_from_spec(spec)
spec.loader.exec_module(build)


class InlineBuildProfile(unittest.TestCase):
    def test_owns_native_script_units_without_replacing_upstream_parser(self):
        root = HERE.parents[1]
        stage = root / "build/ladybird-native-inline-scripts"
        jobs = build.owned_jobs(root, stage)
        self.assertEqual([name for name, _, _ in jobs], ["HTMLScriptElement", "Scripts", "ClassicScript", "painter"])
        self.assertFalse(any("ParserBridge" in str(recipe) for _, recipe, _ in jobs))
        self.assertTrue((root / "build/ladybird-native-globals/ParserBoundary.o").exists())


if __name__ == "__main__":
    unittest.main()
