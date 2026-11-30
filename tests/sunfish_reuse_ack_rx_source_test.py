from pathlib import Path
import re,subprocess,unittest
ROOT=Path(__file__).resolve().parents[1];BASE='8b555d57'
def without_reuse_ack_rx(path,s):
 from sunfish_reuse_cycle_source_test import without_reuse_cycle
 s=without_reuse_cycle(path,s)
 s=re.sub(r'/\* REUSE_ACK_RX_BEGIN \*/\n.*?/\* REUSE_ACK_RX_END \*/\n','',s,flags=re.S)
 return re.sub(r'# REUSE_ACK_RX_BEGIN\n.*?# REUSE_ACK_RX_END\n','',s,flags=re.S)
class Boundary(unittest.TestCase):
 def test_exact_parent_sources_and_rust_fixtures(self):
  for f in subprocess.check_output(['git','ls-tree','-r','--name-only',BASE,'rust/src','rust/Cargo.toml','tests'],text=True).splitlines():
   if f.startswith('tests/')and not f.endswith('.rs'):continue
   self.assertEqual(without_reuse_ack_rx(f,(ROOT/f).read_text()),subprocess.check_output(['git','show',BASE+':'+f],text=True),f)
if __name__=='__main__':unittest.main()
