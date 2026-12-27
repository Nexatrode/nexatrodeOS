# SPDX-License-Identifier: BSD-2-Clause
import copy,json,unittest
from acceptance import KEYS,SCANS,require_evidence
from prepare import BASE
def candidate():
 b=copy.deepcopy(json.loads((BASE/'validation.json').read_text())['boots'][0]);b['fragments'].update({k:True for k in KEYS});b['scanout_sha256'].update({'fragment-'+s:'0'*64 for s in SCANS});return b
class Acceptance(unittest.TestCase):
 def test_complete(self):require_evidence(candidate())
 def test_focused_rejected(self):
  b=candidate();b['development']=True
  with self.assertRaises(AssertionError):require_evidence(b)
 def test_failure_rejected(self):
  for k in KEYS:
   b=candidate();b['fragments'][k]=False
   with self.subTest(key=k),self.assertRaises(AssertionError):require_evidence(b)
 def test_missing_rejected(self):
  for k in KEYS:
   b=candidate();del b['fragments'][k]
   with self.subTest(key=k),self.assertRaises(AssertionError):require_evidence(b)
 def test_scanouts_required(self):
  for k in SCANS:
   b=candidate();del b['scanout_sha256']['fragment-'+k]
   with self.subTest(key=k),self.assertRaises(AssertionError):require_evidence(b)
 def test_inherited_failures_rejected(self):
  for group in ('completion','blocking','parser','history','focus','inline_scripts','inline_review'):
   b=candidate();b[group][next(iter(b[group]))]=False
   with self.subTest(group=group),self.assertRaises(AssertionError):require_evidence(b)
if __name__=='__main__':unittest.main()
