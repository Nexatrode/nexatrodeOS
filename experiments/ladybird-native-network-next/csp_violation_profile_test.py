import unittest
from pathlib import Path

from csp_violation_profile import native_csp_report_profile


ROOT = Path(__file__).resolve().parents[2]


class CSPViolationProfileTests(unittest.TestCase):
    def test_replaces_only_fetch_transport_and_preserves_event_and_report_json(self):
        source = (ROOT / "build/ladybird-native-web/port/Libraries/LibWeb/ContentSecurityPolicy/Violation.cpp").read_text()
        result = native_csp_report_profile(source)
        self.assertIn("event_target.dispatch_event(event);", result)
        self.assertIn("Infra::serialize_an_infra_value_to_json_bytes(realm, move(csp_report))", result)
        self.assertIn("NativeHTTPS::post_csp_report(endpoint.release_value(), report.bytes()", result)
        self.assertNotIn("Fetch::Fetching::fetch(realm, request", result)
        self.assertIn("report-to", result)
        self.assertIn('printf("CSP|VIOLATION|entered', result)
        self.assertIn('printf("CSP|VIOLATION|task-ran', result)

    def test_fails_closed_if_upstream_fetch_report_block_changes(self):
        with self.assertRaisesRegex(AssertionError, "CSP report transport marker"):
            native_csp_report_profile("void changed_upstream() {}")


if __name__ == "__main__":
    unittest.main()
