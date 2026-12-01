from pathlib import Path
import re,subprocess,unittest
from sunfish_ordinary_rx_source_test import without_ordinary
ROOT=Path(__file__).resolve().parents[1];BASE='2291ede9'
def without_reuse_cycle(path,s):
 s=without_ordinary(path,s)
 s=re.sub(r'/\* REUSE_CYCLE_IO_BEGIN \*/\n.*?/\* REUSE_CYCLE_IO_END \*/\n','',s,flags=re.S)
 return re.sub(r'# REUSE_CYCLE_IO_BEGIN\n.*?# REUSE_CYCLE_IO_END\n','',s,flags=re.S)
class Boundary(unittest.TestCase):
 def test_exact_parent_sources_and_rust_fixtures(self):
  for f in subprocess.check_output(['git','ls-tree','-r','--name-only',BASE,'rust/src','rust/Cargo.toml','tests'],text=True).splitlines():
   if f.startswith('tests/')and not f.endswith('.rs'):continue
   self.assertEqual(without_reuse_cycle(f,(ROOT/f).read_text()),subprocess.check_output(['git','show',BASE+':'+f],text=True),f)
if __name__=='__main__':unittest.main()
