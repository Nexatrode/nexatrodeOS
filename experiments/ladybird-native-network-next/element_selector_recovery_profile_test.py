import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class ElementSelectorRecoveryProfileTests(unittest.TestCase):
    def test_fixture_checks_invalid_selector_exception_and_continues(self):
        source = (ROOT / "experiments/ladybird-native-network-next/net_fixture_server.py").read_text()
        self.assertIn("element-invalid-selector", source)
        self.assertIn("element-selector-after-error", source)

    def test_focused_utm_run_requires_both_selector_recovery_checks(self):
        source = (ROOT / "experiments/ladybird-native-network-next/runtime_smoke.py").read_text()
        start = source.rindex("if os.getenv('LADYBIRD_ELEMENT_SELECTOR_TEST'):")
        end = source.index("if os.getenv('LADYBIRD_CLASS_COLLECTION_TEST'):", start)
        focused = source[start:end]
        self.assertIn("element-invalid-selector", focused)
        self.assertIn("element-selector-after-error", focused)


if __name__ == "__main__":
    unittest.main()
