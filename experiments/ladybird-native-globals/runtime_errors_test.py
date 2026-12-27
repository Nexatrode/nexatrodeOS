# SPDX-License-Identifier: BSD-2-Clause
import importlib.util
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("globals_exercise_errors", HERE / "exercise.py")
exercise = importlib.util.module_from_spec(spec)
spec.loader.exec_module(exercise)


class ExpectedScriptErrors(unittest.TestCase):
    def test_error_fixture_allows_exactly_its_two_expected_reports(self):
        trace = """NHTTPS|COMPLETE|url=https://host/globals-errors.html
SCRIPT|UNHANDLED-EXCEPTION
SCRIPT|UNHANDLED-EXCEPTION
NHTTPS|CHECK|globals-errors-done|ok=1
"""
        exercise.validate_script_errors(trace, complete=True)

    def test_prior_page_error_is_ignored_when_fixture_has_not_run_yet(self):
        trace = """SCRIPT|UNHANDLED-EXCEPTION
"""
        exercise.validate_script_errors(trace)

    def test_prior_page_errors_do_not_pollute_fixture_validation(self):
        trace = """SITE|SCRIPT-ERROR|syntax
NHTTPS|COMPLETE|url=https://host/globals-errors.html
SITE|SCRIPT-ERROR|syntax
SITE|SCRIPT-ERROR|exception
NHTTPS|CHECK|globals-errors-done|ok=1
NHTTPS|PAGE|url=https://host/globals-errors.html
"""
        exercise.validate_script_errors(trace, complete=True)

    def test_additional_unhandled_error_is_rejected(self):
        trace = """NHTTPS|COMPLETE|url=https://host/globals-errors.html
SCRIPT|UNHANDLED-EXCEPTION
SCRIPT|UNHANDLED-EXCEPTION
SCRIPT|UNHANDLED-EXCEPTION
NHTTPS|CHECK|globals-errors-done|ok=1
"""
        with self.assertRaises(AssertionError):
            exercise.validate_script_errors(trace, complete=True)

    def test_classic_script_reports_cover_syntax_and_runtime_errors(self):
        trace = """NHTTPS|COMPLETE|url=https://host/globals-errors.html
SITE|SCRIPT-ERROR|syntax
SITE|SCRIPT-ERROR|exception
NHTTPS|CHECK|globals-errors-done|ok=1
"""
        exercise.validate_script_errors(trace, complete=True)

    def test_mixed_error_reporting_paths_are_rejected(self):
        trace = """NHTTPS|COMPLETE|url=https://host/globals-errors.html
SCRIPT|UNHANDLED-EXCEPTION
SITE|SCRIPT-ERROR|syntax
NHTTPS|CHECK|globals-errors-done|ok=1
"""
        with self.assertRaises(AssertionError):
            exercise.validate_script_errors(trace, complete=True)

    def test_unrelated_later_page_errors_do_not_pollute_fixture_scoped_reports(self):
        trace = """SITE|SCRIPT-ERROR|syntax
NHTTPS|COMPLETE|url=https://host/globals-errors.html
SITE|SCRIPT-ERROR|syntax
SITE|SCRIPT-ERROR|exception
NHTTPS|CHECK|globals-errors-done|ok=1
NHTTPS|PAGE|url=https://host/globals-errors.html
"""
        exercise.validate_script_errors(trace, complete=True)


if __name__ == "__main__":
    unittest.main()
