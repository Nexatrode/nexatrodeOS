import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from csp_native_script_profile import native_inline_script_csp_profile


class NativeInlineScriptCSPProfileTests(unittest.TestCase):
    def test_upstream_csp_algorithm_gates_execution(self):
        source = '''auto source_text_utf8=m_script_text.to_utf8_but_should_be_ported_to_utf16();
        if(source_text_utf8.bytes_as_string_view().length()>16384){NativePage::fail("Inline script exceeds the native source limit");return;}
        auto classic=ClassicScript::create'''
        candidate = native_inline_script_csp_profile(source)
        check = "should_elements_inline_type_behavior_be_blocked_by_content_security_policy"
        self.assertLess(candidate.index(check), candidate.index("auto classic=ClassicScript::create"))
        self.assertIn("Directive::InlineType::Script", candidate)
        self.assertIn("CSP|INLINE|BLOCKED", candidate)

    def test_profile_is_idempotent_and_fails_closed_on_source_drift(self):
        with self.assertRaisesRegex(AssertionError, "marker occurred 0 times"):
            native_inline_script_csp_profile("void unrelated() {}")
        source = '''auto source_text_utf8=m_script_text.to_utf8_but_should_be_ported_to_utf16();
        if(source_text_utf8.bytes_as_string_view().length()>16384){NativePage::fail("Inline script exceeds the native source limit");return;}
        auto classic=ClassicScript::create'''
        once = native_inline_script_csp_profile(source)
        self.assertEqual(native_inline_script_csp_profile(once), once)


if __name__ == "__main__":
    unittest.main()
