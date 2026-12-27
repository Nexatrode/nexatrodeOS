import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


class URLSearchParamsProfileTest(unittest.TestCase):
    def test_candidate_links_upstream_domurl_implementation_bindings_and_global(self):
        build = (ROOT / "experiments/ladybird-native-sites/build.py").read_text()
        candidate = (ROOT / "experiments/ladybird-native-network-next/build_tokenizer_candidate.py").read_text()
        runtime = (ROOT / "experiments/ladybird-native-network-next/runtime_smoke.py").read_text()
        fixture = (ROOT / "experiments/ladybird-native-network-next/net_fixture_server.py").read_text()
        self.assertIn("URLSearchParams.cpp", build)
        self.assertIn("URLSearchParamsIterator.cpp", build)
        self.assertIn("('URLSearchParams',)", build)
        self.assertIn("URLSearchParamsPrototype", candidate)
        self.assertIn('"URLSearchParams"_utf16_fly_string', candidate)
        self.assertIn("LADYBIRD_URL_SEARCH_PARAMS_TEST", runtime)
        self.assertIn("/url-search-params.html", fixture)


if __name__ == "__main__":
    unittest.main()
