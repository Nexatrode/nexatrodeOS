import importlib.util
import re
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location(
    "desktop_ladybird_storage_input", ROOT / "tests/desktop_ladybird_storage_input.py")
driver = importlib.util.module_from_spec(spec)
spec.loader.exec_module(driver)


class DesktopLadybirdStorageInputTests(unittest.TestCase):
    def test_browser_idle_survives_worker_and_broker_serial_interleaving(self):
        pattern = driver.browser_idle_pattern()
        split = (
            "SI-WORKER|SERVICE|HOST-RUN|agent=2\\nNEXA-WORKER|SERVICE|START|ok=1|agent=2\n"
            "NEXA-WORKER|HTTPS-NOTIFY|channel=6\n"
            "HTTPS|START|id=1|host=10.0.2.2\n"
            "HASKELL_TCP|bind local=42002 slot=5\n"
            "HASKELL_TCP|open slot=5 10.0.2.2:56529\n"
            "TE|IDLE|pending=0\n"
        )
        self.assertEqual(re.search(pattern, split).end(), len(split))
        self.assertIsNotNone(re.search(pattern, "SITE|IDLE|pending=0\n"))
        self.assertIsNone(re.search(pattern, split.replace("pending=0", "pending=1")))
        self.assertIsNone(re.search(pattern, "SIunrelated output\nTE|IDLE|pending=0\n"))

    def test_worker_navigation_requires_canceling_pending_script(self):
        trace = (
            "NEXA-WORKER|SERVICE|TERMINATE|agent=1\n"
            "NEXA-WORKER|SERVICE|SLOT-RECLAIMED\n"
            "NHTTPS|PAGE|url=https://test/native-worker-navigation-result.html|generation=2\n"
        )
        driver.verify_worker_navigation_trace(trace, "running")
        with self.assertRaisesRegex(AssertionError, "delayed script never reached"):
            driver.verify_worker_navigation_trace(trace, "starting")
        with self.assertRaisesRegex(AssertionError, "fetch was not canceled"):
            driver.verify_worker_navigation_trace(trace, "starting", delayed_script_requested=True)
        driver.verify_worker_navigation_trace(
            trace + "NEXA-WORKER|SERVICE|CANCEL-FETCH|count=1\n", "starting",
            delayed_script_requested=True,
        )

    def test_worker_navigation_accepts_broker_cancellation_with_interleaved_serial(self):
        trace = (
            "NEXA-WORKER|SERVICE|TERMINATE|agent=58|owner=32\\n"
            "NEXA-WORKER|SERVICE|CANCEL-FETCH|couHTTPS|START|id=36|host=10.0.2.2\n"
            "nt=1\nNHTTPS|CANCELED|couHTTPS|CANCEL|client=1|command_seq=62|job_seq=61\n"
            "nt=1\nNEXA-WORKER|SERVICE|SLOT-RECLAIMED\\n"
            "NHTTPS|PAGE|url=https://test/native-worker-navigation-result.html|generation=2\n"
        )
        driver.verify_worker_navigation_trace(trace, "starting", delayed_script_requested=True)
        for marker in ("client=1", "job_seq=61"):
            with self.subTest(marker=marker), self.assertRaisesRegex(AssertionError, "fetch was not canceled"):
                driver.verify_worker_navigation_trace(
                    trace.replace(marker, marker.split("=")[0] + "=0"), "starting",
                    delayed_script_requested=True,
                )

    def test_worker_navigation_accepts_interleaved_service_cancellation(self):
        trace = (
            "NEXA-WORKER|SERVICE|TERMINATE|agent=58|owner=32\\n"
            "NEXA-WORKER|SERVICE|CAHTTPS|START|id=36|host=10.0NCEL-FETCH|count=1\n"
            "NEXA-WORKER|SERVICE|SLOT-RECLAIMED\\n"
            "NHTTPS|PAGE|url=https://test/native-worker-navigation-result.html|generation=2\n"
        )
        driver.verify_worker_navigation_trace(trace, "starting", delayed_script_requested=True)
        with self.assertRaisesRegex(AssertionError, "fetch was not canceled"):
            driver.verify_worker_navigation_trace(
                trace.replace("count=1", "count=0") + "NHTTPS|CANCELED|count=1\n", "starting",
                delayed_script_requested=True,
            )

    def test_worker_check_accepts_interleaved_serial_prefix(self):
        browser = Mock()
        browser.address.return_value = 0
        trace = "".join(f"NHTworker log\n|CHECK|{label}|ok=1\n" for label in driver.WORKER_CHECKS)
        browser.output.return_value = trace
        browser.wait_worker_result.side_effect = lambda label, start: (
            f"|{label}|ok=0" not in browser.output()[start:] and
            driver.serial_marker(f"|{label}|ok=1", browser.output()[start:]))
        with patch.object(driver, "open_browser"), patch.object(driver, "make_driver", return_value=browser):
            driver.verify_browser_workers(None, None, None, 1, None, (2560, 1564), 4)
            browser.idle.assert_called_once_with(0)
            browser.output.return_value = re.sub("ok=1", "ok=0", trace, count=1)
            with self.assertRaisesRegex(AssertionError, driver.WORKER_CHECKS[0]):
                driver.verify_browser_workers(None, None, None, 1, None, (2560, 1564), 4)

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
