from pathlib import Path
import re,subprocess,unittest
ROOT=Path(__file__).resolve().parents[1];BASE='1d80e8a9'
def without_ruleset_schedule(path,s):
 from sunfish_ruleset_queued_source_test import without_ruleset_queued
 s=without_ruleset_queued(path,s)
 s=re.sub(r'/\* RULESET_SCHEDULE_BEGIN \*/\n.*?/\* RULESET_SCHEDULE_END \*/\n\n?','',s,flags=re.S)
 if path=='rust/Cargo.toml':s=s.replace('sunfish-ruleset-reply-schedule = ["sunfish-ruleset-ingress-window"]\n','')
 return s
class Boundary(unittest.TestCase):
 def test_parent_execution_exact_outside_observer(self):
  for f in subprocess.check_output(['git','ls-tree','-r','--name-only',BASE,'rust/src'],text=True).splitlines()+['rust/Cargo.toml']:
   self.assertEqual(without_ruleset_schedule(f,(ROOT/f).read_text()),subprocess.check_output(['git','show',BASE+':'+f],text=True),f)
 def test_observer_has_no_authority(self):
  s=(ROOT/'rust/src/qcom_ruleset_schedule.rs').read_text()
  for bad in ['.publish_next(','.queue_tftp','.sample(','.revalidate(','.read_rx_at(','unsafe']:self.assertNotIn(bad,s)
  for good in ['matches_tx(&r','w.handle!=Some(r.handle)','if result==1','w.pending.take()','r.flags&16==0']:self.assertIn(good,s)
  panel=(ROOT/'rust/src/pixel_mpss_ruleset_schedule.rs').read_text()
  for bad in ['&mut','unsafe','with_io','clock()','publish_next','queue_response']:self.assertNotIn(bad,panel)
  self.assertIn('q.matches_read(&r)',panel)
if __name__=='__main__':unittest.main()
