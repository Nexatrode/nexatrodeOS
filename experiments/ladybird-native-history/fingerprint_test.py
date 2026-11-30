# SPDX-License-Identifier: BSD-2-Clause
import tempfile,unittest
from pathlib import Path
import fingerprint

class Fingerprints(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
  self.root=Path(self.tmp.name);self.here=self.root/'source';self.stage=self.root/'stage';self.here.mkdir();self.stage.mkdir()
  for name in ('painter.cpp','forms.inc','build.py','fingerprint.py'):(self.here/name).write_text('source '+name)
  (self.stage/'fixture_config.h').write_text('fixture header')
  self.extra=self.root/'parent.cpp';self.extra.write_text('parent source')
  self.outputs=[]
  for name in ('painter.o','HTTPS.o','libweb_probe.elf','https-worker.elf'):
   p=self.stage/name;p.write_text('built '+name);self.outputs.append(p)
 def seal(self):
  before=fingerprint.begin(self.here,self.stage,[self.extra])
  fingerprint.finish(self.here,self.stage,before,[self.extra],self.outputs)
 def test_valid(self):
  self.seal();fingerprint.validate(self.here,self.stage)
 def test_source_changed_since_build(self):
  self.seal();(self.here/'forms.inc').write_text('new source')
  with self.assertRaises(AssertionError):fingerprint.validate(self.here,self.stage)
 def test_shadow_header_added(self):
  self.seal();(self.stage/'policy.h').write_text('shadow')
  with self.assertRaises(AssertionError):fingerprint.validate(self.here,self.stage)
 def test_object_changed(self):
  self.seal();self.outputs[0].write_text('changed object')
  with self.assertRaises(AssertionError):fingerprint.validate(self.here,self.stage)
 def test_dependency_changed(self):
  self.seal();self.extra.write_text('changed dependency')
  with self.assertRaises(AssertionError):fingerprint.validate(self.here,self.stage)
 def test_mid_build_edit(self):
  before=fingerprint.begin(self.here,self.stage,[self.extra]);(self.here/'forms.inc').write_text('edited during build')
  with self.assertRaises(AssertionError):fingerprint.finish(self.here,self.stage,before,[self.extra],self.outputs)
 def test_depfile(self):
  dep=self.stage/'test.d';dep.write_text('out.o: /first/source.cpp \\\n /second/header.h\n')
  self.assertEqual(fingerprint.dependencies(dep),[Path('/first/source.cpp'),Path('/second/header.h')])
if __name__=='__main__':unittest.main()
