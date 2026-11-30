# SPDX-License-Identifier: BSD-2-Clause
import copy,importlib.util,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent
class Evidence(unittest.TestCase):
 def api(self):
  p=HERE/'acceptance.py';self.assertTrue(p.exists(),'selection evidence gate missing');spec=importlib.util.spec_from_file_location('selection_evidence_test',p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
 def complete(self,m):
  spec=importlib.util.spec_from_file_location('selection_parent_evidence_test',HERE.parent/'ladybird-native-controls/acceptance_test.py');p=importlib.util.module_from_spec(spec);spec.loader.exec_module(p);value=p.Evidence().complete(m.parent)
  value['rejection_pixels']=dict(activation_focus_pixels=0,pointer_background='f7f9fd');value['selection']={key:True for key in m.SELECTION_KEYS};value['scanout_sha256'].update({key:'b'*64 for key in m.SCANOUT_KEYS});value['selection_pixels']={name:{'087783':80,'b5edf2':200,'772211':150,'escaped':0} for name in m.PIXEL_KEYS};return value
 def test_complete(self):
  m=self.api();self.assertEqual(len(m.SELECTION_KEYS),72);self.assertEqual(len(m.SCANOUT_KEYS),17);m.require_evidence(self.complete(m))
 def test_each_required_flag(self):
  m=self.api()
  for key in m.SELECTION_KEYS:
   for action in ('missing','false','truthy'):
    v=self.complete(m)
    if action=='missing':del v['selection'][key]
    else:v['selection'][key]=False if action=='false' else 1
    with self.subTest(key=key,action=action),self.assertRaises(AssertionError):m.require_evidence(v)
 def test_each_scanout(self):
  m=self.api()
  for key in m.SCANOUT_KEYS:
   v=self.complete(m);del v['scanout_sha256'][key]
   with self.subTest(key=key),self.assertRaises(AssertionError):m.require_evidence(v)
 def test_focused_or_missing_development_marker(self):
  m=self.api()
  for marker in (True,None):
   v=self.complete(m);v['development']=marker
   with self.assertRaises(AssertionError):m.require_evidence(v)
 def test_predecessor_flags_are_still_required(self):
  m=self.api()
  for part in ('controls','history','focus','inline_style','flex'):
   v=self.complete(m);v[part].clear()
   with self.subTest(part=part),self.assertRaises(AssertionError):m.require_evidence(v)
 def test_each_pixel_sample(self):
  m=self.api()
  for name in m.PIXEL_KEYS:
   v=self.complete(m);del v['selection_pixels'][name]
   with self.assertRaises(AssertionError):m.require_evidence(v)
 def test_pixels_must_show_ink_and_reject_escape(self):
  m=self.api()
  for name in m.PIXEL_KEYS:
   for key in ('escaped','772211','b5edf2' if name=='selection-highlight' else '087783'):
    v=self.complete(m);v['selection_pixels'][name][key]=1 if key=='escaped' else 0
    with self.subTest(name=name,key=key),self.assertRaises(AssertionError):m.require_evidence(v)
 def test_rejected_state_must_reach_scanout(self):
  m=self.api()
  for rejected in ({},{'activation_focus_pixels':1,'pointer_background':'f7f9fd'},{'activation_focus_pixels':0,'pointer_background':'ffffff'}):
   value=self.complete(m);value['rejection_pixels']=rejected
   with self.assertRaises(AssertionError):m.require_evidence(value)
 def test_invalid_scanout_hash(self):
  m=self.api();v=self.complete(m);v['scanout_sha256']['selection-highlight']='not-a-hash'
  with self.assertRaises(AssertionError):m.require_evidence(v)
if __name__=='__main__':unittest.main()
