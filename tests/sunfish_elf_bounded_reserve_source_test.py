from pathlib import Path
import re,subprocess,unittest
ROOT=Path(__file__).resolve().parents[1];BASE='2293f42d5fd7f0767217153cbf1750a467c2cda3'
from sunfish_elf_writer_receipt_source_test import without_writer_receipt
def without_elf_reserve(path,s):
 s=without_writer_receipt(path,s)
 s=re.sub(r'/\* ELF_BOUNDED_RESERVE_BEGIN \*/\n.*?/\* ELF_BOUNDED_RESERVE_END \*/\n','',s,flags=re.S)
 if path=='rust/Cargo.toml':s=s.replace('sunfish-elf-bounded-reserve = ["sunfish-efs-close-fifo"]\n','')
 return s
class Boundary(unittest.TestCase):
 def test_parent_runtime_and_transport_recover_exactly(self):
  for f in subprocess.check_output(['git','ls-tree','-r','--name-only',BASE,'rust/src','rust/Cargo.toml'],text=True).splitlines():
   self.assertEqual(without_elf_reserve(f,(ROOT/f).read_text()),subprocess.check_output(['git','show',BASE+':'+f],text=True),f)
 def test_parent_rust_fixtures_recover_exactly(self):
  for f in subprocess.check_output(['git','ls-tree','-r','--name-only',BASE,'tests'],text=True).splitlines():
   if f.endswith('.rs'):self.assertEqual(without_elf_reserve(f,(ROOT/f).read_text()),subprocess.check_output(['git','show',BASE+':'+f],text=True),f)
if __name__=='__main__':unittest.main()
