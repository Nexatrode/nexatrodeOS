import importlib.util
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location(
    "desktop_ladybird_storage_input", ROOT / "tests/desktop_ladybird_storage_input.py")
driver = importlib.util.module_from_spec(spec)
spec.loader.exec_module(driver)


class DesktopLadybirdStorageInputTests(unittest.TestCase):
    def test_fixture_stage_uses_complete_candidate_then_native_sites_fallback(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            stale = root / "stale-cookie-js"
            current = root / "native-sites"
            stale.mkdir()
            current.mkdir()
            for rel in ("fixture.json", "test-fixture-tls/server.pem",
                        "test-fixture-tls/server.key"):
                path = current / rel
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text("fixture")
            self.assertEqual(driver.storage_fixture_stage((stale, current)), current)
            (stale / "fixture.json").write_text("fixture")
            self.assertEqual(driver.storage_fixture_stage((stale, current)), current)

    def test_successful_upstream_local_storage_checks_are_required(self):
        trace = "\n".join((
            "NHTTPS|CHECK|local-storage-api|ok=1",
            "NHTTPS|CHECK|local-storage-write|ok=1",
            "NHTTPS|CHECK|local-storage-remove-clear|ok=1",
        ))
        self.assertEqual(driver.validate_checks(
            trace, ("local-storage-api", "local-storage-write", "local-storage-remove-clear")),
            ("local-storage-api", "local-storage-write", "local-storage-remove-clear"))

    def test_storage_checks_survive_interleaved_service_console_output(self):
        trace = (
            "NHTTPSSLINT SIMPLEX CHATS 0\n|CHECK|local-storage-api|ok=1\n"
            "NHTTPS|CHECK|local-storage-wVAULT|FILE_READ|channel=Channel { index: 7 } file=0\n"
            "rite|ok=1\n"
        )
        self.assertEqual(driver.validate_checks(
            trace, ("local-storage-api", "local-storage-write")),
            ("local-storage-api", "local-storage-write"))

    def test_address_navigation_does_not_gate_on_interleaved_focus_marker(self):
        source = (ROOT / "tests/desktop_ladybird_storage_input.py").read_text()
        address = source.split("        def address(self, path):", 1)[1].split(
            "        def wait(self, pattern", 1)[0]
        self.assertIn('self.keys(["ctrl", "l"])', address)
        self.assertNotIn('self.wait(r"BROWSER\\|ADDRESS-FOCUS"', address)

    def test_failed_or_missing_browser_checks_are_rejected(self):
        with self.assertRaisesRegex(AssertionError, "browser check failed: local-storage-write"):
            driver.validate_checks("NHTTPS|CHECK|local-storage-write|ok=0",
                                   ("local-storage-write",))
        with self.assertRaisesRegex(AssertionError, "missing browser check: local-storage-write"):
            driver.validate_checks("", ("local-storage-write",))

    def test_guest_fault_is_rejected(self):
        with self.assertRaisesRegex(AssertionError, "browser runtime failed"):
            driver.validate_checks("LADYBIRD|FAIL|abort", ("local-storage-write",))

    def test_guest_stays_awake_while_browser_checks_wait(self):
        source = (ROOT / "tests/desktop_ladybird_storage_input.py").read_text()
        self.assertIn("life.activity()", source)
        self.assertIn("min(0.04, remaining)", source)
        self.assertIn(
            "SITE|IDLE|pending=0",
            driver.normalize_interleaved_console("SITE|IDLE|pendSLINT SIMPLEX CHATS 0\ning=0"),
        )


if __name__ == "__main__":
    unittest.main()
