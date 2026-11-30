# SPDX-License-Identifier: BSD-2-Clause
import unittest
from acceptance import require_evidence,INLINE_KEYS,HISTORY_KEYS,FOCUS_KEYS,SCANOUT_KEYS
class Acceptance(unittest.TestCase):
 def valid(self):
  return dict(passed=True,development=False,checks=['checked']*32,inline_style=dict.fromkeys(INLINE_KEYS,True),history=dict.fromkeys(HISTORY_KEYS,True),focus=dict.fromkeys(FOCUS_KEYS,True),scanout_sha256=dict.fromkeys(SCANOUT_KEYS,'0'*64))
 def test_complete_evidence(self):require_evidence(self.valid())
 def test_missing_inline_item(self):
  value=self.valid();value['inline_style'].pop(next(iter(INLINE_KEYS)))
  with self.assertRaises(AssertionError):require_evidence(value)
 def test_missing_scanout(self):
  value=self.valid();value['scanout_sha256'].pop(next(iter(SCANOUT_KEYS)))
  with self.assertRaises(AssertionError):require_evidence(value)
 def test_one_flag_empty_scanout_is_not_evidence(self):
  value=self.valid();value['inline_style']={'static_attribute':True};value['scanout_sha256']={}
  with self.assertRaises(AssertionError):require_evidence(value)
 def test_missing_history_or_focus(self):
  for group in ('history','focus'):
   with self.subTest(group=group):
    value=self.valid();value[group].pop(next(iter(value[group])))
    with self.assertRaises(AssertionError):require_evidence(value)
if __name__=='__main__':unittest.main()
