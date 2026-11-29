from pathlib import Path
import re,subprocess,unittest
from sunfish_elf_admission_receipts_source_test import without_admission_receipts
ROOT=Path(__file__).resolve().parents[1];BASE='b2a3871e293d9eef0755f1bd6162c734f1a818ac'
def without_elf_writer(path,s):
 s=without_admission_receipts(path,s)
 s=re.sub(r'/\* TX4_ELF_WRITER_BEGIN \*/\n.*?/\* TX4_ELF_WRITER_END \*/\n','',s,flags=re.S)
 if path=='rust/Cargo.toml':s=s.replace('sunfish-tx4-elf-writer = ["sunfish-tx4-control-work"]\n','')
 return s
class Boundary(unittest.TestCase):
 def test_exact_parent_protocol_and_capture(self):
  for f in subprocess.check_output(['git','ls-tree','-r','--name-only',BASE,'rust/src'],text=True).splitlines()+['rust/Cargo.toml']:
   self.assertEqual(without_elf_writer(f,(ROOT/f).read_text()),subprocess.check_output(['git','show',BASE+':'+f],text=True),f)
 def test_no_new_observation_or_policy(self):
  s=(ROOT/'rust/src/pixel_mpss_tx4_elf_writer.rs').read_text()
  for bad in ['unsafe','.sample(','.observe(','.read_rx(','.publish_next(','.queue_', 'clock()', '.show_tx4_control_work(','.show_elf_queued_writer(']:self.assertNotIn(bad,s)
  self.assertIn('w.finished&&w.omitted==0&&count<=8',s);self.assertIn('writer.and_then(|w|w.publication)',s)
if __name__=='__main__':unittest.main()
