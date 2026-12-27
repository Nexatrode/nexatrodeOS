import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from csp_native_external_script_profile import native_external_script_csp_profile


class NativeExternalScriptCSPProfileTests(unittest.TestCase):
    def test_upstream_request_policy_check_precedes_network_dispatch(self):
        source = '''void fetch(HTML::HTMLScriptElement& el,URL::URL url,GC::Ref<Completion> done){
 VERIFY(active(el.document()));auto session=GC::Ref{*current};auto epoch=session->epoch;
 if(outstanding==16 || ResourceLoader::the().pending_loads()>=32){return;}
 ++outstanding;
 NativeLinks::fetch_with_cors(el.document(),move(url),callback,true,false,false);
}'''
        candidate = native_external_script_csp_profile(source)
        check = "should_request_be_blocked_by_content_security_policy"
        self.assertIn("report_content_security_policy_violations_for_request", candidate)
        self.assertLess(candidate.index(check), candidate.index("++outstanding"))
        self.assertLess(candidate.index(check), candidate.index("NativeLinks::fetch_with_cors"))
        self.assertIn("CSP|REQUEST|SCRIPT|BLOCKED", candidate)

    def test_profile_is_idempotent_and_fails_closed_on_source_drift(self):
        with self.assertRaisesRegex(AssertionError, "marker occurred 0 times"):
            native_external_script_csp_profile("void unrelated() {}")
        source = '''void fetch(HTML::HTMLScriptElement& el,URL::URL url,GC::Ref<Completion> done){
 VERIFY(active(el.document()));auto session=GC::Ref{*current};auto epoch=session->epoch;
 if(outstanding==16 || ResourceLoader::the().pending_loads()>=32){return;}
 ++outstanding;
 NativeLinks::fetch_with_cors(el.document(),move(url),callback,true,false,false);
}'''
        once = native_external_script_csp_profile(source)
        self.assertEqual(native_external_script_csp_profile(once), once)

    def test_candidate_builder_applies_the_request_guard_to_the_live_loader(self):
        builder = (HERE / "cookie_js_prepare.py").read_text()
        self.assertIn("native_external_script_csp_profile(scripts)", builder)
        self.assertIn("native CSP script request checks require the native subresource loader", builder)


if __name__ == "__main__":
    unittest.main()
