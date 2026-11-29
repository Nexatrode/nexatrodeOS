#!/usr/bin/env python3
import unittest,subprocess,json,sys,xml.etree.ElementTree as ET
from pathlib import Path
from prepare import ROOT,HERE,BASE,LAYOUT,STAGE,sha,validate_base
from contract import SYSTEM,validate
sys.path.insert(0,str(ROOT/'experiments/ladybird-native-layout'))
from adapt import function
class Contracts(unittest.TestCase):
    def test_browser_capability_boundary(self):
        validate(SYSTEM);root=ET.fromstring(SYSTEM);browser=root.find("protection_domain[@name='ladybird_web']")
        self.assertEqual({x.get('mr') for x in browser.findall('map')},{'heap','gc_pool','vm_stack','frame'})
        for name in ('input_handoff','input_queues','gpu_mmio','gpu_dma'):
            changed=ET.fromstring(SYSTEM);ET.SubElement(changed.find("protection_domain[@name='ladybird_web']"),'map',mr=name,vaddr='0x70000000',perms='rw')
            with self.assertRaises(AssertionError):validate(ET.tostring(changed,encoding='unicode'))
    def test_genuine_anchor_lifetime_and_href(self):
        source=STAGE/'source/Libraries/LibWeb'
        original=(source/'HTML/HTMLAnchorElement.cpp').read_text();native=(STAGE/'profile/HTMLAnchorElement.cpp').read_text()
        for signature in ('HTMLAnchorElement::HTMLAnchorElement(', 'void HTMLAnchorElement::initialize(', 'void HTMLAnchorElement::visit_edges(', 'void HTMLAnchorElement::attribute_changed('):self.assertEqual(function(original,signature),function(native,signature),signature)
        self.assertEqual((source/'HTML/HTMLAnchorElement.h').read_bytes(),(LAYOUT/'source/Libraries/LibWeb/HTML/HTMLAnchorElement.h').read_bytes())
        self.assertEqual((source/'HTML/HTMLHyperlinkElementUtils.cpp').read_bytes(),(LAYOUT/'source/Libraries/LibWeb/HTML/HTMLHyperlinkElementUtils.cpp').read_bytes())
        self.assertEqual((STAGE/'generated/LibWeb/Bindings/IntrinsicDefinitions.h').read_bytes(),(LAYOUT/'generated/LibWeb/Bindings/IntrinsicDefinitions.h').read_bytes())
        binding=(STAGE/'generated/LibWeb/Bindings/HTMLAnchorElement.cpp').read_text();self.assertIn('href_getter',binding);self.assertIn('href_setter',binding);self.assertNotIn('rel_list_getter',binding)
    def test_actual_url_and_unicode_sources(self):
        for name in ('LibURL/RustIntegration.cpp','LibUnicode/IDNA.cpp'):
            self.assertEqual((STAGE/'source/Libraries'/name).read_bytes(),(LAYOUT/'source/Libraries'/name).read_bytes())
        original=(LAYOUT/'profile/Node.cpp').read_text();native=(STAGE/'profile/Node.cpp').read_text()
        for signature in ('void Node::remove(bool suppress_observers)','void Node::replace_all(', 'WebIDL::ExceptionOr<void> Node::set_text_content('):self.assertEqual(function(original,signature),function(native,signature))
    def test_unchanged_tested_baseline_and_inputs(self):
        validate_base();m=json.loads((STAGE/'build.json').read_text())
        for group in ('port_sources','inputs'):
            for path,h in m[group].items():self.assertEqual(sha(Path(path)),h,path)
        for flag in ('saved_data_used','network','storage','regular_vm_touched','pixel_wifi_touched'):self.assertIs(m[flag],False)
        for name,h in m['artifacts'].items():self.assertEqual(sha(STAGE/name),h,name)
    def test_no_unresolved_strong_imports(self):
        for name in ('libweb_probe.elf','display.elf','router.elf','input_driver.elf'):
            out=subprocess.check_output(['/opt/homebrew/opt/llvm/bin/llvm-nm','--undefined-only',str(STAGE/name)],text=True)
            self.assertLessEqual({line.strip() for line in out.splitlines()},{'w _user_strerror'})
        self.assertFalse(any('unresolved-symbols' in v or 'allow-shlib-undefined' in v for v in json.loads((STAGE/'link-command.json').read_text())))
if __name__=='__main__':unittest.main()
