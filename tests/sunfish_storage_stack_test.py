"""The new promotion helper must be counted on its actual native caller path."""
from pathlib import Path
import importlib.util,json,os,subprocess,unittest
ROOT=Path(__file__).resolve().parents[1]
class Stack(unittest.TestCase):
 def test_native_outline_is_counted_before_claiming_headroom(self):
  elf=Path(os.environ['SUNFISH_STORAGE_ELF'])
  spec=importlib.util.spec_from_file_location('audit',Path(os.getenv('SUNFISH_STACK_AUDITOR',str(ROOT/'platforms/sunfish/audit-runtime-handoff-stack.py'))));m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
  x=m.inspect(elf);f=x['frames'];self.assertIn('storage_prepare',f);self.assertIn('storage_capture_construct',f);self.assertIn('storage_attach',f)
  outer=f['entry']['frame']+f['init']['frame']+f['start']['frame']+f['begin']['frame']+f['opening']['frame']
  self.assertEqual(x['known_storage_promotion_bytes'],outer+f['storage_prepare']['frame']+f['storage_attach']['frame']+f['storage_capture_construct']['frame'])
  self.assertEqual(x['known_peak_bytes'],max(x['known_construction_bytes'],x['known_begin_transfer_bytes'],x['known_storage_promotion_bytes']))
  self.assertGreaterEqual(f['storage_prepare']['frame'],1000000)
  self.assertGreaterEqual(0x500000-x['known_peak_bytes'],262144)
  print('Actual native outlined promotion is counted in the selected peak; original262144-byte floor retained.')
if __name__=='__main__':unittest.main()
