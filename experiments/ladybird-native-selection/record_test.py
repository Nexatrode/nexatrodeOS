# SPDX-License-Identifier: BSD-2-Clause
import hashlib,importlib.util,json,tempfile,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent
class Seals(unittest.TestCase):
 def api(self):
  p=HERE/'record.py';self.assertTrue(p.exists(),'selection record gate missing');spec=importlib.util.spec_from_file_location('selection_record_test',p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
 def fixture(self,stage):
  result=dict(inputs={},port_sources={},licenses={},artifacts={})
  for group,name in (('inputs','unicode.a'),('inputs','generated.json'),('port_sources','owned.cpp'),('licenses','LICENSE')):
   path=stage/name;path.write_bytes(name.encode());result[group][str(path)]=hashlib.sha256(path.read_bytes()).hexdigest()
  path=stage/'loader.img';path.write_bytes(b'loader');result['artifacts']['loader.img']=hashlib.sha256(path.read_bytes()).hexdigest();return result
 def test_fresh_manifest(self):
  m=self.api()
  with tempfile.TemporaryDirectory() as name:
   stage=Path(name);m.require_manifest(stage,self.fixture(stage))
 def changed(self,name):
  m=self.api()
  with tempfile.TemporaryDirectory() as directory:
   stage=Path(directory);manifest=self.fixture(stage);(stage/name).write_bytes(b'changed')
   with self.assertRaises(AssertionError):m.require_manifest(stage,manifest)
 def test_stale_unicode_archive(self):self.changed('unicode.a')
 def test_stale_generated_inputs(self):self.changed('generated.json')
 def test_stale_owned_source(self):self.changed('owned.cpp')
 def test_stale_loader(self):self.changed('loader.img')
 def test_configuration_is_bound_to_actual_bytes(self):
  m=self.api()
  with tempfile.TemporaryDirectory() as directory:
   stage=Path(directory);path=stage/'config-visible.plist';path.write_bytes(b'config');v={'configuration_sha256':hashlib.sha256(path.read_bytes()).hexdigest()};m.require_configuration(v,stage);path.write_bytes(b'changed')
   with self.assertRaises(AssertionError):m.require_configuration(v,stage)
 def test_failed_or_unclean_runtime_rejected(self):
  m=self.api()
  for result in (dict(passed=False),dict(passed=True,disposable_fixture_deleted=False),dict(passed=True,disposable_fixture_deleted=True,cleanup_error='live process')):
   with self.subTest(result=result),self.assertRaises(AssertionError):m.require_cleanup(result)
 def test_owned_compilation_set_is_unique_and_contains_critical_units(self):
  m=self.api();mode=dict(owned_units=['painter','HTMLInputElement','binding_HTMLInputElement','FormAssociatedElement','HTMLOrSVGOrMathMLElement'],development=False,all_owned_units_rebuilt=True,inherited_engine=True)
  self.assertEqual(m.require_owned_units(mode),mode['owned_units'])
  for invalid in (dict(mode,owned_units=mode['owned_units']+['painter']),dict(mode,owned_units=['painter'])):
   with self.subTest(invalid=invalid),self.assertRaises(AssertionError):m.require_owned_units(invalid)
if __name__=='__main__':unittest.main()
