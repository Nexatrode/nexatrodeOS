import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class InlineCSPProfileTests(unittest.TestCase):
    def test_unlinked_csp_check_is_not_in_minimal_inline_script_profile(self):
        source = (ROOT / "experiments/ladybird-native-inline-scripts/profile.py").read_text()
        check = "should_elements_inline_type_behavior_be_blocked_by_content_security_policy"
        self.assertNotIn(check, source)

    def test_csp_report_candidate_keeps_upstream_violation_path(self):
        source = (ROOT / "experiments/ladybird-native-network-next/csp_violation_profile.py").read_text()
        self.assertIn("obtain_the_deprecated_serialization(realm)", source)
        self.assertIn("post_csp_report", source)


if __name__ == "__main__":
    unittest.main()
