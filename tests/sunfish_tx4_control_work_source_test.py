from pathlib import Path
import re,subprocess,unittest
ROOT=Path(__file__).resolve().parents[1];BASE='d5cfef812123bd6458e99556f6783f06fce67b2d'
from sunfish_tx4_elf_writer_source_test import without_elf_writer
def without_control_work(path,s):
 s=without_elf_writer(path,s)
 if path in ["tests/sunfish_registry_prearm_fixture.rs","tests/sunfish_glink_fifo_test.rs"]:
  s=re.sub(r"\n/\* TX4_CONTROL_WORK_BEGIN \*/\n.*?/\* TX4_CONTROL_WORK_END \*/\n","",s,flags=re.S)
 s=re.sub(r'/\* TX4_CONTROL_WORK_BEGIN \*/\n.*?/\* TX4_CONTROL_WORK_END \*/\n','',s,flags=re.S)
 if path=='rust/Cargo.toml':s=s.replace('sunfish-tx4-control-work = ["sunfish-efs-receipt-cost-window"]\n','')
 return s
class Boundary(unittest.TestCase):
 def test_exact_parent_outside_observation(self):
  files=subprocess.check_output(['git','ls-tree','-r','--name-only',BASE,'rust/src','tests'],text=True).splitlines()
  for f in [n for n in files if n.endswith('.rs')]+['rust/Cargo.toml']:
   self.assertEqual(without_control_work(f,(ROOT/f).read_text()),subprocess.check_output(['git','show',BASE+':'+f],text=True),f)
 def test_no_transport_authority_in_trace(self):
  s=(ROOT/'rust/src/qcom_tx4_control_work.rs').read_text()
  for x in ['unsafe','.read_rx(','.write_tx(','.sample(','.observe(','.queue_reply(','.publish_next(']:self.assertNotIn(x,s[:s.index('#[cfg(test)]')])
  self.assertIn('registry_control_work_state(&w.handle)',s);self.assertIn('self.session.registry_prearm_queue_matches(&handle)',s)
if __name__=='__main__':unittest.main()
