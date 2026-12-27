import importlib.util
import json
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("mobile_tool", ROOT / "tools/mobile.py")
mobile_tool = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mobile_tool)


class MobileCommandTests(unittest.TestCase):
    def test_platform_manifest_declares_unified_cnode18_bounded_profile(self):
        manifest = json.loads((ROOT / "platforms/utm-mobile.json").read_text())
        self.assertEqual(manifest["apps"], ["simplex", "nexawal", "ladybird", "maps"])
        self.assertEqual(manifest["browser_profile"], "experimental-bounded-native-ladybird")
        self.assertEqual(manifest["fallback_browser"], "netsurf (--netsurf)")
        self.assertEqual(manifest["maps_profile"], "bounded-offline-viewer-router")
        self.assertEqual(manifest["root_cnode_size_bits"], 18)
        self.assertEqual(manifest["resolution"], [1080, 2340])
        self.assertTrue(manifest["os_session_lock"])
        self.assertEqual(
            manifest["managed_lock_domains"],
            ["offline_map", "map_store", "files_picker", "native_browser", "browser_https"],
        )

    def test_default_build_selects_ladybird_encrypted_storage_files_and_wrapped_lock(self):
        captured = []
        with patch.object(mobile_tool, "run_cmd", side_effect=lambda cmd: captured.append([str(x) for x in cmd])):
            mobile_tool.main(["build", "--output", str(ROOT / "build/mobile-browser/test-stage")])
        self.assertEqual(len(captured), 1)
        cmd = captured[0]
        for flag in (
            "--ladybird",
            "--browser-storage",
            "--maps",
            "--map-storage",
            "--map-private",
            "--map-import",
            "--map-files",
            "--map-files-fixture",
            "--maps-os-unlock",
            "--observe",
        ):
            self.assertIn(flag, cmd)

    def test_netsurf_fallback_remains_selectable(self):
        captured = []
        with patch.object(mobile_tool, "run_cmd", side_effect=lambda cmd: captured.append([str(x) for x in cmd])):
            mobile_tool.main(["build", "--netsurf", "--unlocked", "--output", str(ROOT / "build/mobile-browser/test-ns")])
        cmd = captured[0]
        self.assertNotIn("--ladybird", cmd)
        self.assertNotIn("--browser-storage", cmd)
        self.assertNotIn("--maps-os-unlock", cmd)

    def test_locked_mobile_check_resets_only_the_reused_disposable_vm(self):
        guest = ROOT / "build/mobile-browser/unified-mobile"
        captured = []
        with patch.object(mobile_tool, "default_template", return_value=ROOT / "template.plist"), \
             patch.object(mobile_tool, "run_cmd", side_effect=lambda cmd: captured.append([str(x) for x in cmd])):
            mobile_tool.main(["check", "--guest", str(guest), "--background"])
        self.assertEqual(len(captured), 2)
        reset, lifecycle = captured
        self.assertIn(str(ROOT / "tests/mobile_browser_utm.py"), reset)
        self.assertIn("--reuse", reset)
        self.assertIn("--reset-disk", reset)
        self.assertIn("--qmp-only", reset)
        self.assertIn("--boot-only", reset)
        self.assertNotIn("--run", reset)
        self.assertIn(str(ROOT / "tests/mobile_maps_session_utm.py"), lifecycle)
        self.assertIn("--qmp-only", lifecycle)


if __name__ == "__main__":
    unittest.main()
