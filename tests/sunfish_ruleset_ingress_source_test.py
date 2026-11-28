from pathlib import Path
import re,subprocess,unittest
ROOT=Path(__file__).resolve().parents[1];BASE='20b0de3e'
LEGACY='let bounds=if cached{None}else{self.ring.rx_bytes.and_then(|length|self.ring.registration_rx.as_ref().and_then(|w|w.bounds(ring_distance(self.ring.words[2],self.ring.words[3],length),size)))};'
REPAIRED='let bounds=None; // RULESET_INGRESS_REPAIRED: frozen legacy history is not an arrival source.'
def without_ruleset_ingress(path,s):
 from sunfish_ruleset_schedule_source_test import without_ruleset_schedule
 s=without_ruleset_schedule(path,s)
 s=re.sub(r'/\* RULESET_INGRESS_BEGIN \*/\n.*?/\* RULESET_INGRESS_END \*/\n\n?','',s,flags=re.S)
 if path=='rust/Cargo.toml':s=s.replace('sunfish-ruleset-ingress-window = ["sunfish-ruleset-control-window"]\n','')
 if path=='rust/src/qcom_fifo_ruleset_control.rs':s=s.replace(REPAIRED,LEGACY)
 return s
class Boundary(unittest.TestCase):
 def test_parent_execution_exact_outside_observation_and_explicit_legacy_repair(self):
  for f in subprocess.check_output(['git','ls-tree','-r','--name-only',BASE,'rust/src'],text=True).splitlines()+['rust/Cargo.toml']:
   self.assertEqual(without_ruleset_ingress(f,(ROOT/f).read_text()),subprocess.check_output(['git','show',BASE+':'+f],text=True),f)
 def test_live_history_and_identity_have_no_protocol_authority(self):
  s=(ROOT/'rust/src/qcom_fifo_ruleset_ingress.rs').read_text()
  for bad in ['self.ring.sample(','.read_rx_at(','.publish_next(','.queue_tftp','self.session.ingest','unsafe']:self.assertNotIn(bad,s)
  for part in ['self.pending||self.checked_head!=Some(peer_head)','before[n].is_some()','q.handle==r.observation_handle()','if cached{None}','self.totals.delta(s.work)?','self.pending=true','self.pending=false']:self.assertIn(part,s)
  old=(ROOT/'rust/src/qcom_fifo_ruleset_control.rs').read_text();self.assertIn(REPAIRED,old);self.assertNotIn(LEGACY,old)
  p=(ROOT/'rust/src/pixel_mpss_ruleset_ingress.rs').read_text()
  for bad in ['&mut','unsafe','with_io','clock()','publish_next']:self.assertNotIn(bad,p)
  self.assertIn('q.record.is_some()&&q.record==',p)
if __name__=='__main__':unittest.main()
