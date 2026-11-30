from pathlib import Path
import re,subprocess,unittest
from sunfish_efs_close_fifo_source_test import without_efs_close
ROOT=Path(__file__).resolve().parents[1];BASE='3a6330bcd54f4bc6269d31125f7d9f9339ef8368'
def without_admission_receipts(path,s):
 s=without_efs_close(path,s)
 s=re.sub(r'/\* ELF_ADMISSION_RECEIPTS_BEGIN \*/\n.*?/\* ELF_ADMISSION_RECEIPTS_END \*/\n','',s,flags=re.S)
 if path=='rust/Cargo.toml':s=s.replace('sunfish-elf-admission-receipts = ["sunfish-tx4-elf-writer"]\n','')
 return s
class Boundary(unittest.TestCase):
 def test_exact_parent_protocol_and_capture(self):
  for f in subprocess.check_output(['git','ls-tree','-r','--name-only',BASE,'rust/src'],text=True).splitlines()+['rust/Cargo.toml']:
   self.assertEqual(without_admission_receipts(f,(ROOT/f).read_text()),subprocess.check_output(['git','show',BASE+':'+f],text=True),f)
 def test_no_new_observation_or_policy(self):
  s=(ROOT/'rust/src/pixel_mpss_elf_admission_receipts.rs').read_text()
  for bad in ['unsafe','.sample(','.observe(','.read_rx(','.publish_next(','.queue_', 'clock()', '.show_elf_']:
   self.assertNotIn(bad,s)
  self.assertIn('r.diagnostic_reservation()==f.reservation',s)
  self.assertIn('for snap in 0..2{for i in 0..8',s)
if __name__=='__main__':unittest.main()
