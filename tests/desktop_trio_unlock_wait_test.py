"""The disposable lock harness must stay active while an unlock completes."""
import ast
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch

SOURCE = Path(__file__).with_name("desktop_trio_lock_input.py")


class UnlockWaitTests(unittest.TestCase):
    def test_reboot_accepts_presented_retina_lock_with_interleaved_serial_log(self):
        from desktop_trio_lock_input import Lifecycle

        with TemporaryDirectory() as temp:
            trace = Path(temp) / "trace.log"
            trace.write_text("DISPLAY_AGENT|RSIMPLEX_SESSION|BOOT_SNAPSHOT_RANGE|16\n")
            harness = Lifecycle(Mock(), trace.parent, trace.parent)
            harness.status = Mock(return_value=(2, 0, 2, 0, 60000, 3, 0, 0, 2, 0))
            harness.marker = Mock()
            harness.key = Mock()
            harness.screenshot = Mock()
            harness.recover_chat = Mock()
            boot = {"ready": True, "gpu": [0] * 9 + [2560, 1564]}
            harness.locked = Mock(return_value=boot)
            reached_reboot_unlock = RuntimeError("reached reboot unlock")
            harness.unlock = Mock(side_effect=[None, reached_reboot_unlock])

            def check_once(predicate, **kwargs):
                value = predicate()
                self.assertTrue(value, "stable Retina lock should satisfy the reboot wait")
                return value

            harness.until = check_once
            with patch("desktop_trio_lock_input.time.sleep"):
                with self.assertRaisesRegex(RuntimeError, "reached reboot unlock"):
                    harness.finish({"trace": trace, "send": Mock()})
            harness.q.send.assert_called_once_with("system_reset")
            harness.unlock.assert_called_with(1, 1)

    def test_unlock_poll_keeps_disposable_vm_awake(self):
        tree = ast.parse(SOURCE.read_text())
        lifecycle = next(node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == "Lifecycle")
        method = next(node for node in lifecycle.body if isinstance(node, ast.FunctionDef) and node.name == "unlock")
        calls = [node for node in ast.walk(method) if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "until"]
        self.assertEqual(len(calls), 1)
        self.assertTrue(any(keyword.arg == "awake" and isinstance(keyword.value, ast.Constant) and keyword.value.value is True for keyword in calls[0].keywords))

    def test_unlock_waits_for_welcome_screen_transition_before_typing(self):
        tree = ast.parse(SOURCE.read_text())
        lifecycle = next(node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == "Lifecycle")
        method = next(node for node in lifecycle.body if isinstance(node, ast.FunctionDef) and node.name == "unlock")
        calls = [node for node in ast.walk(method) if isinstance(node, ast.Call)
                 and isinstance(node.func, ast.Attribute) and node.func.attr == "marker"]
        self.assertTrue(any(call.args and isinstance(call.args[0], ast.Constant)
                            and call.args[0].value == "LOCK_AUTH|WELCOME_DISMISSED" for call in calls))
        ready = next(i for i, call in enumerate(calls) if call.args and isinstance(call.args[0], ast.Constant)
                     and call.args[0].value == "LOCK_AUTH|WELCOME_READY")
        dismissed = next(i for i, call in enumerate(calls) if call.args and isinstance(call.args[0], ast.Constant)
                         and call.args[0].value == "LOCK_AUTH|WELCOME_DISMISSED")
        self.assertLess(ready, dismissed)
        auth = (SOURCE.parents[1] / "experiments/desktop-lock/auth.rs").read_text()
        self.assertIn('debug_println!("LOCK_AUTH|WELCOME_READY")', auth)
        self.assertIn('debug_println!("LOCK_AUTH|WELCOME_DISMISSED")', auth)

    def test_awake_signal_only_moves_pointer_without_reading_memory(self):
        from unittest.mock import Mock, patch
        from desktop_trio_lock_input import Lifecycle
        harness = Lifecycle(Mock(), None, None)
        with patch("desktop_trio_lock_input.time.monotonic", return_value=20):
            harness.activity()
        harness.q.send.assert_called_once()
        command, payload = harness.q.send.call_args.args
        self.assertEqual(command, "input-send-event")
        self.assertEqual([(e["type"], e["data"]["axis"]) for e in payload["events"]], [("abs", "x"), ("abs", "y")])

    def test_auth_markers_keep_setup_active(self):
        tree = ast.parse(SOURCE.read_text())
        lifecycle = next(node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == "Lifecycle")
        method = next(node for node in lifecycle.body if isinstance(node, ast.FunctionDef) and node.name == "marker")
        until_calls = [node for node in ast.walk(method) if isinstance(node, ast.Call)
                       and isinstance(node.func, ast.Attribute) and node.func.attr == "until"]
        self.assertEqual(len(until_calls), 1)
        self.assertTrue(any(keyword.arg == "awake" and isinstance(keyword.value, ast.Constant)
                            and keyword.value.value is True for keyword in until_calls[0].keywords))
        self.assertIn("token=s.rsplit('|',1)[-1] or s", SOURCE.read_text())
        enroll = next(node for node in lifecycle.body if isinstance(node, ast.FunctionDef) and node.name == "enroll")
        self.assertIn("SETUP", ast.unparse(enroll))

    def test_enrollment_waits_for_confirmation_submit_to_finish_before_unlock(self):
        tree = ast.parse(SOURCE.read_text())
        lifecycle = next(node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == "Lifecycle")
        enroll = next(node for node in lifecycle.body if isinstance(node, ast.FunctionDef) and node.name == "enroll")
        calls = [node for node in enroll.body if isinstance(node, ast.Expr) and isinstance(node.value, ast.Call)
                 and isinstance(node.value.func, ast.Attribute) and node.value.func.attr == "marker"]
        enrolled = next(i for i, stmt in enumerate(calls) if stmt.value.args and isinstance(stmt.value.args[0], ast.Constant)
                        and stmt.value.args[0].value == "LOCK_AUTH|ENROLLED")
        cleared = next(i for i, stmt in enumerate(calls[enrolled + 1:], enrolled + 1)
                       if stmt.value.args and isinstance(stmt.value.args[0], ast.Constant)
                       and stmt.value.args[0].value == "LOCK_AUTH|INPUT_CLEARED")
        self.assertLess(enrolled, cleared)
        self.assertTrue(any(kw.arg == "count" and isinstance(kw.value, ast.Constant) and kw.value.value == 2
                            for kw in calls[cleared].value.keywords))
        unlock = next(i for i, stmt in enumerate(enroll.body) if isinstance(stmt, ast.Expr) and isinstance(stmt.value, ast.Call)
                      and isinstance(stmt.value.func, ast.Attribute) and stmt.value.func.attr == "unlock")
        self.assertLess(enroll.body.index(calls[cleared]), unlock)


if __name__ == "__main__":
    unittest.main()
