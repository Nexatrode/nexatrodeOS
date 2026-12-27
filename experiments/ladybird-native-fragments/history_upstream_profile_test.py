from pathlib import Path
import tempfile
import unittest

from history_profile import emit

ROOT = Path(__file__).resolve().parents[2]
UPSTREAM = ROOT / "build/ladybird-native-sites/source/Libraries/LibWeb/HTML/History.cpp"


class UpstreamHistoryProfileTest(unittest.TestCase):
    def test_profile_routes_history_api_to_bounded_native_navigation(self):
        with tempfile.TemporaryDirectory() as directory:
            generated = emit(UPSTREAM, Path(directory))

        self.assertIn("NativeFragments::history_go(document, delta)", generated)
        self.assertIn("NativeFragments::history_push_replace(document, new_url", generated)
        self.assertIn("NativeFragments::history_state(realm())", generated)
        self.assertIn("NativeFragments::history_auto_scroll_restoration()", generated)
        self.assertNotIn("traverse_the_history_by_delta(delta, document)", generated)


if __name__ == "__main__":
    unittest.main()
