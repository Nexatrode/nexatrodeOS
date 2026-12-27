import pathlib
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[2]


class ParserOwnerProfileTests(unittest.TestCase):
    def test_live_requires_the_exact_registered_parser_session(self):
        source = (ROOT / "experiments/ladybird-native-completion/bridge.cpp").read_text()
        self.assertIn("auto owner=find(parser.document())", source)
        live = source.split("bool live(Web::HTML::HTMLParser& parser){", 1)[1].split("}", 1)[0]
        self.assertIn("if(parser.is_parsing_fragment()&&!owner)return true;", live)
        self.assertIn("owner", live)
        self.assertIn("!owner->terminal", live)
        self.assertIn("owner->parser.ptr()==&parser", live)

    def test_stale_parser_resume_is_retired_before_scope_construction(self):
        source = (ROOT / "experiments/ladybird-native-blocking-scripts/profile.py").read_text()
        self.assertIn("NativeParser::retire_stale(*this);", source)
        self.assertIn("if(!NativeParser::live(*this)){NativeParser::retire_stale(*this);", source)
        for stage in ("ladybird-native-blocking-scripts", "ladybird-native-completion"):
            header = (ROOT / "experiments" / stage / "parser_host.h").read_text()
            bridge = (ROOT / "experiments" / stage / "bridge.cpp").read_text()
            self.assertIn("void retire_stale(Web::HTML::HTMLParser&);", header)
            self.assertIn("void retire_stale(Web::HTML::HTMLParser& parser)", bridge)


    def test_fragment_parser_scope_is_temporary_and_owned_separately_from_navigation(self):
        bridge = (ROOT / "experiments/ladybird-native-completion/bridge.cpp").read_text()
        profile = (ROOT / "experiments/ladybird-native-completion/completion_profile.py").read_text()
        self.assertIn("parser.is_parsing_fragment()", bridge)
        self.assertIn("m_temporary_owner", bridge)
        self.assertIn("remove(*static_cast<State*>(current))", bridge)
        self.assertIn("is_parsing_fragment() const", profile)
        self.assertIn("n>PageLimits::bytes-state().bytes", bridge)
        self.assertIn("html.length()>PageLimits::bytes", bridge)
        parser_profile = (ROOT / "experiments/ladybird-native-blocking-scripts/profile.py").read_text()
        self.assertIn("if(!m_parsing_fragment&&!NativeParser::live(*this))", parser_profile)
        self.assertIn("NativeParser::Scope native_scope{*this};\n    if(!NativeParser::live(*this))", parser_profile)

    def test_public_external_script_regression_waits_for_parser_eof(self):
        source = (ROOT / "experiments/ladybird-native-network-next/runtime_smoke.py").read_text()
        self.assertIn("COMPLETE\\|PARSER-EOF\\|attached=1", source)
        self.assertIn("external-script parser resume to EOF", source)

    def test_focused_malformed_integrity_fixture_covers_scripts_and_stylesheets(self):
        source = (ROOT / "experiments/ladybird-native-network-next/net_fixture_server.py").read_text()
        fixture = source.split("content['/sri-malformed.html']", 1)[1].split("\n", 1)[0]
        self.assertIn("integrity='?'", fixture)
        self.assertIn("integrity='sha256-incorrect ?'", fixture)
        self.assertIn("sri-good.css", fixture)
        self.assertIn("sri-bad.css", fixture)
        runtime = (ROOT / "experiments/ladybird-native-network-next/runtime_smoke.py").read_text()
        focused = runtime.split("     if os.getenv('LADYBIRD_SRI_ONLY_TEST'):", 1)[1].split("     start=d.address('/index.html')", 1)[0]
        self.assertIn("d.address('/sri-malformed.html')", focused)
        self.assertIn("NHTTPS\\|CHECK\\|sri-malformed\\|ok=1", focused)

    def test_network_candidate_uses_matching_native_page_limits_header(self):
        source = (ROOT / "experiments/ladybird-native-network-next/cookie_js_prepare.py").read_text()
        self.assertIn("shutil.copyfile(BASE / 'page_limits.h', STAGE / 'page_limits.h')", source)

    def test_stylesheet_sri_build_requires_the_matching_response_cap(self):
        source = (ROOT / "experiments/ladybird-native-network-next/cookie_js_prepare.py").read_text()
        self.assertIn("if os.getenv('LADYBIRD_STYLE_SRI_CANDIDATE')", source)
        self.assertIn("assert os.getenv('LADYBIRD_LARGE_CSS_CANDIDATE')", source)

    def test_composer_replaces_objects_using_the_current_link_manifest(self):
        source = (ROOT / "experiments/ladybird-native-network-next/cookie_js_prepare.py").read_text()
        self.assertIn("Path(arg).name == original + '.o'", source)
        self.assertIn("replacements[matches[0]] = str(STAGE / (name + '.o'))", source)


if __name__ == "__main__":
    unittest.main()
