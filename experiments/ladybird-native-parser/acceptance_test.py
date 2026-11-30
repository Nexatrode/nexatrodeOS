# SPDX-License-Identifier: BSD-2-Clause
"""Exercise the publishing boundary with complete ancestor evidence and mutations."""
import copy,json,unittest
from acceptance import KEYS,SCANS,require_evidence
from prepare import BASE
def candidate():
 boot=copy.deepcopy(json.loads((BASE/'validation.json').read_text())['boots'][0])
 boot['parser']={key:True for key in KEYS}
 boot['scanout_sha256'].update({key:'0'*64 for key in SCANS})
 return boot
class Acceptance(unittest.TestCase):
 def test_complete_ancestor_and_parser_evidence(self):require_evidence(candidate())
 def test_focused_runs_cannot_publish(self):
  b=candidate();b['development']=True
  with self.assertRaises(AssertionError):require_evidence(b)
 def test_each_parser_failure_is_required(self):
  for key in KEYS:
   b=candidate();b['parser'][key]=False
   with self.subTest(key=key),self.assertRaises(AssertionError):require_evidence(b)
 def test_each_parser_observation_is_required(self):
  for key in KEYS:
   b=candidate();del b['parser'][key]
   with self.subTest(key=key),self.assertRaises(AssertionError):require_evidence(b)
 def test_actual_frame_is_required(self):
  for key in SCANS:
   b=candidate();del b['scanout_sha256'][key]
   with self.subTest(key=key),self.assertRaises(AssertionError):require_evidence(b)
 def test_history_and_inline_regressions_remain_required(self):
  for group in ('history','focus','inline_scripts','inline_review'):
   b=candidate();b[group][next(iter(b[group]))]=False
   with self.subTest(group=group),self.assertRaises(AssertionError):require_evidence(b)
if __name__=='__main__':unittest.main()
