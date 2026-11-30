# SPDX-License-Identifier: BSD-2-Clause
import importlib.util,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
class Evidence(unittest.TestCase):
 def api(self):
  path=HERE/'acceptance.py';self.assertTrue(path.exists(),'native flex evidence gate missing')
  spec=importlib.util.spec_from_file_location('flex_acceptance_under_test',path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
 def complete(self,m):
  return dict(passed=True,development=False,checks=['interaction']*58,inline_style={k:True for k in m.parent.INLINE_KEYS},history={k:True for k in m.parent.HISTORY_KEYS},focus={k:True for k in m.parent.FOCUS_KEYS},flex={k:True for k in m.FLEX_KEYS},scanout_sha256={k:'a'*64 for k in m.SCANOUT_KEYS|m.parent.SCANOUT_KEYS})
 def test_complete(self):
  m=self.api();m.require_evidence(self.complete(m))
 def test_missing_flex_result(self):
  m=self.api();v=self.complete(m);del v['flex']['shrink']
  with self.assertRaises(AssertionError):m.require_evidence(v)
 def test_failing_flex_result(self):
  m=self.api();v=self.complete(m);v['flex']['depth_recovery']=False
  with self.assertRaises(AssertionError):m.require_evidence(v)
 def test_missing_scanout(self):
  m=self.api();v=self.complete(m);del v['scanout_sha256']['flex-rewrap']
  with self.assertRaises(AssertionError):m.require_evidence(v)
 def test_incomplete_parent_or_development(self):
  m=self.api();v=self.complete(m);v['history'].clear()
  with self.assertRaises(AssertionError):m.require_evidence(v)
  v=self.complete(m);v['development']=True
  with self.assertRaises(AssertionError):m.require_evidence(v)
if __name__=='__main__':unittest.main()
