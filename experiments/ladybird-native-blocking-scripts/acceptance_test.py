# SPDX-License-Identifier: BSD-2-Clause
"""Do not publish partial/focused runs or weakened inherited evidence."""
import copy,json,unittest
from acceptance import KEYS,SCANS,require_evidence
from prepare import BASE
def candidate():
 b=copy.deepcopy(json.loads((BASE/'validation.json').read_text())['boots'][0]);b['blocking']={k:True for k in KEYS}
 b['scanout_sha256'].update({'blocking-'+k:'0'*64 for k in SCANS});b['blocking_input_ms']=50.;b['blocking_eof_style_pixels']=2000;return b
class Acceptance(unittest.TestCase):
 def test_complete_evidence(self):require_evidence(candidate())
 def test_development_cannot_publish(self):
  b=candidate();b['development']=True
  with self.assertRaises(AssertionError):require_evidence(b)
 def test_every_failure_rejected(self):
  for key in KEYS:
   b=candidate();b['blocking'][key]=False
   with self.subTest(key=key),self.assertRaises(AssertionError):require_evidence(b)
 def test_missing_observation_rejected(self):
  for key in KEYS:
   b=candidate();del b['blocking'][key]
   with self.subTest(key=key),self.assertRaises(AssertionError):require_evidence(b)
 def test_every_scanout_required(self):
  for key in SCANS:
   b=candidate();del b['scanout_sha256']['blocking-'+key]
   with self.subTest(key=key),self.assertRaises(AssertionError):require_evidence(b)
 def test_inherited_failures_still_rejected(self):
  for group in ('parser','history','focus','inline_scripts','inline_review'):
   b=candidate();b[group][next(iter(b[group]))]=False
   with self.subTest(group=group),self.assertRaises(AssertionError):require_evidence(b)
 def test_input_measurement_must_be_finite_and_positive(self):
  for value in (None,True,0,-1,float('nan'),float('inf')):
   b=candidate();b['blocking_input_ms']=value
   with self.subTest(value=value),self.assertRaises(AssertionError):require_evidence(b)
 def test_eof_pixels_required(self):
  for value in (None,True,0,1000):
   b=candidate();b['blocking_eof_style_pixels']=value
   with self.subTest(value=value),self.assertRaises(AssertionError):require_evidence(b)
if __name__=='__main__':unittest.main()
