from pathlib import Path
import re,subprocess,unittest
ROOT=Path(__file__).resolve().parents[1];BASE='8a7f37ba'
def without_admission_rx(path,s):
 from sunfish_elf_tx4_io_source_test import without_tx4_io
 s=without_tx4_io(path,s)
 s=re.sub(r'/\* ELF_ADMISSION_RX_WORK_BEGIN \*/\n.*?/\* ELF_ADMISSION_RX_WORK_END \*/\n','',s,flags=re.S)
 if path=='rust/Cargo.toml':s=s.replace('sunfish-elf-admission-rx-work = ["sunfish-elf-writer-receipt"]\n','')
 return s
class Boundary(unittest.TestCase):
 def test_exact_parent_sources_and_old_rust_fixtures(self):
  for f in subprocess.check_output(['git','ls-tree','-r','--name-only',BASE,'rust/src','rust/Cargo.toml','tests'],text=True).splitlines():
   if f.startswith('tests/')and not f.endswith('.rs'):continue
   self.assertEqual(without_admission_rx(f,(ROOT/f).read_text()),subprocess.check_output(['git','show',BASE+':'+f],text=True),f)
if __name__=='__main__':unittest.main()
