# SPDX-License-Identifier: BSD-2-Clause
import importlib.util,sys,tempfile,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent
class RustInputs(unittest.TestCase):
 def api(self):
  path=HERE/'rust_inputs.py';self.assertTrue(path.exists(),'Rust directory dependency collector missing')
  spec=importlib.util.spec_from_file_location('rust_inputs_under_test',path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
 def fixture(self,root):
  source=root/'src';source.mkdir();(source/'lib.rs').write_text('pub fn value() -> u32 {1}')
  single=root/'build.rs';single.write_text('fn main() {}');dep=root/'archive.d';dep.write_text(str(root/'archive.a')+': '+str(source)+' '+str(single)+'\n');return source,dep,root/'captured.json'
 def test_rust_ffi_identity_ignores_stale_parent_fingerprints(self):
  sys.path.insert(0,str(HERE))
  spec=importlib.util.spec_from_file_location('rust_build_under_test',HERE/'rust_build.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
  with tempfile.TemporaryDirectory() as d:
   root=Path(d);current=root/'generated/libjs_rust/current/out/RustFFI.h';current.parent.mkdir(parents=True);current.write_text('current ABI')
   matching=root/'parent/libjs_rust/current/out/RustFFI.h';matching.parent.mkdir(parents=True);matching.write_text('current ABI')
   stale=root/'parent/libjs_rust/old/out/RustFFI.h';stale.parent.mkdir(parents=True);stale.write_text('old ABI')
   self.assertEqual(m.verified_ffi_identity([current],[matching,stale]),matching)
 def test_directory_files_are_bound_and_additions_are_rejected(self):
  m=self.api()
  with tempfile.TemporaryDirectory() as d:
   source,dep,record=self.fixture(Path(d));result=m.capture(dep,record);m.validate(record)
   self.assertIn(str((source/'lib.rs').resolve()),result['files'])
   (source/'extra.rs').write_text('pub fn extra() {}')
   with self.assertRaises(AssertionError):m.validate(record)
 def test_changed_or_removed_files_are_rejected(self):
  m=self.api()
  with tempfile.TemporaryDirectory() as d:
   source,dep,record=self.fixture(Path(d));m.capture(dep,record);(source/'lib.rs').write_text('changed')
   with self.assertRaises(AssertionError):m.validate(record)
   m.capture(dep,record);(source/'lib.rs').unlink()
   with self.assertRaises(AssertionError):m.validate(record)
 def test_missing_dependency_is_not_silently_filtered(self):
  m=self.api()
  with tempfile.TemporaryDirectory() as d:
   source,dep,record=self.fixture(Path(d));dep.write_text(str(Path(d)/'archive.a')+': '+str(Path(d)/'absent.rs')+'\n')
   with self.assertRaises(AssertionError):m.capture(dep,record)
if __name__=='__main__':unittest.main()
