import unittest
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from csp_native_parser_profile import native_headless_inline_csp_profile


class NativeHeadlessInlineCSPProfileTests(unittest.TestCase):
    def test_upstream_csp_check_precedes_inline_compilation(self):
        source = '''void headless(Web::DOM::Document& document,Web::DOM::Element& script){
 auto source=script.text_content().value_or({}).to_utf8_but_should_be_ported_to_utf16();
 auto parsed=JS::Script::parse(source,document.realm(),"native-inline.js"sv);
}'''
        candidate = native_headless_inline_csp_profile(source)
        check = "should_elements_inline_type_behavior_be_blocked_by_content_security_policy"
        self.assertIn("#include <LibWeb/ContentSecurityPolicy/BlockingAlgorithms.h>", candidate)
        self.assertLess(candidate.index(check), candidate.index("JS::Script::parse"))
        self.assertIn("CSP|INLINE|BLOCKED", candidate)

    def test_profile_rejects_source_drift_and_is_idempotent(self):
        with self.assertRaisesRegex(AssertionError, "marker occurred 0 times"):
            native_headless_inline_csp_profile("void unrelated() {}")
        source = '''void headless(Web::DOM::Document& document,Web::DOM::Element& script){
 auto source=script.text_content().value_or({}).to_utf8_but_should_be_ported_to_utf16();
 auto parsed=JS::Script::parse(source,document.realm(),"native-inline.js"sv);
}'''
        once = native_headless_inline_csp_profile(source)
        self.assertEqual(native_headless_inline_csp_profile(once), once)

    def test_candidate_builder_enables_the_guard_only_for_csp_report_profile(self):
        from csp_native_parser_profile import native_headless_inline_csp_profile

        builder = (HERE / "cookie_js_prepare.py").read_text()
        self.assertIn("if os.getenv('LADYBIRD_CSP_REPORT_NATIVE'):", builder)
        self.assertIn("parser = native_headless_inline_csp_profile(parser)", builder)
        self.assertIn("if os.getenv('LADYBIRD_PAGE_LIMIT_DIAGNOSTICS') or os.getenv('LADYBIRD_CSP_REPORT_NATIVE'):", builder)
        self.assertIn("native_inline_script_csp_profile(native_script_source.read_text())", builder)
        self.assertIn("NativeCSPHTMLScriptElement.o", builder)
        self.assertIn("build/ladybird-native-completion/HTMLScriptElement.cpp", builder)
        self.assertIn("build/ladybird-native-completion/HTMLScriptElement.command.json", builder)
        current = Path(__file__).resolve().parents[2] / "build/ladybird-cookie-js/ParserBoundary.cpp"
        if current.is_file():
            candidate = native_headless_inline_csp_profile(current.read_text())
            self.assertLess(candidate.index("should_elements_inline_type_behavior_be_blocked_by_content_security_policy"),
                            candidate.index("JS::Script::parse"))


if __name__ == "__main__":
    unittest.main()
