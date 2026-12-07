"""Exact immediate-parent recovery; the new leaf has no hidden dependencies."""
from pathlib import Path
import io,re,subprocess,tarfile,tomllib,unittest
ROOT=Path(__file__).resolve().parents[1]
BASE='67d9c2d7f7c9c16cfe7678fd69631efe177456eb'
def inverse(s):
 for pat in [r'/\* ELF_FULL_OUTCOME_BEGIN \*/\n.*?/\* ELF_FULL_OUTCOME_END \*/\n',r'# ELF_FULL_OUTCOME_BEGIN\n.*?# ELF_FULL_OUTCOME_END\n']:s=re.sub(pat,'',s,flags=re.S)
 return s
class Source(unittest.TestCase):
 def test_parent_recovery(self):
  with tarfile.open(fileobj=io.BytesIO(subprocess.check_output(['git','archive',BASE,'rust','tests'])))as a:
   for e in a.getmembers():
    if e.isfile()and(e.name.endswith('.rs')or e.name=='rust/Cargo.toml'):self.assertEqual(inverse((ROOT/e.name).read_text()),a.extractfile(e).read().decode(),e.name)
  for n in ['rust/src/pixel_mpss_elf_full_control_outcome.rs']:self.assertEqual(inverse((ROOT/n).read_text()),'')
 def test_leaf(self):self.assertEqual(tomllib.loads((ROOT/'rust/Cargo.toml').read_text())['features']['sunfish-elf-full-control-outcome'],['sunfish-elf-queued-turn-outcome'])
if __name__=='__main__':unittest.main()
