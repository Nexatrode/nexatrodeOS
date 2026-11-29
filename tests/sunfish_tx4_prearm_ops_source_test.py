from pathlib import Path
import re,subprocess,unittest
ROOT=Path(__file__).resolve().parents[1];BASE='dee6932a'
from sunfish_efs_receipt_cost_source_test import without_receipt_cost
def without_prearm_ops(path,s):
 s=without_receipt_cost(path,s)
 s=re.sub(r'/\* TX4_PREARM_OPS_BEGIN \*/\n.*?/\* TX4_PREARM_OPS_END \*/\n','',s,flags=re.S)
 if path=='rust/Cargo.toml':s=s.replace('sunfish-tx4-prearm-ops = ["sunfish-tx4-publication-window"]\n','')
 return s
class Boundary(unittest.TestCase):
 def test_exact_parent_outside_counter_metadata(self):
  for f in subprocess.check_output(['git','ls-tree','-r','--name-only',BASE,'rust/src'],text=True).splitlines()+['rust/Cargo.toml']:
   self.assertEqual(without_prearm_ops(f,(ROOT/f).read_text()),subprocess.check_output(['git','show',BASE+':'+f],text=True),f)
 def test_counter_code_has_no_transport_or_clock_operations(self):
  s=(ROOT/'rust/src/sunfish_prearm_operation_timing.rs').read_text()
  for bad in ['unsafe','.read_volatile(','.write_volatile(','.observe(','.publish_next(','.queue_', '.revalidate(', 'clock()']:self.assertNotIn(bad,s)
  for word in ['saturating_add','category>=4','self.enabled','!self.enabled','u32::MAX','u64::MAX']:self.assertIn(word,s)
if __name__=='__main__':unittest.main()
