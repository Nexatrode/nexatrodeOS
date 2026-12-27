#!/usr/bin/env python3
"""Contract checks supplement real-device guest interaction and scanout tests."""
import json,re,subprocess,sys,unittest,xml.etree.ElementTree as ET
from pathlib import Path
from prepare import ROOT,BASE,LAYOUT,STAGE,sha,validate_base
from contract import SYSTEM,validate
sys.path.insert(0,str(ROOT/'experiments/ladybird-native-layout'))
from adapt import function
class Contracts(unittest.TestCase):
    def test_authority(self):
        validate(SYSTEM);root=ET.fromstring(SYSTEM)
        self.assertEqual({m.get('mr') for m in root.find("protection_domain[@name='ladybird_web']").findall('map')},{'heap','gc_pool','vm_stack','frame'})
        for name in ('input_handoff','input_queues','gpu_mmio','gpu_dma'):
            changed=ET.fromstring(SYSTEM);ET.SubElement(changed.find("protection_domain[@name='ladybird_web']"),'map',mr=name,vaddr='0x70000000',perms='rw')
            with self.assertRaises(AssertionError):validate(ET.tostring(changed,encoding='unicode'))
    def test_genuine_cells_and_lifetimes(self):
        for name in ('HTMLInputElement','HTMLButtonElement','HTMLFormElement'):
            source=(STAGE/'source/Libraries/LibWeb/HTML'/(name+'.cpp')).read_text();native=(STAGE/'profile'/(name+'.cpp')).read_text()
            for signature in (f'void {name}::initialize(', f'void {name}::visit_edges('):
                self.assertEqual(function(source,signature),function(native,signature))
            self.assertEqual((STAGE/'source/Libraries/LibWeb/HTML'/(name+'.h')).read_bytes(),(BASE/'source/Libraries/LibWeb/HTML'/(name+'.h')).read_bytes())
        original=(STAGE/'source/Libraries/LibWeb/HTML/HTMLInputElement.cpp').read_text()
        self.assertEqual(function(original,'WebIDL::ExceptionOr<void> HTMLInputElement::set_value('),function((STAGE/'profile/HTMLInputElement.cpp').read_text(),'WebIDL::ExceptionOr<void> HTMLInputElement::set_value('))
        for signature in ('void FormAssociatedElement::reset_form_owner()', 'void FormAssociatedElement::visit_edges(', 'void FormAssociatedTextControlElement::relevant_value_was_changed()'):
            self.assertEqual(function((STAGE/'source/Libraries/LibWeb/HTML/FormAssociatedElement.cpp').read_text(),signature),function((STAGE/'profile/FormAssociatedElement.cpp').read_text(),signature))
        self.assertEqual(function((STAGE/'source/Libraries/LibWeb/HTML/HTMLFormElement.cpp').read_text(),'void HTMLFormElement::reset_form()'),function((STAGE/'profile/HTMLFormElement.cpp').read_text(),'void HTMLFormElement::reset_form()'))
    def test_input_button_type_predicates_match_upstream(self):
        upstream=(STAGE/'source/Libraries/LibWeb/HTML/HTMLInputElement.cpp').read_text()
        profile=(STAGE/'profile/HTMLInputElement.cpp').read_text()
        for signature in ('bool HTMLInputElement::is_button() const', 'bool HTMLInputElement::is_submit_button() const'):
            upstream_predicate=re.search(r'return\s+([^;]+);',function(upstream,signature),re.S).group(1)
            profile_predicate=re.search(r'return\s+([^;]+);',function(profile,signature),re.S).group(1)
            self.assertEqual(re.sub(r'\s+','',upstream_predicate),re.sub(r'\s+','',profile_predicate),signature)
    def test_text_input_type_mismatch_is_false(self):
        profile=(STAGE/'profile/HTMLInputElement.cpp').read_text()
        body=function(profile,'bool HTMLInputElement::suffering_from_a_type_mismatch() const')
        self.assertRegex(body,r'VERIFY\(type_state\(\)==TypeAttributeState::Text\);\s*return false;')
    def test_text_input_has_no_numeric_or_bad_input_mismatch(self):
        profile=(STAGE/'profile/HTMLInputElement.cpp').read_text()
        for signature in ('bool HTMLInputElement::suffering_from_an_underflow() const',
                          'bool HTMLInputElement::suffering_from_an_overflow() const',
                          'bool HTMLInputElement::suffering_from_a_step_mismatch() const',
                          'bool HTMLInputElement::suffering_from_bad_input() const'):
            with self.subTest(signature=signature):
                self.assertRegex(function(profile,signature),r'VERIFY\(type_state\(\)==TypeAttributeState::Text\);\s*return false;')
    def test_text_pattern_validation_keeps_upstream_algorithm(self):
        source=(STAGE/'source/Libraries/LibWeb/HTML/HTMLInputElement.cpp').read_text()
        profile=(STAGE/'profile/HTMLInputElement.cpp').read_text()
        signature='bool HTMLInputElement::suffering_from_a_pattern_mismatch() const'
        upstream=function(source,signature)
        adapted=function(profile,signature)
        self.assertIn('pattern_applies()',upstream)
        self.assertIn('regexp_object->exec(value.utf16_view(), 0)',upstream)
        self.assertIn('pattern_applies()',adapted)
        self.assertNotIn('FORMS|DENY',adapted)
    def test_upstream_dispatch_and_event_types(self):
        original=(STAGE/'source/Libraries/LibWeb/DOM/EventDispatcher.cpp').read_text();native=(STAGE/'profile/EventDispatcher.cpp').read_text()
        signature='void EventDispatcher::invoke('
        self.assertEqual(function(original,signature),function(native,signature))
        signature='bool EventDispatcher::dispatch(GC::Ref<EventTarget> target, Event& event, bool legacy_target_override, bool&'
        self.assertEqual(function(original,signature).replace('VERIFY(is<HTML::HTMLSlotElement>(parent));','VERIFY_NOT_REACHED(); // Shadow slots are not exposed by the native DOM profile.'),function(native,signature))
        for name in ('UIEvent','MouseEvent','KeyboardEvent','FocusEvent','InputEvent'):
            self.assertEqual((STAGE/'source/Libraries/LibWeb/UIEvents'/(name+'.cpp')).read_bytes(),(BASE/'source/Libraries/LibWeb/UIEvents'/(name+'.cpp')).read_bytes())
        self.assertEqual((STAGE/'generated/LibWeb/Bindings/IntrinsicDefinitions.h').read_bytes(),(BASE/'generated/LibWeb/Bindings/IntrinsicDefinitions.h').read_bytes())
    def test_tested_sources_and_artifacts(self):
        validate_base();m=json.loads((STAGE/'build.json').read_text())
        for group in ('inputs','port_sources'):
            for name,h in m[group].items():self.assertEqual(sha(Path(name)),h,name)
        for name,h in m['artifacts'].items():self.assertEqual(sha(STAGE/name),h,name)
        for flag in ('saved_data_used','network','storage','regular_vm_touched','pixel_wifi_touched'):self.assertFalse(m[flag])
    def test_strict_link(self):
        for name in ('libweb_probe.elf','display.elf','input_driver.elf','router.elf'):
            out=subprocess.check_output(['/opt/homebrew/opt/llvm/bin/llvm-nm','--undefined-only',str(STAGE/name)],text=True)
            self.assertLessEqual({line.strip() for line in out.splitlines()},{'w _user_strerror'})
if __name__=='__main__':unittest.main()
