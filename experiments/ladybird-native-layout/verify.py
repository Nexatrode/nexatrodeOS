#!/usr/bin/env python3
"""Audit native DOM provenance, narrowed bindings and diskless authority."""
import importlib.util,json,subprocess,unittest
from pathlib import Path
from prepare import ROOT,HERE,STAGE,sha
from adapt import function
from toolchain import resolve_pinned_tool

class RealDOMContracts(unittest.TestCase):
    def test_native_style_flush_recovers_dom_mutations_and_stale_inherited_values(self):
        native_css=(HERE/'native_css.cpp').read_text()
        probe=(HERE/'probe.cpp').read_text()
        self.assertIn('last_style_dom_tree_version!=document.dom_tree_version()',native_css)
        self.assertIn('dirty_or_missing_style',native_css)
        self.assertIn('element.computed_properties()',native_css)
        self.assertIn('reset_has_result_cache()',native_css)
        self.assertIn('reset_ancestor_filter()',native_css)
        self.assertIn('compute_style_with_seeded_ancestors',native_css)
        self.assertIn('last_style_dom_tree_version=document.dom_tree_version();',native_css)
        self.assertIn('document.set_needs_style_update(false);',probe)
        self.assertIn('CSS-dom-version-recovery-after-dirty-flags-cleared',probe)

    def test_dom_element_exposes_upstream_class_list_for_site_scripts(self):
        spec=importlib.util.spec_from_file_location('layout_generate',HERE/'generate.py')
        module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
        self.assertIn('readonly attribute DOMTokenList classList;',module.PROFILES['DOM/Element'])
        token_idl=(STAGE/'source/Libraries/LibWeb/DOM/DOMTokenList.idl').read_text()
        for member in ('boolean contains(DOMString token);','undefined add(DOMString... tokens);','undefined remove(DOMString... tokens);'):
            self.assertIn(member,token_idl)
        binding=(STAGE/'generated/LibWeb/Bindings/Element.cpp').read_text()
        self.assertIn('class_list_getter',binding)
        self.assertIn('"classList"_utf16_fly_string',binding)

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
        }''','        document().set_needs_full_layout_tree_update(true);')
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
        self.assertEqual(function(original,sig).split(marker)[0],function(native,sig).split('    document().set_needs_full_layout_tree_update(true);')[0])

    def test_real_upstream_geometry_algorithms(self):
        sources=json.loads((HERE/'sources.json').read_text())
        for name in ('BlockFormattingContext','InlineFormattingContext','InlineLevelIterator','LineBuilder','LineBox','LineBoxFragment','LayoutState','TextOffsetMapping'):
            self.assertIn('LibWeb/Layout/'+name+'.cpp',sources)
        original=(STAGE/'source/Libraries/LibWeb/Layout/TreeBuilder.cpp').read_text()
        native=(STAGE/'profile/TreeBuilder.cpp').read_text()
        for sig in ('void TreeBuilder::insert_node_into_inline_or_block_ancestor(',
                    'GC::Ref<NodeWithStyle> TreeBuilder::create_anonymous_wrapper_for_inline_node('):
            if sig in original:self.assertEqual(function(original,sig),function(native,sig),sig)
        host=(HERE/'layout_host.cpp').read_text()
        for call in ('builder.build(*this)','Layout::BlockFormattingContext context(','context.run(Layout::AvailableSpace(', 'state.get(box)'):
            self.assertIn(call,host)
        paintable_candidate=json.loads((STAGE/'profile.json').read_text()).get('paintable_tree_candidate',False)
        if paintable_candidate:
            self.assertIn('state.commit(*m_layout_root)',host)
            self.assertIn('VERIFY(unsafe_paintable())',host)
        else:
            self.assertRegex(host, r'#ifdef NATIVE_LAYOUT_PAINTABLE_CANDIDATE\s+state\.commit\(\*m_layout_root\)')
            self.assertRegex(host, r'#ifdef NATIVE_LAYOUT_PAINTABLE_CANDIDATE[\s\S]*?state\.commit\(\*m_layout_root\)[\s\S]*?#endif')
        glyphs=(STAGE/'profile/GlyphRun.cpp').read_text()
        if not paintable_candidate:
            self.assertIn('VERIFY(!m_cached_text_blob)',glyphs)

    def test_genuine_html_cells_and_local_contexts(self):
        source=STAGE/'source/Libraries/LibWeb'
        for name in ('HTMLHtmlElement','HTMLHeadElement','HTMLDivElement','HTMLParagraphElement','HTMLSpanElement','HTMLHeadingElement'):
            self.assertIn('LibWeb/HTML/'+name+'.cpp',json.loads((HERE/'sources.json').read_text()))
        for name,sigs in {'BrowsingContext':('BrowsingContext::BrowsingContext(', 'void BrowsingContext::visit_edges('),
                          'Navigable':('void Navigable::visit_edges(',
                                      'Vector<GC::Root<Navigable>> Navigable::child_navigables() const',
                                      'void Navigable::remove_from_all_navigables()',
                                      'RefPtr<SessionHistoryEntry> Navigable::current_session_history_entry() const',
                                      'void Navigable::set_current_session_history_entry(',
                                      'RefPtr<SessionHistoryEntry> Navigable::get_the_target_history_entry(',
                                      'bool Navigable::allowed_by_sandboxing_to_navigate(',
                                      'TargetSnapshotParams Navigable::snapshot_target_snapshot_params()',
                                      'Optional<UniqueNodeID> Navigable::active_document_id() const',
                                      'void Navigable::set_active_document(',
                                      'void Navigable::set_ongoing_navigation(',
                                      'Vector<NonnullRefPtr<SessionHistoryEntry>>& Navigable::get_session_history_entries() const',
                                      'void Navigable::resolve_all_pending_async_scroll_operations()',
                                      'void Navigable::clear_compositor_surface()',
                                      'void Navigable::destroy_compositor_context()'),
                          'HTMLElement':('HTMLElement::HTMLElement(', 'void HTMLElement::initialize(', 'void HTMLElement::visit_edges(')}.items():
            upstream=(source/f'HTML/{name}.cpp').read_text();native=(STAGE/f'profile/{name}.cpp').read_text()
            for sig in sigs:self.assertEqual(function(upstream,sig),function(native,sig),sig)
        browsing_context=(source/'HTML/BrowsingContext.cpp').read_text()
        native_context=(STAGE/'profile/BrowsingContext.cpp').read_text()
        self.assertEqual(function(browsing_context,'SandboxingFlagSet determine_the_creation_sandboxing_flags('),
                         function(native_context,'SandboxingFlagSet determine_the_creation_sandboxing_flags('))
        self.assertIn('LibWeb/HTML/NavigableContainer.cpp',json.loads((HERE/'sources.json').read_text()))
        self.assertIn('LibWeb/HTML/SourceSnapshotParams.cpp',json.loads((HERE/'sources.json').read_text()))
        snapshot=(source/'HTML/SourceSnapshotParams.cpp').read_text()
        self.assertIn('GC_DEFINE_ALLOCATOR(SourceSnapshotParams);',snapshot)
        visit=function(snapshot,'void SourceSnapshotParams::visit_edges(')
        for edge in ('Base::visit_edges(visitor);','visitor.visit(fetch_client);','visitor.visit(source_policy_container);'):
            self.assertIn(edge,visit)
        for name in ('DOM/Document.h','HTML/BrowsingContext.h','HTML/TraversableNavigable.h'):
            # The only class-header changes are public nonvirtual native entry points.
            text=(source/name).read_text()
            reference=(ROOT/'build/ladybird-native-css/source/Libraries/LibWeb'/name).read_text()
            for declaration in ('    void run_native_layout();\n','    static GC::Ref<BrowsingContext> create_native_layout_context(GC::Ref<Page>, GC::Ref<DOM::Document>);\n','    static GC::Ref<TraversableNavigable> create_native_layout_viewport(GC::Ref<Page>, GC::Ref<DOM::Document>);\n'):
                text=text.replace(declaration,'')
            self.assertEqual(text,reference,name)

    def test_actual_ascii_fast_paths_and_pinned_rust_backend(self):
        original=(STAGE/'source/Libraries/LibUnicode/Segmenter.cpp').read_text()
        native=(STAGE/'profile/Segmenter.cpp').read_text()
        a=original.index('class AsciiGraphemeSegmenter');b=original.index('class SegmenterImpl')
        self.assertIn(original[a:b],native)
        self.assertEqual((HERE/'runtime-Cargo.lock').read_bytes(),(STAGE/'port/Cargo.lock').read_bytes())
        self.assertEqual((HERE/'shaping/lib.rs').read_bytes(),(STAGE/'port/native-shaping/lib.rs').read_bytes())

    def test_each_embedded_font_face_uses_its_own_metrics(self):
        fonts=(HERE/'native_fonts.cpp').read_text()
        shaping=(HERE/'native_shaping.cpp').read_text()
        self.assertIn('for (auto const* metrics : { &regular_metrics, &bold_metrics, &italic_metrics, &bold_italic_metrics })',fonts)
        self.assertNotIn('italic_metrics.units==regular_metrics.units',fonts)
        self.assertNotIn('bold_italic_metrics.glyphs==regular_metrics.glyphs',fonts)
        self.assertIn('font_metrics_for_typeface(font.typeface()).units',shaping)
        self.assertNotIn('auto units=NativeDocument::font_metrics().units',shaping)

    def test_original_graphics_implementation_structs(self):
        for source,profile,struct in (
            ('LibGfx/ColorSpace.cpp','NativeGfxLifetimes.cpp','ColorSpaceImpl'),
            ('LibGfx/YUVData.cpp','NativeGfxLifetimes.cpp','YUVDataImpl'),
            ('LibGfx/TextLayout.cpp','GlyphRun.cpp','GlyphRun::CachedTextBlob'),
        ):
            original=(STAGE/'source/Libraries'/source).read_text()
            start=original.index('struct '+struct+' {');end=original.index('\n};',start)+3
            self.assertIn(original[start:end],(STAGE/'profile'/profile).read_text(),struct)

    def test_moved_from_color_space_lifetime_is_safe(self):
        lifetime=(STAGE/'profile/NativeGfxLifetimes.cpp').read_text()
        destructor=lifetime[lifetime.index('ColorSpace::~ColorSpace()'):lifetime.index('\n}',lifetime.index('ColorSpace::~ColorSpace()'))]
        self.assertIn('auto* implementation = m_color_space.leak_ptr()',destructor)
        self.assertIn('if (!implementation)',destructor)
        self.assertIn('VERIFY(!implementation->color_space)',destructor)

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
        base=ROOT/'build/ladybird-native-css';m=json.loads((base/'build.json').read_text())
        for group in ('port_sources','inputs'):
            for name,h in m[group].items():self.assertEqual(sha(resolve_pinned_tool(Path(name),h)),h,name)
        for name,h in m['artifacts'].items():self.assertEqual(sha(base/name),h,name)

    def test_diskless_authority(self):
        spec=importlib.util.spec_from_file_location('contract',ROOT/'experiments/ladybird-native-web/contract.py');c=importlib.util.module_from_spec(spec);spec.loader.exec_module(c)
        c.validate((STAGE/'probe.system').read_text())
        m=json.loads((STAGE/'build.json').read_text())
        for flag in ('storage','network','saved_data_used','pixel_wifi_touched'):self.assertIs(m[flag],False)

if __name__=='__main__':unittest.main()
