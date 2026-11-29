from pathlib import Path
import re,subprocess,unittest
ROOT=Path(__file__).resolve().parents[1];BASE='1b8fb633'
from sunfish_elf_admission_ledger_source_test import without_ledger
def without_release_fifo(path,s):
 s=without_ledger(path,s)
 s=re.sub(r'/\* EFS_PAIR_FIFO_BEGIN \*/\n.*?/\* EFS_PAIR_FIFO_END \*/\n','',s,flags=re.S)
 if path=='rust/Cargo.toml':s=s.replace('sunfish-elf-release-fifo = ["sunfish-elf-admission-pool-panel"]\n','')
 return s
class Boundary(unittest.TestCase):
 def test_exact_parent_outside_observer(self):
  for f in subprocess.check_output(['git','ls-tree','-r','--name-only',BASE,'rust/src'],text=True).splitlines()+['rust/Cargo.toml']:
   self.assertEqual(without_release_fifo(f,(ROOT/f).read_text()),subprocess.check_output(['git','show',BASE+':'+f],text=True),f)
 def test_no_new_transport_io_or_authority(self):
  s=(ROOT/'rust/src/qcom_fifo_efs_pair.rs').read_text()
  for bad in ['.read_rx_at(','.publish_next(','.queue_tftp_response(','.revalidate(','.write_tx(','.observe(', 'unsafe']:self.assertNotIn(bad,s)
  for expected in ['r.diagnostic_reservation()==w.reservation','flags&32==0','word(&self.ring.record,4)==w.intent','r.published','let end=','for w in']:self.assertIn(expected,s)
if __name__=='__main__':unittest.main()
