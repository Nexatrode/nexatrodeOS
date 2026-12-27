import unittest
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "experiments/ladybird-native-network-next"))
from csp_mime_adapter import patch_or_accept_upstream_mime
from csp_native_parser_profile import native_headless_inline_csp_profile


class CSPFragmentIntegrationTests(unittest.TestCase):
    def test_csp_candidate_runs_allowed_fragment_insertion_fixture(self):
        source = (ROOT / "experiments/ladybird-native-network-next/csp_report_utm.py").read_text()
        self.assertIn("/csp-fragment.html", source)
        self.assertIn("fragment-inserted", source)
        self.assertIn("fragment-script-inert", source)
        self.assertIn("insertAdjacentHTML", source)

    def test_fragment_scenario_has_a_focused_disposable_utm_runner(self):
        source = (ROOT / "experiments/ladybird-native-network-next/csp_fragment_utm.py").read_text()
        self.assertIn("/csp-fragment.html", source)
        self.assertIn("fragment-script-inert", source)
        self.assertIn("clean_bundle", source)

    def test_adjacent_html_build_stages_the_tokenizer_ffi_header(self):
        source = (ROOT / "experiments/ladybird-native-network-next/cookie_js_prepare.py").read_text()
        self.assertIn("build/ladybird-native-web/generated/HTMLTokenizerRustFFI.h", source)
        self.assertIn("staged_libweb/'HTMLTokenizerRustFFI.h'", source)

    def test_subresource_mime_adapter_accepts_already_upstream_source(self):
        source = "auto mime=extract_mime_type(headers); if(!mime.has_value() || !mime->is_javascript()) fail();"
        self.assertEqual(
            patch_or_accept_upstream_mime(source, "auto mime=headers.get();", "new mime code", "mime->is_javascript()"),
            source,
        )

    def test_subresource_mime_adapter_upgrades_legacy_source(self):
        source = "auto mime=headers.get(); if(!mime.has_value() || mime.value()!=\"text/javascript\") fail();"
        patched = patch_or_accept_upstream_mime(source, "auto mime=headers.get();", "auto mime=extract_mime_type(headers);", "mime->is_javascript()")
        self.assertIn("auto mime=extract_mime_type(headers);", patched)

    def test_subresource_mime_adapter_rejects_unknown_source(self):
        with self.assertRaisesRegex(AssertionError, "unrecognized MIME source"):
            patch_or_accept_upstream_mime("auto x=1;", "auto mime=headers.get();", "new mime code", "mime->is_javascript()")

    def test_candidate_does_not_relink_mime_object_when_base_already_owns_it(self):
        source = (ROOT / "experiments/ladybird-native-network-next/cookie_js_prepare.py").read_text()
        self.assertIn("if not os.getenv('LADYBIRD_UPSTREAM_MIME_CANDIDATE')", source)
        self.assertIn("adjacent_link_objects", source)

    def test_csp_fragment_candidate_replaces_stale_parser_owner_object(self):
        source = (ROOT / "experiments/ladybird-native-network-next/cookie_js_prepare.py").read_text()
        self.assertIn("AdjacentHTMLParser", source)
        self.assertIn("DiagnosticHTMLParser.cpp", source)
        self.assertIn("build/ladybird-native-fragments/HTMLParser.o", source)

    def test_csp_candidate_uses_fragment_aware_parser_boundary(self):
        source = (ROOT / "experiments/ladybird-native-network-next/cookie_js_prepare.py").read_text()
        self.assertIn("experiments/ladybird-native-completion/bridge.cpp", source)
        self.assertIn("parser_matches = [arg for arg in link if Path(arg).name == 'ParserBoundary.o']", source)
        self.assertIn("replacements[parser_matches[0]] = str(STAGE / 'ParserBoundary.o')", source)

    def test_headless_parser_without_window_does_not_query_missing_csp_environment(self):
        source = (ROOT / "experiments/ladybird-native-completion/bridge.cpp").read_text()
        profiled = native_headless_inline_csp_profile(source)
        self.assertIn("if(document.window()&&Web::ContentSecurityPolicy::should_elements_inline_type_behavior_be_blocked_by_content_security_policy(", profiled)


if __name__ == "__main__":
    unittest.main()
