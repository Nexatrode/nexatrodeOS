# SPDX-License-Identifier: BSD-2-Clause
import importlib.util,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent
class Evidence(unittest.TestCase):
 def api(self):
  p=HERE/'acceptance.py';self.assertTrue(p.exists(),'controls evidence gate missing');s=importlib.util.spec_from_file_location('controls_acceptance_under_test',p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
 def complete(self,m):
  a=m.parent.parent
  return dict(passed=True,development=False,checks=['interaction']*80,inline_style={k:True for k in a.INLINE_KEYS},history={k:True for k in a.HISTORY_KEYS},focus={k:True for k in a.FOCUS_KEYS},flex={k:True for k in m.parent.FLEX_KEYS},controls={k:True for k in m.CONTROL_KEYS},raster_work=dict(calls=4200,culled=4095,bitmaps=1,bitmap_pixels=24000,pixels=1024),scanout_sha256={k:'a'*64 for k in m.SCANOUT_KEYS|m.parent.SCANOUT_KEYS|a.SCANOUT_KEYS})
 def test_complete(self):
  m=self.api();m.require_evidence(self.complete(m))
 def test_missing_control_result(self):
  m=self.api();v=self.complete(m);del v['controls']['size_api']
  with self.assertRaises(AssertionError):m.require_evidence(v)
 def test_false_control_result(self):
  m=self.api();v=self.complete(m);v['controls']['font_bounds']=False
  with self.assertRaises(AssertionError):m.require_evidence(v)
 def test_missing_scanout(self):
  m=self.api();v=self.complete(m);del v['scanout_sha256']['controls-clip']
  with self.assertRaises(AssertionError):m.require_evidence(v)
 def test_constraints_evidence_required(self):
  m=self.api();v=self.complete(m);v['controls'].pop('min_max_constraints',None)
  with self.assertRaises(AssertionError):m.require_evidence(v)
  v=self.complete(m);v['scanout_sha256'].pop('controls-limits',None)
  with self.assertRaises(AssertionError):m.require_evidence(v)
 def test_raster_work_evidence_required(self):
  m=self.api();v=self.complete(m);v['controls'].pop('raster_work_bounded',None)
  with self.assertRaises(AssertionError):m.require_evidence(v)
  v=self.complete(m);v['scanout_sha256'].pop('controls-work',None)
  with self.assertRaises(AssertionError):m.require_evidence(v)
 def test_raster_work_budget_is_enforced(self):
  m=self.api()
  for key,value in (('bitmaps',129),('bitmap_pixels',1000001),('pixels',100001),('calls',0)):
   v=self.complete(m);v['raster_work'][key]=value
   with self.assertRaises(AssertionError):m.require_evidence(v)
 def test_incomplete_parent_and_development(self):
  m=self.api();v=self.complete(m);v['flex'].clear()
  with self.assertRaises(AssertionError):m.require_evidence(v)
  v=self.complete(m);v['development']=True
  with self.assertRaises(AssertionError):m.require_evidence(v)
if __name__=='__main__':unittest.main()
