from pathlib import Path
import re,subprocess,unittest
ROOT=Path(__file__).resolve().parents[1];BASE='e093b7bd'
from sunfish_tx4_publication_window_source_test import without_tx4_window
def without_ledger(path,s):
 s=without_tx4_window(path,s)
 s=re.sub(r'/\* ELF_ADMISSION_LEDGER_BEGIN \*/\n.*?/\* ELF_ADMISSION_LEDGER_END \*/\n','',s,flags=re.S)
 if path=='rust/Cargo.toml':s=s.replace('sunfish-elf-admission-ledger = ["sunfish-elf-release-fifo"]\n','')
 return s
class Boundary(unittest.TestCase):
 def test_parent_unchanged_outside_passive_ledger(self):
  for f in subprocess.check_output(['git','ls-tree','-r','--name-only',BASE,'rust/src'],text=True).splitlines()+['rust/Cargo.toml']:
   self.assertEqual(without_ledger(f,(ROOT/f).read_text()),subprocess.check_output(['git','show',BASE+':'+f],text=True),f)
 def test_ledger_has_no_transport_or_clock_authority(self):
  s=(ROOT/'rust/src/qcom_elf_admission_ledger.rs').read_text()
  for bad in ['.read_rx_at(','.publish_next(','.queue_', '.revalidate(','.write_tx(','.observe(', 'unsafe', 'clock', 'Io>']:self.assertNotIn(bad,s)
  self.assertIn('copy_within(5..8,4)',s);self.assertIn('saturating_add(1)',s)
if __name__=='__main__':unittest.main()
