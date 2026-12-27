import unittest
from pathlib import Path

from csp_report_profile import broker_report_profile, https_report_profile
from csp_worker_profile import prepare_worker


ROOT = Path(__file__).resolve().parents[2]


class CSPReportBrokerProfileTests(unittest.TestCase):
    def test_request_layout_and_report_post_are_added_without_changing_get(self):
        source = (ROOT / "build/ladybird-cookie-js/HTTPS.cpp").read_text()
        candidate = https_report_profile(source)

        self.assertIn("uintptr_t https_request,https_response,https_upload", candidate)
        self.assertIn("unsigned cookie_length;char cookie[1000];};", candidate)
        self.assertIn("r->cookie_length=job->request_body.size()", candidate)
        self.assertIn("job->csp_report?3:command", candidate)
        self.assertIn("unsigned post_csp_report(URL::URL", candidate)
        worker = (ROOT / "experiments/ladybird-native-network-next/https-worker/src/main.rs").read_text()
        worker_candidate = prepare_worker(worker)
        self.assertIn("job.url.csp_report_request(body)", worker_candidate)
        self.assertIn("cookie: [u8; 1000]", worker_candidate)
        self.assertNotIn("body_length: u32", worker_candidate)
        self.assertIn("if(job->csp_report&&HTTPSPolicy::redirect(r->status))", candidate)
        self.assertIn("memset(reinterpret_cast<void*>(https_upload),0,16384)", candidate)
        self.assertIn("unsigned fetch(URL::URL url,size_t cap,GC::Ref<Completion> callback)", candidate)

        broker = (ROOT / "build/ladybird-cookie-js/broker.h").read_text()
        self.assertIn("post_csp_report(URL::URL,ReadonlyBytes,GC::Ref<Completion>)", broker_report_profile(broker))

    def test_profile_fails_closed_if_upstream_broker_shape_changes(self):
        with self.assertRaisesRegex(AssertionError, "broker request marker"):
            https_report_profile("void unrelated() {}")

    def test_navigation_installs_upstream_response_csp_before_parser(self):
        profile_path = ROOT / "experiments/ladybird-native-network-next/csp_response_policy_profile.py"
        self.assertTrue(profile_path.is_file(), "response-policy integration profile is missing")
        from csp_response_policy_profile import install_response_policy_profile

        source = (ROOT / "build/ladybird-tokenizer-candidate/painter.cpp").read_text()
        marker = "  auto leaving=scroll_y;auto encoded=final.serialize().to_byte_string();"
        self.assertEqual(source.count(marker), 1)
        source = source.replace(marker, "  NativeWeb::cookie_store_response(final,headers);\n" + marker)
        candidate = install_response_policy_profile(source)

        self.assertIn("Web::Fetch::Infrastructure::Response::create(active_document->realm().vm())", candidate)
        self.assertIn("response->url_list().append(final)", candidate)
        self.assertIn("response->set_header_list(HTTP::HeaderList::create(headers.headers()))", candidate)
        self.assertIn("Web::ContentSecurityPolicy::Policy::parse_a_responses_content_security_policies", candidate)
        self.assertIn("response_csp_list=move(response_csp_list)", candidate)
        self.assertIn("doc.policy_container()->csp_list=response_csp_list", candidate)
        self.assertLess(candidate.index("doc.policy_container()->csp_list=response_csp_list"),
                        candidate.index("finish_navigation(encoded.characters()"))


if __name__ == "__main__":
    unittest.main()
