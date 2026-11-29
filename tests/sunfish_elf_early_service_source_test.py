from pathlib import Path
import re,subprocess,unittest
ROOT=Path(__file__).resolve().parents[1];BASE='17f15b3c'
from sunfish_elf_queued_writer_source_test import without_queued_writer
def without_early(path,s):
 s=without_queued_writer(path,s)
 s=re.sub(r'/\* ELF_EARLY_SERVICE_BEGIN \*/\n.*?/\* ELF_EARLY_SERVICE_END \*/\n','',s,flags=re.S)
 if path=='rust/Cargo.toml':s=s.replace('sunfish-elf-early-service = ["sunfish-elf-full-rx-turn"]\n','')
 return s
class Boundary(unittest.TestCase):
 def test_exact_parent_outside_opt_in_handoff(self):
  for f in subprocess.check_output(['git','ls-tree','-r','--name-only',BASE,'rust/src'],text=True).splitlines()+['rust/Cargo.toml']:
   self.assertEqual(without_early(f,(ROOT/f).read_text()),subprocess.check_output(['git','show',BASE+':'+f],text=True),f)
 def test_handoff_after_checked_writer_without_direct_io(self):
  s=(ROOT/'rust/src/qcom_modem_owner.rs').read_text();start=s.index('// Finish the ordinary checked RX/writer iteration');end=s.index('/* ELF_EARLY_SERVICE_END */',start);b=s[start:end]
  for x in ['self.elf_receive_taken=true','self.elf_lookup_handle==Some(h)','self.requests.contains(&Some(h))','break;']:self.assertIn(x,b)
  for x in ['revalidate','poll_receive','publish_next','unsafe','clock','trace.']:self.assertNotIn(x,b)
  self.assertGreater(start,s.index('let tx_progress = matches!'));self.assertLess(start,s.index('if !rx_progress && !tx_progress'))
if __name__=='__main__':unittest.main()
