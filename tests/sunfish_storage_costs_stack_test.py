"""Supplementary selected native measurement paths; no whole-program claim."""
from pathlib import Path
import importlib.util,unittest,os
ROOT=Path(__file__).resolve().parents[1]
def load():
 p=ROOT/'platforms/sunfish/audit-startup-storage-cost-stack.py';spec=importlib.util.spec_from_file_location('cost_stack',p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
class Stack(unittest.TestCase):
 def test_single_register_preindex_prologue(self):
  m=load();self.assertEqual(m.frame_from_disassembly(' 100: str x30, [sp, #-0x50]!\n 104: bl 0x200\n'),80)
 def test_mutually_exclusive_paths_are_not_summed(self):
  m=load();paths=m.selected_paths({1:{2,3},2:{4},3:{5},4:set(),5:set()},{1:100,2:20,3:30,4:40,5:50},1,{4,5});self.assertEqual(paths[4]['bytes'],160);self.assertEqual(paths[5]['bytes'],180)
 def test_actual_elf_expands_parent_inventory(self):
  m=load();p=Path(os.environ['SUNFISH_COSTS_ELF']);v=m.inspect(p);self.assertTrue(v['passes']);self.assertGreaterEqual(v['remaining'],262144);self.assertTrue(v['selected_paths']);names=' '.join(v['selected_symbols']);
  for key in ['dispatch_linux_rmtfs_burst','Capture>::cost_step','StepCosts>::native','Counter>::begin','Counter>::end']:
   matching=[row for name,row in v['selected_paths'].items()if key in name];self.assertEqual(len(matching),1,key);self.assertGreater(matching[0]['frame'],0);self.assertGreaterEqual(matching[0]['bytes'],matching[0]['frame'])
if __name__=='__main__':unittest.main()
