from pathlib import Path
import re,subprocess,unittest
ROOT=Path(__file__).resolve().parents[1];BASE='d6b94630'
from sunfish_tx4_control_work_source_test import without_control_work
def without_receipt_cost(path,s):
 s=without_control_work(path,s)
 s=re.sub(r'/\* EFS_RECEIPT_COST_BEGIN \*/\n.*?/\* EFS_RECEIPT_COST_END \*/\n','',s,flags=re.S)
 if path=='rust/Cargo.toml':s=s.replace('sunfish-efs-receipt-cost-window = ["sunfish-tx4-prearm-ops"]\n','')
 return s
class Boundary(unittest.TestCase):
 def test_exact_parent_protocol_and_capture_source(self):
  for f in subprocess.check_output(['git','ls-tree','-r','--name-only',BASE,'rust/src'],text=True).splitlines()+['rust/Cargo.toml']:
   self.assertEqual(without_receipt_cost(f,(ROOT/f).read_text()),subprocess.check_output(['git','show',BASE+':'+f],text=True),f)
 def test_direct_renderer_reads_only_existing_snapshots(self):
  s=(ROOT/'rust/src/pixel_mpss_efs_receipt_cost.rs').read_text()
  for bad in ['unsafe','.sample(','.read_rx(','.observe(','.queue_', '.publish_next(', 'clock()', '.show_elf_release_fifo(', '.show_tx4_prearm_ops(']:self.assertNotIn(bad,s)
  self.assertIn('r.diagnostic_reservation()==f.reservation',s);self.assertIn('f.reservation==token',s);self.assertIn('matched==Some(index)',s)
if __name__=='__main__':unittest.main()
