from pathlib import Path
import re,subprocess,unittest
ROOT=Path(__file__).resolve().parents[1];BASE='8e9f5fa9'
def without_ruleset_queued(path,s):
 from sunfish_ruleset_queued_rx_source_test import without_ruleset_rx
 s=without_ruleset_rx(path,s)
 s=re.sub(r'/\* RULESET_QUEUED_BEGIN \*/\n.*?/\* RULESET_QUEUED_END \*/\n\n?','',s,flags=re.S)
 if path=='rust/Cargo.toml':s=s.replace('sunfish-ruleset-queued-turn = ["sunfish-ruleset-reply-schedule"]\n','')
 return s
class Boundary(unittest.TestCase):
 def test_only_narrow_owner_policy_and_display_increment(self):
  for f in subprocess.check_output(['git','ls-tree','-r','--name-only',BASE,'rust/src'],text=True).splitlines()+['rust/Cargo.toml']:
   self.assertEqual(without_ruleset_queued(f,(ROOT/f).read_text()),subprocess.check_output(['git','show',BASE+':'+f],text=True),f)
 def test_no_diagnostic_or_clock_drives_policy(self):
  s=(ROOT/'rust/src/qcom_owner_ruleset_queued.rs').read_text();policy=s[s.index(' pub(super) fn publish_later_ruleset_turn'):]
  for bad in ['startup_prerequisites','ruleset_schedule','clock','first_ready','record_sequence','queue_tftp_response','retire','unsafe']:self.assertNotIn(bad,policy)
  for good in ['targets[1..]','t.handle==handle&&t.peer==peer&&!t.closed&&!t.spent','t.spent=true;','publish_ruleset_error_turn']:self.assertIn(good,policy)
if __name__=='__main__':unittest.main()
