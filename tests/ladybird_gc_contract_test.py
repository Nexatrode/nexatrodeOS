#!/usr/bin/env python3
"""Reject extra authority and mismatched memory/stack layouts in the GC guest."""
import copy,importlib.util,unittest,xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('ladybird_contract',ROOT/'experiments/ladybird-native/contract.py')
c=importlib.util.module_from_spec(spec);spec.loader.exec_module(c)

class Contract(unittest.TestCase):
    def setUp(self):self.s=ET.parse(ROOT/'build/ladybird-native/probe.system').getroot()
    def test_actual_layout(self):c.validate(self.s)
    def test_rejects_extra_authority_and_bounds(self):
        changes=[lambda s:ET.SubElement(s,'channel'),
                 lambda s:ET.SubElement(s,'memory_region',name='wallet',size='0x1000'),
                 lambda s:s.find('memory_region').set('size','0x4000000'),
                 lambda s:s.find('memory_region').set('phys_addr','0x70000000'),
                 lambda s:s.find('protection_domain').set('stack_size','0x200000'),
                 lambda s:s.find('protection_domain/map').set('perms','rwx'),
                 lambda s:s.find('protection_domain/map').set('mr','wallet'),
                 lambda s:ET.SubElement(s.find('protection_domain'),'irq',irq='32',id='0')]
        for change in changes:
            with self.subTest(change=change):
                s=copy.deepcopy(self.s);change(s)
                with self.assertRaises(AssertionError):c.validate(s)
if __name__=='__main__':unittest.main()
