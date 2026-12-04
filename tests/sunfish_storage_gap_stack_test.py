from pathlib import Path
import importlib.util,unittest,os
ROOT=Path(__file__).resolve().parents[1]
class Stack(unittest.TestCase):
 def test_actual_gap_native_frames_are_included(self):
  p=ROOT/'platforms/sunfish/audit-storage-gap-stack.py';s=importlib.util.spec_from_file_location('gap_stack',p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);v=m.inspect(Path(os.environ['SUNFISH_GAP_ELF']));self.assertTrue(v['passes']);self.assertGreaterEqual(v['remaining'],262144)
  names=' '.join(v['selected_symbols']);self.assertIn('gap_work',names);self.assertTrue(any('gap_step'in n or 'GapWork'in n for n in v['selected_symbols']));self.assertTrue(any('Counters'in n for n in v['selected_symbols']))
if __name__=='__main__':unittest.main()
