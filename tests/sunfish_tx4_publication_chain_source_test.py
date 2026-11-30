from pathlib import Path
import re,subprocess,unittest
ROOT=Path(__file__).resolve().parents[1];BASE='2462e46e'
def without_tx4_publication_chain(path,s):
 from sunfish_tx4_reuse_ack_source_test import without_reuse_ack
 s=without_reuse_ack(path,s)
 s=re.sub(r'/\* TX4_PUBLICATION_CHAIN_BEGIN \*/\n.*?/\* TX4_PUBLICATION_CHAIN_END \*/\n','',s,flags=re.S)
 return re.sub(r'# TX4_PUBLICATION_CHAIN_BEGIN\n.*?# TX4_PUBLICATION_CHAIN_END\n','',s,flags=re.S)
class Boundary(unittest.TestCase):
 def test_exact_parent_sources_and_old_rust_fixtures(self):
  for f in subprocess.check_output(['git','ls-tree','-r','--name-only',BASE,'rust/src','rust/Cargo.toml','tests'],text=True).splitlines():
   if f.startswith('tests/')and not f.endswith('.rs'):continue
   self.assertEqual(without_tx4_publication_chain(f,(ROOT/f).read_text()),subprocess.check_output(['git','show',BASE+':'+f],text=True),f)
if __name__=='__main__':unittest.main()
