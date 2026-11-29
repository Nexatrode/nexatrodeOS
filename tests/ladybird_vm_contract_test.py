#!/usr/bin/env python3
"""Check the actual diskless VM authority boundary and Unicode adapter."""
import copy,ctypes,importlib.util,json,subprocess,unittest,xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];STAGE=ROOT/'build/ladybird-native-vm'
spec=importlib.util.spec_from_file_location('vm_contract',ROOT/'experiments/ladybird-native/vm_contract.py')
contract=importlib.util.module_from_spec(spec);spec.loader.exec_module(contract)

class Contract(unittest.TestCase):
    def test_actual_system(self):contract.validate((STAGE/'probe.system').read_text())
    def test_rejects_authority_and_layout_changes(self):
        original=ET.fromstring(contract.SYSTEM)
        changes=[lambda s:s.set('extra','1'),lambda s:ET.SubElement(s,'channel'),
                 lambda s:ET.SubElement(s,'memory_region',name='wallet',size='0x1000'),
                 lambda s:s.find('memory_region').set('size','0x4000000'),
                 lambda s:s.find('memory_region').set('phys_addr','0x70000000'),
                 lambda s:s.find('protection_domain').set('stack_size','0x200000'),
                 lambda s:s.find('protection_domain/map').set('perms','rwx'),
                 lambda s:s.find('protection_domain/map').set('mr','wallet'),
                 lambda s:s.find('protection_domain/program_image').set('path','personal.elf'),
                 lambda s:ET.SubElement(s.find('protection_domain'),'irq',irq='32',id='0'),
                 lambda s:s.find('protection_domain').set('priority','255')]
        for change in changes:
            with self.subTest(change=change):
                s=copy.deepcopy(original);change(s)
                with self.assertRaises(AssertionError):contract.validate(s)
    def test_exact_identifier_and_separator_properties_against_icu(self):
        # Compare the generated implementation, compiled for the host, against
        # ICU itself for every Unicode code point, plus out-of-range inputs.
        target=STAGE/'unicode-adapter-host.dylib'
        subprocess.run(['/usr/bin/clang++','-dynamiclib','-O2',str(STAGE/'unicode-identifiers.cpp'),'-o',str(target)],check=True)
        native=ctypes.CDLL(str(target));icu=ctypes.CDLL(str(Path.home()/'github/ladybird/Build/release/vcpkg_installed/arm64-osx-dynamic/lib/libicuuc.78.dylib'))
        version=(ctypes.c_uint8*4)();icu.u_getUnicodeVersion_78(version);self.assertEqual(list(version),[17,0,0,0])
        comparisons=[('unicode_code_point_has_identifier_start_property','u_isIDStart_78',None),
                     ('unicode_code_point_has_identifier_continue_property','u_isIDPart_78',None),
                     ('unicode_code_point_has_space_separator_general_category','u_charType_78',12)]
        for name,reference,category in comparisons:
            actual=getattr(native,name);actual.argtypes=[ctypes.c_uint32];actual.restype=ctypes.c_bool
            expected=getattr(icu,reference);expected.argtypes=[ctypes.c_int32];expected.restype=ctypes.c_int8
            for cp in range(0x110000):
                x=expected(cp);x=bool(x) if category is None else x==category
                if actual(cp)!=x:self.fail(f'{name}: U+{cp:04X}')
            for cp in (0x110000,0xFFFFFFFF):self.assertFalse(actual(cp))
    def test_fail_stop_catalog_contains_only_unported_functions(self):
        rows=json.loads((ROOT/'experiments/ladybird-native/vm_unsupported.json').read_text())['functions']
        self.assertEqual(len({r['symbol'] for r in rows}),len(rows))
        for row in rows:
            description=row['description'];symbol=row['symbol']
            self.assertTrue(description.startswith('Unicode::') or symbol.startswith('unicode_') or description.startswith(('AK::String::equals_ignoring_case(', 'AK::String::to_lowercase(', 'AK::String::to_uppercase(')))
            if symbol.startswith('_Z'):self.assertIn('(',description)
        bindings=json.loads((STAGE/'unicode-bindings.json').read_text())
        self.assertGreater(len(bindings['implemented']),0)
        self.assertEqual({r['symbol'] for r in rows},{r['symbol'] for r in bindings['implemented']+bindings['remaining_denials']})
        asm=(STAGE/'unsupported.S').read_text()
        self.assertEqual(asm.count('b native_vm_unsupported'),len(bindings['remaining_denials']))
        self.assertNotIn('\nret',asm)
if __name__=='__main__':unittest.main()
