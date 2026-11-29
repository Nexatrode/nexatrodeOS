#!/usr/bin/env python3
"""Audit native DOM provenance, narrowed bindings and diskless authority."""
import importlib.util,json,subprocess,unittest
from pathlib import Path
from prepare import ROOT,HERE,STAGE,sha
from adapt import function

class RealDOMContracts(unittest.TestCase):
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
        base=ROOT/'build/ladybird-native-document';m=json.loads((base/'build.json').read_text())
        for group in ('port_sources','inputs'):
            for name,h in m[group].items():self.assertEqual(sha(Path(name)),h,name)
        for name,h in m['artifacts'].items():self.assertEqual(sha(base/name),h,name)

    def test_diskless_authority(self):
        spec=importlib.util.spec_from_file_location('contract',ROOT/'experiments/ladybird-native-web/contract.py');c=importlib.util.module_from_spec(spec);spec.loader.exec_module(c)
        c.validate((STAGE/'probe.system').read_text())
        m=json.loads((STAGE/'build.json').read_text())
        for flag in ('storage','network','saved_data_used','pixel_wifi_touched'):self.assertIs(m[flag],False)

if __name__=='__main__':unittest.main()
