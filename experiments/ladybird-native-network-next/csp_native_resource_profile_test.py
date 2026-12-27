import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from csp_native_external_script_profile import (
    native_image_csp_profile,
    native_stylesheet_csp_profile,
)


class NativeResourceCSPProfileTests(unittest.TestCase):
    def test_stylesheet_request_is_checked_before_resource_dispatch(self):
        source = '''void fetch_with_cors(Web::DOM::Document& doc,URL::URL url,GC::Ref<Completion> done,bool script_request,bool cors,bool credentialed){
 if(!script_request && outstanding>=16)return;
 if(!script_request)++outstanding;
 Web::ResourceLoader::the().load(request,headers,body,error,complete);
}'''
        candidate = native_stylesheet_csp_profile(source)
        check = "should_request_be_blocked_by_content_security_policy"
        self.assertLess(candidate.index(check), candidate.index("Web::ResourceLoader::the().load"))
        self.assertLess(candidate.index(check), candidate.index("if(!script_request && outstanding"))
        self.assertIn("Destination::Style", candidate)
        self.assertIn("CSP|REQUEST|STYLE|BLOCKED", candidate)

    def test_image_request_is_checked_before_resource_dispatch(self):
        source = '''void SharedResourceRequest::native_fetch(JS::Realm& realm){
 if(m_state!=State::New)return;
 m_state=State::Fetching;
 ResourceLoader::the().load(request,headers,body,error,complete);
}'''
        candidate = native_image_csp_profile(source)
        check = "should_request_be_blocked_by_content_security_policy"
        self.assertLess(candidate.index(check), candidate.index("ResourceLoader::the().load"))
        self.assertIn("Destination::Image", candidate)
        self.assertIn("handle_failed_fetch()", candidate)
        self.assertIn("CSP|REQUEST|IMAGE|BLOCKED", candidate)
        self.assertIn("m_native_cors_mode?", (HERE / "csp_native_external_script_profile.py").read_text())

    def test_candidate_builds_and_links_both_resource_guards(self):
        builder = (HERE / "cookie_js_prepare.py").read_text()
        self.assertEqual(builder.count("native_stylesheet_csp_profile"), 2)
        self.assertEqual(builder.count("native_image_csp_profile"), 2)
        self.assertEqual(builder.count("CSPReportLinkTransport"), 4)

    def test_native_image_requests_preserve_cors_mode_in_shared_cache(self):
        image_profile = (HERE.parent / "ladybird-native-images" / "images_profile.py").read_text()
        loader_profile = (HERE / "resource_metadata_profile.py").read_text()
        self.assertIn("m_cors_setting", image_profile)
        self.assertIn("set_current_url(document().realm(), *url_string,m_cors_setting)", image_profile)
        self.assertIn("native_request_mode_matches(cors,credentialed)", image_profile)
        self.assertIn("SharedResourceRequest::get_or_create(realm,m_page,*parsed,cors_setting!=CORSSettingAttribute::NoCORS", image_profile)
        self.assertIn("s=patch(s,'void ImageRequest::set_current_url('", image_profile)
        self.assertIn("m_cors_setting=updated;update_the_image_data(true)", image_profile)
        self.assertIn("Destination::Script||*request.destination()==Fetch::Infrastructure::Request::Destination::Image", loader_profile)
        self.assertIn("bool allowed_kind=request.destination().has_value()", (HERE / "cookie_js_prepare.py").read_text())
        self.assertIn("Destination::Image", (HERE / "cookie_js_prepare.py").read_text())
        self.assertIn("if(m_native_cors_mode){req.set_request_mode", (HERE / "cookie_js_prepare.py").read_text())
        self.assertIn("CORSSettingAttribute", (HERE.parent / "ladybird-native-images" / "build.py").read_text())

    def test_cross_origin_no_cors_image_uses_opaque_image_load_semantics(self):
        fixture = (HERE / "net_fixture_server.py").read_text()
        smoke = (HERE / "runtime_smoke.py").read_text()
        self.assertIn("id==='allow'||id==='plain'", fixture)
        self.assertIn("('plain',1)", smoke)
        self.assertIn("sum(r['origin'] is None for r in allow_rows)==1", smoke)

    def test_cross_origin_image_redirect_checks_each_hop(self):
        fixture = (HERE / "net_fixture_server.py").read_text()
        smoke = (HERE / "runtime_smoke.py").read_text()
        self.assertIn("/cors-image-redirect-allow.png", fixture)
        self.assertIn("/cors-image-redirect-deny.png", fixture)
        self.assertIn("/cors-image-redirected-deny.png", fixture)
        self.assertIn("cors-image-redirect-allowed", smoke)
        self.assertIn("NHTTPS\\|CORS-REDIRECT-DENIED", smoke)



if __name__ == "__main__":
    unittest.main()
