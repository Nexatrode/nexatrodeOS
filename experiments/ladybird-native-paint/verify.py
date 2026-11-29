#!/usr/bin/env python3
"""Native display authority, engine provenance and strict-link checks."""
import json,subprocess,unittest,xml.etree.ElementTree as ET
from prepare import ROOT,HERE,BASE,STAGE,sha,validate_base
from contract import SYSTEM,validate
class Contracts(unittest.TestCase):
    def test_exact_authority_and_rejected_extensions(self):
        validate(SYSTEM)
        for mutation in ('gpu-map','writable-display-surface','extra-domain'):
            root=ET.fromstring(SYSTEM)
            if mutation=='gpu-map':ET.SubElement(root.find("protection_domain[@name='ladybird_web']"),'map',mr='gpu_mmio',vaddr='0x2000000',perms='rw')
            elif mutation=='writable-display-surface':root.find("protection_domain[@name='paint_display']/map[@mr='frame']").set('perms','rw')
            else:ET.SubElement(root,'protection_domain',name='unprovided_service')
            with self.assertRaises(AssertionError):validate(ET.tostring(root,encoding='unicode'))
    def test_real_layout_capture_boundary(self):
        original=(BASE/'profile/LayoutHost.cpp').read_text()
        expected='#include "paint.h"\n'+original.replace('    NativeLayout::record(state,*m_layout_root);','    NativeLayout::record(state,*m_layout_root);\n    NativePaint::capture(state,*m_layout_root);')
        self.assertEqual((STAGE/'profile/LayoutHost.cpp').read_text(),expected)
        painter=(HERE/'painter.cpp').read_text()
        for call in ('state.get(box)','used.cumulative_offset()','fragment.glyph_run()','run->glyphs()','glyph.glyph_id'):
            self.assertIn(call,painter)
        # No alternate field layout, platform headers, bindings or vtables.
        link=json.loads((STAGE/'link-command.json').read_text())
        for name in ('BlockFormattingContext','InlineFormattingContext','LineBuilder','LineBoxFragment'):
            self.assertIn(str(BASE/'objects'/('LibWeb_Layout_'+name+'.cpp.o')),link)
    def test_unchanged_tested_baseline_and_manifest(self):
        validate_base();m=json.loads((STAGE/'build.json').read_text())
        for group in ('port_sources','inputs'):
            for name,h in m[group].items():self.assertEqual(sha(__import__('pathlib').Path(name)),h,name)
        for flag in ('saved_data_used','regular_vm_touched','pixel_wifi_touched','network','storage'):self.assertIs(m[flag],False)
        validate((STAGE/'paint.system').read_text())
    def test_no_unresolved_strong_imports(self):
        for file in ('libweb_probe.elf','display.elf'):
            text=subprocess.check_output(['/opt/homebrew/opt/llvm/bin/llvm-nm','--undefined-only',str(STAGE/file)],text=True)
            self.assertLessEqual({line.strip() for line in text.splitlines()},{'w _user_strerror'})
        link=json.loads((STAGE/'link-command.json').read_text())
        self.assertFalse(any('unresolved-symbols' in arg or 'allow-shlib-undefined' in arg for arg in link))
if __name__=='__main__':unittest.main()
