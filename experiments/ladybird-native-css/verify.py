#!/usr/bin/env python3
"""Audit native DOM provenance, narrowed bindings and diskless authority."""
import importlib.util,json,subprocess,unittest
from pathlib import Path
from prepare import ROOT,HERE,STAGE,sha
from adapt import function

class RealDOMContracts(unittest.TestCase):
    def test_native_font_cascade_keeps_fallback_for_missing_glyphs(self):
        native=(STAGE/'profile/FontComputer.cpp').read_text()
        sig='NonnullRefPtr<Gfx::FontCascadeList const> FontComputer::compute_font_for_style_values_impl('
        body=function(native,sig)
        self.assertIn('list->add(*fallback_font);',body)
        self.assertIn('list->set_last_resort_font(*fallback_font);',body)

    def test_upstream_css_cascade_and_computation(self):
        original=(STAGE/'source/Libraries/LibWeb/CSS/StyleComputer.cpp').read_text()
        native=(STAGE/'profile/StyleComputer.cpp').read_text()
        for sig in ('void StyleComputer::cascade_declarations(',
                    'void StyleComputer::apply_property_list_to_cascade(',
                    'NonnullRefPtr<StyleValue const> StyleComputer::compute_value_of_property(',
                    'NonnullRefPtr<StyleValue const> StyleComputer::compute_font_size(',
                    'NonnullRefPtr<StyleValue const> StyleComputer::compute_font_weight('):
            self.assertEqual(function(original,sig),function(native,sig),sig)
        sig='GC::Ref<ComputedProperties> StyleComputer::compute_properties('
        original=original.replace('is<HTML::HTMLHtmlElement>(abstract_element.element())','&abstract_element.element()==document().document_element()')
        end='    // Add or modify CSS-defined animations'
        self.assertEqual(function(original,sig).split(end)[0],function(native,sig).split('    VERIFY(!abstract_element.element().has_css_defined_animations());')[0])

    def test_upstream_selector_traversal_and_parser_provenance(self):
        original=(STAGE/'source/Libraries/LibWeb/CSS/SelectorEngine.cpp').read_text()
        native=(STAGE/'profile/SelectorEngine.cpp').read_text()
        for sig in ('bool matches(CSS::Selector const&',
                    'bool fast_matches(CSS::Selector const&',
                    'static inline bool matches_simple_selector('):
            self.assertEqual(function(original,sig),function(native,sig),sig)
        self.assertEqual((STAGE/'source/Libraries/LibWeb/CSS/Parser/PropertyParsing.cpp').read_bytes(),(STAGE/'profile/PropertyParsing.cpp').read_bytes(), 'Keep the full upstream parser for internal initial values')
        base=ROOT/'build/ladybird-native-html-dom/source/Libraries/LibWeb/CSS/Parser'
        for name in ('Tokenizer.cpp','SyntaxParsing.cpp','SelectorParsing.cpp'):
            self.assertEqual((base/name).read_bytes(),(STAGE/'source/Libraries/LibWeb/CSS/Parser'/name).read_bytes())
        for name,signatures in {
            'PropertyParsing.cpp':('RefPtr<StyleValue const> Parser::parse_font_family_value(', 'RefPtr<StyleValue const> Parser::parse_display_value('),
            'ValueParsing.cpp':('RefPtr<StyleValue const> Parser::parse_color_value(', 'RefPtr<StyleValue const> Parser::parse_length_value('),
        }.items():
            upstream=(STAGE/'source/Libraries/LibWeb/CSS/Parser'/name).read_text()
            adapted=(STAGE/'profile'/name).read_text()
            for sig in signatures:self.assertEqual(function(upstream,sig),function(adapted,sig),sig)
        original=(STAGE/'source/Libraries/LibWeb/CSS/Parser/Parser.cpp').read_text()
        native=(STAGE/'profile/CSSParser.cpp').read_text()
        for sig in ('GC::Ref<CSS::CSSStyleSheet> Parser::parse_as_css_stylesheet(',
                    'GC::Ref<CSSStyleProperties> Parser::convert_to_style_declaration('):
            self.assertEqual(function(original,sig),function(native,sig))

    def test_upstream_mutation_algorithms(self):
        original=(STAGE/'source/Libraries/LibWeb/DOM/Node.cpp').read_text()
        native=(STAGE/'profile/Node.cpp').read_text()
        for sig in ('WebIDL::ExceptionOr<GC::Ref<Node>> Node::pre_insert(',
                    'WebIDL::ExceptionOr<GC::Ref<Node>> Node::append_child(',
                    'void Node::remove(bool suppress_observers)',
                    'void Node::replace_all(', 'void Node::string_replace_all(',
                    'WebIDL::ExceptionOr<void> Node::set_text_content('):
            self.assertEqual(function(original,sig),function(native,sig),sig)
        sig='void Node::insert_before('
        expected=function(original,sig)
        expected=expected.replace('''        if (unsafe_layout_node() && unsafe_layout_node()->display().is_contents() && parent_element()) {
            parent_element()->set_needs_layout_tree_update(true, SetNeedsLayoutTreeUpdateReason::NodeInsertBeforeWithDisplayContents);
        }''','        VERIFY(!unsafe_layout_node());')
        self.assertEqual(expected,function(native,sig))

    def test_real_cell_lifetimes_and_text_storage(self):
        for name,signatures in {
            'Element':('Element::Element(', 'void Element::initialize(', 'void Element::visit_edges('),
            'Document':('void Document::initialize(', 'void Document::visit_edges(', 'void Document::finalize(', 'void Document::adopt_node(Node& node)'),
        }.items():
            original=(STAGE/f'source/Libraries/LibWeb/DOM/{name}.cpp').read_text()
            native=(STAGE/f'profile/{name}.cpp').read_text()
            for sig in signatures:self.assertEqual(function(original,sig),function(native,sig),sig)
        original=(STAGE/'source/Libraries/LibWeb/DOM/CharacterData.cpp').read_text()
        native=(STAGE/'profile/CharacterData.cpp').read_text()
        sig='WebIDL::ExceptionOr<void> CharacterData::replace_data('
        marker='    // NB: Called during DOM text mutation, layout is stale.'
        self.assertEqual(function(original,sig).split(marker)[0],function(native,sig).split('    VERIFY(!unsafe_layout_node());')[0])

    def test_interface_abi_and_no_accidental_extensions(self):
        rel='generated/LibWeb/Bindings/IntrinsicDefinitions.h'
        self.assertEqual((STAGE/rel).read_bytes(),(ROOT/'build/ladybird-native-document'/rel).read_bytes())
        element=(STAGE/'generated/LibWeb/Bindings/Element.cpp').read_text()
        self.assertNotIn('request_fullscreen',element);self.assertNotIn('computed_style_map',element)
        css=(STAGE/'generated/LibWeb/Bindings/CSSStyleRule.cpp').read_text()
        self.assertNotIn('style_map',css, 'Do not leak Typed OM through partial interfaces')
        node=(STAGE/'generated/LibWeb/Bindings/Node.cpp').read_text()
        for name in ('append_child','remove_child','insert_before','text_content_setter'):self.assertIn(name,node)
        bridge=(HERE/'parser_bridge.cpp').read_text()
        self.assertNotIn('struct Node {',bridge);self.assertNotIn('JS::Object::create',bridge)
        self.assertIn('GC::Root<DOM::Node> nodes',bridge)

    def test_strict_link(self):
        undefined=subprocess.check_output(['/opt/homebrew/opt/llvm/bin/llvm-nm','--undefined-only',str(STAGE/'libweb_probe.elf')],text=True)
        self.assertLessEqual({line.strip() for line in undefined.splitlines()},{'w _user_strerror'})
        self.assertEqual(json.loads((STAGE/'missing.json').read_text()),[])
        command=json.loads((STAGE/'link-command.json').read_text())
        self.assertFalse(any('unresolved-symbols' in p or 'allow-shlib-undefined' in p for p in command))

    def test_original_document_fixture_untouched(self):
        base=ROOT/'build/ladybird-native-html-dom';m=json.loads((base/'build.json').read_text())
        for group in ('port_sources','inputs'):
            for name,h in m[group].items():self.assertEqual(sha(Path(name)),h,name)
        for name,h in m['artifacts'].items():self.assertEqual(sha(base/name),h,name)

    def test_diskless_authority(self):
        spec=importlib.util.spec_from_file_location('contract',ROOT/'experiments/ladybird-native-web/contract.py');c=importlib.util.module_from_spec(spec);spec.loader.exec_module(c)
        c.validate((STAGE/'probe.system').read_text())
        m=json.loads((STAGE/'build.json').read_text())
        for flag in ('storage','network','saved_data_used','pixel_wifi_touched'):self.assertIs(m[flag],False)

if __name__=='__main__':unittest.main()
