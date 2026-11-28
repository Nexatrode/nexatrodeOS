from pathlib import Path
import re,subprocess,unittest
ROOT=Path(__file__).resolve().parents[1];BASE='5410bce2'
def without_ruleset_rx(path,s):
 from sunfish_service_inventory_source_test import without_service_inventory
 s=without_service_inventory(path,s)
 s=re.sub(r'/\* RULESET_RX_BEGIN \*/\n.*?/\* RULESET_RX_END \*/\n','',s,flags=re.S)
 if path=='rust/Cargo.toml':s=s.replace('sunfish-ruleset-queued-rx = ["sunfish-ruleset-queued-turn"]\n','')
 if path=='rust/src/qcom_owner_ruleset_queued.rs':
  s=s.replace('  let result=self.adapter.publish_ruleset_error_turn(self.generation,&mut t.writer);\n  if let Err(error)=result{return Err(self.stop(error.into()));}', '  if let Err(error)=self.adapter.publish_ruleset_error_turn(self.generation,&mut t.writer){return Err(self.stop(error.into()));}')
 return s
class Boundary(unittest.TestCase):
 def test_exact_parent_outside_observation(self):
  for f in subprocess.check_output(['git','ls-tree','-r','--name-only',BASE,'rust/src'],text=True).splitlines()+['rust/Cargo.toml']:
   self.assertEqual(without_ruleset_rx(f,(ROOT/f).read_text()),subprocess.check_output(['git','show',BASE+':'+f],text=True),f)
 def test_observer_cannot_read_or_publish_transport(self):
  s=(ROOT/'rust/src/qcom_fifo_ruleset_queued_rx.rs').read_text()
  for bad in ['.sample(','.peek(','.read_rx(','.write_checked(','.ingest(','.publish_next(','.retire(','.session.','unsafe']:self.assertNotIn(bad,s)
  self.assertIn('self.total>=64',s);self.assertIn('self.events.copy_within(5..12,4)',s)
 def test_reset_and_exact_arm_are_not_missing(self):
  s=(ROOT/'rust/src/qcom_glink_fifo.rs').read_text();reset=s[s.index('pub fn reset_after_transport_reset'):];self.assertIn('self.ruleset_rx=Default::default()',reset)
  s=(ROOT/'rust/src/qcom_owner_ruleset_queued.rs').read_text();self.assertIn('self.adapter.arm_ruleset_queued_rx(rx_index)',s);self.assertIn('self.adapter.arm_ruleset_queued_rx(None)',s)
if __name__=='__main__':unittest.main()
