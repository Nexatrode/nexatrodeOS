import unittest
from pathlib import Path
import sys
import tempfile
import time
from desktop_dock_geometry import item_center

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tests'))
from desktop_browser_input import browser_surface_address, compact_text
from desktop_trio_lock_input import Lifecycle


class DesktopLadybirdInputContract(unittest.TestCase):
    def test_live_check_rejects_locked_host_before_mutating_session_state(self):
        source = (ROOT / 'tools/desktop.py').read_text()
        guard = source.index('if a.live or a.lock_cycle or a.ladybird_resource_queue:')
        mutation = source.index("state.update(test_passed=False, validation_scope='desktop checks in progress')")
        self.assertLess(guard, mutation)
        self.assertIn('if host_locked():', source[guard:mutation])
        self.assertIn('unlock the Mac before desktop live app checks', source[guard:mutation])

    def test_dock_hitboxes_follow_three_and_four_app_compositions(self):
        self.assertEqual(
            [item_center((2560, 1600), 3, i)[0] for i in (1, 2, 3)],
            [556, 640, 724],
        )
        self.assertEqual(
            [item_center((2560, 1600), 4, i)[0] for i in (1, 2, 3, 4)],
            [514, 598, 682, 766],
        )

    def test_desktop_runner_selects_the_ladybird_interaction_path(self):
        runner = (ROOT / "tests/desktop_apps_run.py").read_text()
        exercise = (ROOT / "tests/desktop_apps_input.py").read_text()
        self.assertIn("ladybird=m.get('ladybird',False)", runner)
        self.assertIn("LadybirdCase", exercise)

    def test_ladybird_case_checks_native_navigation_and_restore(self):
        source = (ROOT / "tests/desktop_browser_input.py").read_text()
        for check in (
            "desktop-ladybird-local-forms",
            "Native forms.",
            "resource://ladybird-demo/second-page",
            "LADYBIRD / INTERACTIVE NATIVE BROWSER",
            "Second local page.",
            "def smoke_https(self):\n        self.open()\n        start=self.url('https://example.com/',verify_address=True)",
            "Ladybird resolves example.com",
            "Ladybird",
            "desktop-ladybird-validation.json",
        ):
            self.assertIn(check, source)

    def test_hidden_smoke_mode_tests_rendered_https_without_personal_workload(self):
        runner = (ROOT / "tests/desktop_apps_run.py").read_text()
        exercise = (ROOT / "tests/desktop_apps_input.py").read_text()
        source = (ROOT / "tests/desktop_browser_input.py").read_text()
        self.assertIn("--ladybird-smoke-only", runner)
        self.assertIn("ladybird_smoke_only", exercise)
        self.assertIn("documentation examples", source)

    def test_cookie_smoke_reads_browser_frame_from_composed_memory_map(self):
        with tempfile.TemporaryDirectory() as directory:
            report=Path(directory)/'report.txt'
            report.write_text("Page(2 MiB): 'frame_mr_browser_frame_000000000' @ 0x00005a800000\n")
            self.assertEqual(browser_surface_address(report),0x5a800000)
            report.write_text('no browser frame mapping\n')
            with self.assertRaisesRegex(RuntimeError,'does not contain the Ladybird browser frame'):
                browser_surface_address(report)

    def test_rendered_text_comparison_ignores_ocr_accent_noise(self):
        self.assertIn(compact_text('resource://ladybird-demo/second-page'),
                      compact_text('resource://ladybird-démo/second-page'))

    def test_desktop_shell_names_the_native_browser_from_the_build_profile(self):
        cargo = (ROOT / "experiments/slint-notes/Cargo.toml").read_text()
        slint = (ROOT / "experiments/slint-notes/ui/desktop_shell.slint").read_text()
        shell = (ROOT / "experiments/desktop-shell/shell.rs").read_text()
        builder = (ROOT / "tests/desktop_apps_utm.py").read_text()
        self.assertIn('desktop-ladybird-shell = ["desktop-browser-shell"]', cargo)
        self.assertIn('root.browser-name', slint)
        self.assertIn('active: bool, title: string', slint)
        self.assertIn('root.real-apps ? win.title', slint)
        self.assertIn('cfg!(feature="desktop-ladybird-shell")', shell)
        self.assertIn('title: window_title((i + 1) as i32)', shell)
        self.assertIn('3 if cfg!(feature="desktop-ladybird-shell") => "Ladybird"', shell)
        self.assertIn('old.title!=data.title', shell)
        self.assertIn("if a.ladybird:shell_features.append('desktop-ladybird-shell')", builder)
        browser_test = (ROOT / "tests/desktop_browser_input.py").read_text()
        self.assertIn("window_title('desktop-ladybird-window-title','Ladybird')", browser_test)

    def test_url_entry_uses_rendered_address_instead_of_interleaved_serial_ack(self):
        source = (ROOT / "tests/desktop_browser_input.py").read_text()
        self.assertIn("Serial output", source)
        self.assertIn("time.sleep(.06)", source)
        self.assertIn("time.sleep(.25)", source)
        self.assertIn("verify_address=True", source)
        self.assertNotIn("ADDRESS-KEY|code=", source)
        self.assertNotIn("ADDRESS.{0,200}FOCUS", source)

    def test_lock_keepalive_does_not_read_qmp_memory_during_passphrase_kdf(self):
        source = (ROOT / "tests/desktop_trio_lock_input.py").read_text()
        activity = source.split("    def activity(self):", 1)[1].split("    def until(", 1)[0]
        self.assertIn("input-send-event", activity)
        self.assertNotIn("self.status()", activity)

    def test_lock_keepalive_works_without_a_qmp_memory_reader(self):
        class InputOnlyQmp:
            def __init__(self):
                self.commands = []

            def send(self, command, arguments=None):
                self.commands.append((command, arguments))

        qmp = InputOnlyQmp()
        lifecycle = Lifecycle(qmp, Path("."), Path("."))
        lifecycle.last = time.monotonic() - 11
        lifecycle.activity()
        self.assertEqual(len(qmp.commands), 1)
        self.assertEqual(qmp.commands[0][0], "input-send-event")

    def test_browser_screen_checks_keepalive_around_slow_capture_and_ocr(self):
        source = (ROOT / "tests/desktop_browser_input.py").read_text()
        screen = source.split("    def screen(self,name,required):", 1)[1].split(
            "    def window_title(", 1
        )[0]
        for blocking_call in (
            "capture(self.monitor,ppm,self.gpu)",
            "subprocess.run(['magick',str(ppm)",
            "tesseract',str(crop),'stdout','--psm','11'",
            "tesseract',str(crop),'stdout','--psm','6'",
        ):
            call = screen.index(blocking_call)
            recent_lines = screen[:call].splitlines()[-5:]
            self.assertTrue(any("self.lifecycle.activity()" in line for line in recent_lines))


if __name__ == "__main__":
    unittest.main()
