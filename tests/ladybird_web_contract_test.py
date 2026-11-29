#!/usr/bin/env python3
"""Check fixture authority and the exact upstream HTML algorithm source."""
import copy,hashlib,importlib.util,json,unittest,xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];STAGE=ROOT/'build/ladybird-native-web'
spec=importlib.util.spec_from_file_location('web_contract',ROOT/'experiments/ladybird-native-web/contract.py')
contract=importlib.util.module_from_spec(spec);spec.loader.exec_module(contract)
class Contract(unittest.TestCase):
    def test_actual_profile(self):contract.validate((STAGE/'probe.system').read_text())
    def test_rejects_extra_authority_or_memory(self):
        original=ET.fromstring(contract.SYSTEM)
        changes=[lambda s:s.set('extra','1'),lambda s:ET.SubElement(s,'channel'),
                 lambda s:s.find('memory_region').set('size','0x4000000'),
                 lambda s:s.find('memory_region').set('phys_addr','0x70000000'),
                 lambda s:s.find('protection_domain/map').set('perms','rwx'),
                 lambda s:s.find('protection_domain/map').set('mr','wallet'),
                 lambda s:s.find('protection_domain/program_image').set('path','private.elf'),
                 lambda s:s.find('protection_domain').set('stack_size','0x200000'),
                 lambda s:ET.SubElement(s.find('protection_domain'),'irq',irq='32',id='0')]
        for change in changes:
            with self.subTest(change=change):
                altered=copy.deepcopy(original);change(altered)
                with self.assertRaises(AssertionError):contract.validate(altered)
    def test_upstream_html_algorithms_unchanged(self):
        vm=ROOT/'build/ladybird-native-vm';base=json.loads((vm/'build.json').read_text())
        source=STAGE/'port/Libraries/LibWeb/HTML/Parser/Rust/src'
        self.assertEqual(len(list(source.glob('*.rs'))),7)
        for p in source.glob('*.rs'):
            text=p.read_text().removeprefix('#![no_std]\n')
            text=text.replace('#[allow(unused_imports)]\nuse std::prelude::*;\n','',1)
            if p.name=='lib.rs':text=text.replace('#[macro_use]\nextern crate alloc;\n#[macro_use]\nextern crate std;\n','',1)
            name=str(p.relative_to(STAGE/'port'))
            self.assertEqual(hashlib.sha256(text.encode()).hexdigest(),base['upstream_files'][name],name)
if __name__=='__main__':unittest.main()
