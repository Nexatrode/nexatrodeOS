# SPDX-License-Identifier: BSD-2-Clause
import importlib.util,subprocess,tempfile,unittest
from pathlib import Path
from prepare import ROOT,HERE,PARENT,HISTORY_SOURCE,INLINE_SOURCE,STAGE
spec=importlib.util.spec_from_file_location('history_parent_verify',PARENT/'verify.py');parent=importlib.util.module_from_spec(spec);spec.loader.exec_module(parent)
parent.HERE=PARENT;parent.STAGE=STAGE
class Contracts(parent.Contracts):
 def test_inline_limits(self):
  with tempfile.TemporaryDirectory(prefix='ladybird-inline-policy-') as d:
   out=Path(d)/'test';subprocess.run(['c++','-std=c++20','-Wall','-Wextra','-Werror','-fsanitize=address,undefined',str(INLINE_SOURCE/'inline_limits_test.cpp'),'-o',str(out)],check=True);subprocess.run([out],check=True)
 def test_history_model(self):
  with tempfile.TemporaryDirectory(prefix='ladybird-history-model-') as d:
   out=Path(d)/'test';subprocess.run(['c++','-std=c++20','-Wall','-Wextra','-Werror','-fsanitize=address,undefined',str(HISTORY_SOURCE/'history_test.cpp'),'-o',str(out)],check=True);subprocess.run([out],check=True)
 def test_history_fixture_routes(self):
  from fixture_server import routes
  r=routes();self.assertTrue({'/history-a.html','/history-b.html','/history-c.html','/history-delayed.html','/focus.html','/focus-single.html'}<=set(r))
  self.assertIn(b'removeAttribute',r['/focus.html'][1]);self.assertIn(b'/slow.css',r['/history-delayed.html'][1]);self.assertIn(b'#history-tail',r['/style.css'][1])
 def test_configuration_attestation(self):
  from record import require_configuration
  from prepare import sha
  with tempfile.TemporaryDirectory() as d:
   stage=Path(d);p=stage/'config-visible.plist';p.write_bytes(b'disposable config')
   v={'configuration_sha256':sha(p)};require_configuration(v,stage)
   p.write_bytes(b'changed config')
   with self.assertRaises(AssertionError):require_configuration(v,stage)
   with self.assertRaises(AssertionError):require_configuration({},stage)
 def test_no_source_private_keys(self):
  self.assertFalse(any(p.suffix in ('.key','.pem','.der','.elf','.img') for p in HERE.rglob('*')))
if __name__=='__main__':unittest.main()
