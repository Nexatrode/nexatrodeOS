import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


class NativeMetaCSPProfileTests(unittest.TestCase):
    def test_candidate_links_upstream_meta_element_and_its_binding(self):
        builder = (HERE / "cookie_js_prepare.py").read_text()
        self.assertIn("import re", builder)
        self.assertIn("CSPReportMetaBinding", builder)
        self.assertIn("meta_element_csp_adapter.cpp", builder)
        self.assertIn("generated/'LibWeb/Bindings/HTMLMetaElement.cpp'", builder)
        self.assertIn("CSPReportElementFactory", builder)
        self.assertIn("CSPReportCustomElementNames", builder)
        self.assertIn("CSPReportCustomElementInvalidator", builder)
        self.assertIn('local=="meta"sv', builder)
        self.assertIn("('CSPReportMetaAdapter','CSPReportMetaBinding','CSPReportMetaIntrinsic','CSPReportCustomElementNames','CSPReportCustomElementInvalidator')", builder)
        self.assertIn("os.getenv('LADYBIRD_LABEL_CANDIDATE') and (STAGE/'LabelElementFactory.cpp').exists()", builder)

    def test_upstream_meta_element_enforces_meta_policy_in_document_head(self):
        source = (ROOT / "build/ladybird-native-sites/source/Libraries/LibWeb/HTML/HTMLMetaElement.cpp").read_text()
        self.assertIn("HttpEquivAttributeState::ContentSecurityPolicy", source)
        self.assertIn("Policy::parse_a_serialized_csp", source)
        self.assertIn("policy_list->enforce_policy(policy)", source)

    def test_disposable_fixture_contains_a_meta_csp_resource_case(self):
        fixture = (HERE / "csp_report_utm.py").read_text()
        self.assertIn("/csp-meta-resources.html", fixture)
        self.assertIn('http-equiv="Content-Security-Policy"', fixture)
        self.assertIn("csp-meta-style-error", fixture)
        self.assertIn("csp-meta-image-error", fixture)

    def test_disposable_fixture_checks_policy_added_by_dom_insertion(self):
        fixture = (HERE / "csp_report_utm.py").read_text()
        self.assertIn("/csp-meta-dynamic.html", fixture)
        self.assertIn("m.setAttribute('http-equiv'", fixture)
        self.assertIn("m.content=", fixture)
        self.assertIn("document.getElementById('meta-head').appendChild(m)", fixture)
        self.assertIn("csp-dynamic-meta-image-error", fixture)

    def test_runtime_meta_adapter_scopes_to_upstream_csp_insertion_algorithm(self):
        builder = (HERE / "cookie_js_prepare.py").read_text()
        adapter = (HERE / "meta_element_csp_adapter.cpp").read_text() if (HERE / "meta_element_csp_adapter.cpp").exists() else ""
        self.assertIn("parse_a_serialized_csp", adapter)
        self.assertIn("policy_list->enforce_policy(policy)", adapter)
        self.assertIn("CSPReportMetaAdapter", builder)
        self.assertNotIn("CSPReportMetaElement", builder)


if __name__ == "__main__":
    unittest.main()
