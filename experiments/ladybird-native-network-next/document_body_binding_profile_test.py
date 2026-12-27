import unittest
import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


class DocumentBodyBindingProfileTest(unittest.TestCase):
    def test_native_fragment_adapter_uses_bounded_upstream_rust_tree_builder(self):
        fragment_api_path = ROOT / "experiments/ladybird-native-sites/native_html_fragment.h"
        self.assertTrue(fragment_api_path.is_file())
        fragment_api = fragment_api_path.read_text()
        build = (ROOT / "experiments/ladybird-native-sites/build.py").read_text()
        fragment = (ROOT / "experiments/ladybird-native-sites/parser_bridge.cpp").read_text()
        element = (ROOT / "experiments/ladybird-native-sites/element.cpp").read_text()
        self.assertIn("parse_fragment", fragment_api)
        self.assertNotIn("adapt_inner_html", build)
        self.assertIn("parse_fragment(DOM::Element&", fragment)
        self.assertIn("rust_html_parser_begin_fragment", fragment)
        self.assertIn("rust_html_parser_run_document", fragment)
        self.assertIn("PageLimits::admit", fragment)
        self.assertIn("NativeHTML::parse_fragment", element)

    def test_sites_fragment_adapter_reuses_the_bounded_rust_tree_builder(self):
        bridge = (ROOT / "experiments/ladybird-native-sites/parser_bridge.cpp").read_text()
        fragment_api_path = ROOT / "experiments/ladybird-native-sites/native_html_fragment.h"
        self.assertTrue(fragment_api_path.is_file())
        fragment_api = fragment_api_path.read_text()
        self.assertIn("parse_fragment", fragment_api)
        self.assertIn("rust_html_parser_begin_fragment", bridge)
        self.assertIn("rust_html_parser_run_document", bridge)
        self.assertIn("PageLimits::admit", bridge)
        self.assertIn("RustFfiHtmlParserRunResult::Ok", bridge)

    def test_attribute_binding_header_adaptation_is_repeatable(self):
        helper_path = ROOT / "experiments/ladybird-native-sites/attribute_bindings.py"
        spec = importlib.util.spec_from_file_location("attribute_bindings", helper_path)
        helper = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(helper)
        header = "private:\n\n\n};"
        once = helper._declare(header, ("value_getter", "value_setter"))
        self.assertEqual(helper._declare(once, ("value_getter", "value_setter")), once)

    def test_candidate_adds_missing_upstream_document_body_binding(self):
        build = (ROOT / "experiments/ladybird-native-sites/build.py").read_text()
        runtime = (ROOT / "experiments/ladybird-native-network-next/runtime_smoke.py").read_text()
        fixture = (ROOT / "experiments/ladybird-native-network-next/net_fixture_server.py").read_text()
        self.assertIn("LADYBIRD_URL_SEARCH_PARAMS_CANDIDATE", build)
        self.assertIn("DocumentBodyBinding.cpp", build)
        self.assertIn("document_body_getter", build)
        self.assertIn("document_body_setter", build)
        self.assertIn("impl->set_body", build)
        self.assertIn("if name=='binding_Document':", build)
        self.assertNotIn("if name=='binding_Document' and os.getenv('LADYBIRD_URL_SEARCH_PARAMS_CANDIDATE'):", build)
        self.assertIn("build/ladybird-native-network-next/generated/LibWeb/Bindings/Document.cpp", build)
        self.assertIn("LADYBIRD_ELEMENT_GLOBAL_TEST", runtime)
        self.assertIn("body-property-present", fixture)
        self.assertIn("body-instanceof-element", fixture)
        self.assertIn("getElementsByTagName", fixture)
        self.assertIn("query-selector-identity", fixture)
        self.assertIn("query-selector-all-count", fixture)
        self.assertIn("query-selector-all-instanceof", fixture)
        self.assertIn("document-body-setter", fixture)
        self.assertIn("LADYBIRD_DOCUMENT_BODY_SETTER_TEST", runtime)
        self.assertIn("document-body-setter", runtime)

    def test_native_sites_default_guest_has_a_focused_body_setter_runtime_check(self):
        exercise = (ROOT / "experiments/ladybird-native-sites/exercise.py").read_text()
        fixture = (ROOT / "experiments/ladybird-native-sites/fixture_server.py").read_text()
        runtime = (ROOT / "experiments/ladybird-native-network-next/runtime_smoke.py").read_text()
        self.assertIn("LADYBIRD_SITE_BODY_SETTER_ONLY", exercise)
        self.assertIn("document-body-setter", exercise)
        self.assertIn("/document-body-setter.html", fixture)
        self.assertIn("query-selector-identity", runtime)
        self.assertIn("query-selector-all-count", runtime)
        self.assertIn("query-selector-all-instanceof", runtime)

    def test_default_native_sites_exposes_upstream_url_search_params(self):
        build = (ROOT / "experiments/ladybird-native-sites/build.py").read_text()
        exercise = (ROOT / "experiments/ladybird-native-sites/exercise.py").read_text()
        fixture = (ROOT / "experiments/ladybird-native-sites/fixture_server.py").read_text()
        self.assertIn("URLSearchParamsImplementation", build)
        self.assertIn("URLSearchParamsIteratorImplementation", build)
        self.assertIn("binding_URLSearchParams", build)
        self.assertIn("NativeScripts.cpp", build)
        self.assertIn('"URLSearchParams"_utf16_fly_string', build)
        self.assertIn("LADYBIRD_SITE_URL_SEARCH_PARAMS_ONLY", exercise)
        self.assertIn("/url-search-params.html", fixture)
        self.assertIn("hello+world", fixture)
        self.assertIn("params.getAll('a')", fixture)

    def test_default_native_sites_exposes_upstream_live_document_tag_collection(self):
        build = (ROOT / "experiments/ladybird-native-sites/build.py").read_text()
        exercise = (ROOT / "experiments/ladybird-native-sites/exercise.py").read_text()
        fixture = (ROOT / "experiments/ladybird-native-sites/fixture_server.py").read_text()
        self.assertIn("get_elements_by_tag_name", build)
        self.assertIn("HTMLCollectionImplementation", build)
        self.assertIn("binding_HTMLCollection", build)
        self.assertIn("LADYBIRD_SITE_DOCUMENT_COLLECTION_ONLY", exercise)
        self.assertIn("/document-collection.html", fixture)
        self.assertIn("collection instanceof HTMLCollection", fixture)
        self.assertIn("collection.length===3", fixture)
        self.assertIn("document.getElementsByClassName('group')", fixture)
        self.assertIn("classRemoved=classes.length===1", fixture)

    def test_default_native_sites_exposes_upstream_live_document_name_list(self):
        build = (ROOT / "experiments/ladybird-native-sites/build.py").read_text()
        exercise = (ROOT / "experiments/ladybird-native-sites/exercise.py").read_text()
        fixture = (ROOT / "experiments/ladybird-native-sites/fixture_server.py").read_text()
        self.assertIn("get_elements_by_name", build)
        self.assertIn("NodeListPrototype", build)
        self.assertIn("LADYBIRD_SITE_DOCUMENT_NAME_LIST_ONLY", exercise)
        self.assertIn("/document-name-list.html", fixture)
        self.assertIn("collection instanceof NodeList", fixture)
        self.assertIn("collection.length===2", fixture)

    def test_default_profile_bridges_upstream_document_factories(self):
        build = (ROOT / "experiments/ladybird-native-sites/build.py").read_text()
        for name in (
            "createDocumentFragment",
            "createComment",
            "createAttribute",
            "createAttributeNS",
            "createElementNS",
            "getElementsByTagNameNS",
        ):
            self.assertIn(f'"{name}"_utf16_fly_string', build)

    def test_document_factories_fixture_is_runnable_in_isolation(self):
        exercise = (ROOT / "experiments/ladybird-native-sites/exercise.py").read_text()
        fixture = (ROOT / "experiments/ladybird-native-sites/fixture_server.py").read_text()
        self.assertIn("LADYBIRD_SITE_DOCUMENT_FACTORIES_ONLY", exercise)
        self.assertIn("/document-factories.html", fixture)

    def test_default_element_binding_exposes_upstream_namespace_metadata(self):
        build = (ROOT / "experiments/ladybird-native-sites/build.py").read_text()
        fixture = (ROOT / "experiments/ladybird-native-sites/fixture_server.py").read_text()
        self.assertIn('"namespaceURI"_utf16_fly_string', build)
        self.assertIn('"prefix"_utf16_fly_string', build)
        self.assertIn('"localName"_utf16_fly_string', build)
        self.assertIn("namespaceMetadata=!!svg&&svg.namespaceURI", fixture)

    def test_default_element_binding_exposes_upstream_attribute_reflection(self):
        build = (ROOT / "experiments/ladybird-native-sites/build.py").read_text()
        fixture = (ROOT / "experiments/ladybird-native-sites/fixture_server.py").read_text()
        for name in (
            "getAttributeNames",
            "hasAttributes",
            "hasAttribute",
            "getAttributeNS",
            "hasAttributeNS",
            "removeAttributeNS",
            "toggleAttribute",
        ):
            self.assertIn(f'"{name}"_utf16_fly_string', build)
        self.assertIn("element-attribute-reflection", fixture)

    def test_default_element_binding_exposes_upstream_live_collections(self):
        build = (ROOT / "experiments/ladybird-native-sites/build.py").read_text()
        fixture = (ROOT / "experiments/ladybird-native-sites/fixture_server.py").read_text()
        for name in ("get_elements_by_tag_name", "get_elements_by_class_name", "get_elements_by_tag_name_ns"):
            self.assertIn(f"ElementPrototype::{name}", build)
        self.assertIn("element-live-collections", fixture)

    def test_default_profile_links_upstream_attributes_and_named_node_map(self):
        build = (ROOT / "experiments/ladybird-native-sites/build.py").read_text()
        adapters = (ROOT / "experiments/ladybird-native-sites/attribute_bindings.py").read_text()
        fixture = (ROOT / "experiments/ladybird-native-sites/fixture_server.py").read_text()
        self.assertIn("AttrBinding.cpp", build)
        self.assertIn("NamedNodeMapBinding.cpp", build)
        self.assertIn("attributes_getter", build)
        self.assertIn("NamedNodeMapPrototype::set_named_item_ns", adapters)
        self.assertIn("document-attribute-attachment", fixture)
        self.assertIn("map[0]===detached", fixture)
        self.assertIn("map['data-live']===detached", fixture)

    def test_default_profile_exercises_upstream_node_is_connected(self):
        link = (ROOT / "build/ladybird-native-sites/link-command.json").read_text()
        binding = (ROOT / "build/ladybird-native-sites/generated/LibWeb/Bindings/Node.cpp").read_text()
        exercise = (ROOT / "experiments/ladybird-native-sites/exercise.py").read_text()
        fixture = (ROOT / "experiments/ladybird-native-sites/fixture_server.py").read_text()
        self.assertIn("generated_LibWeb_Bindings_Node.cpp.o", link)
        self.assertIn("is_connected_getter", binding)
        self.assertIn('"isConnected"_utf16_fly_string', binding)
        self.assertIn("LADYBIRD_SITE_NODE_CONNECTED_ONLY", exercise)
        self.assertIn("node-is-connected", fixture)

if __name__ == "__main__":
    unittest.main()
