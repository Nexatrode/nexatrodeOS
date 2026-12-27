import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


class LargeCssProfileTest(unittest.TestCase):
    def test_focused_large_stylesheet_runtime_path_skips_unrelated_stress_cases(self):
        source = (ROOT / "experiments/ladybird-native-network-next/runtime_smoke.py").read_text()
        self.assertIn("LADYBIRD_LARGE_CSS_ONLY_TEST", source)
        focused = source.split("     if os.getenv('LADYBIRD_LARGE_CSS_ONLY_TEST'):", 1)[1].split("     if os.getenv('LADYBIRD_QUERY_SELECTOR_TEST'):", 1)[0]
        self.assertIn("/large-css.html", focused)
        self.assertIn("/too-large-css.html", focused)
        self.assertIn("too-large-style.css\\|ok=0", focused)
        self.assertIn("result['passed']=True;raise _FocusedSmokeComplete()", focused)

    def test_focused_test_requires_large_css_candidate(self):
        source = (ROOT / "experiments/ladybird-native-network-next/runtime_smoke.py").read_text()
        self.assertIn("LADYBIRD_LARGE_CSS_ONLY_TEST", source)
        self.assertIn("assert os.getenv('LADYBIRD_LARGE_CSS_CANDIDATE')", source)

    def test_large_script_candidate_has_controlled_under_and_over_limit_fixtures(self):
        builder = (ROOT / "experiments/ladybird-native-network-next/build_tokenizer_candidate.py").read_text()
        fixtures = (ROOT / "experiments/ladybird-native-network-next/net_fixture_server.py").read_text()
        runtime = (ROOT / "experiments/ladybird-native-network-next/runtime_smoke.py").read_text()
        scripts = (ROOT / "experiments/ladybird-native-images/scripts.cpp").read_text()
        self.assertIn("LADYBIRD_LARGE_SCRIPT_CANDIDATE", builder)
        self.assertIn("LADYBIRD_LARGE_SCRIPT_ONLY_TEST", runtime)
        self.assertIn("/large-script.html", fixtures)
        self.assertIn("/too-large-script.html", fixtures)
        self.assertIn("script_cap=65536", builder)
        self.assertIn("bytes.size()>16384", scripts)
        self.assertIn("bytes.size()>65536", builder)
        focused = runtime.split("     if os.getenv('LADYBIRD_LARGE_SCRIPT_ONLY_TEST'):", 1)[1].split("     if os.getenv('LADYBIRD_QUERY_SELECTOR_TEST'):", 1)[0]
        self.assertIn("too-large-script.js\\|ok=0", focused)
        self.assertIn("large-script.js\\|ok=1", focused)


if __name__ == "__main__":
    unittest.main()
