from pathlib import Path
import re,subprocess,unittest
ROOT=Path(__file__).resolve().parents[1];BASE='92d519232606e3f9a070913bbd4a8a6494581a85'
def without_efs_close(path,s):
 from sunfish_elf_bounded_reserve_source_test import without_elf_reserve
 s=without_elf_reserve(path,s)
 s=re.sub(r'/\* EFS_CLOSE_FIFO_BEGIN \*/\n.*?/\* EFS_CLOSE_FIFO_END \*/\n','',s,flags=re.S)
 if path=='rust/Cargo.toml':s=s.replace('sunfish-efs-close-fifo = ["sunfish-elf-admission-receipts"]\n','')
 return s
class Boundary(unittest.TestCase):
 def compare(self,folder):
  for f in subprocess.check_output(['git','ls-tree','-r','--name-only',BASE,folder],text=True).splitlines():
   if folder=='tests'and not f.endswith('.rs'):continue
   self.assertEqual(without_efs_close(f,(ROOT/f).read_text()),subprocess.check_output(['git','show',BASE+':'+f],text=True),f)
 def test_existing_runtime_protocol_and_capture_recover_exactly(self):
  self.compare('rust/src');self.assertEqual(without_efs_close('rust/Cargo.toml',(ROOT/'rust/Cargo.toml').read_text()),subprocess.check_output(['git','show',BASE+':rust/Cargo.toml'],text=True))
 def test_prior_protocol_fixtures_recover_exactly_with_new_observer_disabled(self):self.compare('tests')
if __name__=='__main__':unittest.main()
