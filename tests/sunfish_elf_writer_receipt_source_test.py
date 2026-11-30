from pathlib import Path
import re,subprocess,unittest
ROOT=Path(__file__).resolve().parents[1];BASE='5d54df43'
from sunfish_elf_admission_rx_source_test import without_admission_rx
def without_writer_receipt(path,s):
 s=without_admission_rx(path,s)
 s=re.sub(r'/\* ELF_WRITER_RECEIPT_BEGIN \*/\n.*?/\* ELF_WRITER_RECEIPT_END \*/\n','',s,flags=re.S)
 if path=='rust/Cargo.toml':s=s.replace('sunfish-elf-writer-receipt = ["sunfish-elf-bounded-reserve"]\n','')
 return s
class SourceBoundary(unittest.TestCase):
 def test_parent_runtime_and_fixtures_recover_exactly(self):
  paths=subprocess.check_output(['git','ls-tree','-r','--name-only',BASE,'rust/src','rust/Cargo.toml','tests'],text=True).splitlines()
  for f in paths:
   if f.startswith('tests/')and not f.endswith('.rs'):continue
   self.assertEqual(without_writer_receipt(f,(ROOT/f).read_text()),subprocess.check_output(['git','show',BASE+':'+f],text=True),f)
if __name__=='__main__':unittest.main()
