# SPDX-License-Identifier: BSD-2-Clause
import shutil,subprocess,tempfile,unittest
from pathlib import Path
from prepare import ROOT,HERE,PARENT,HISTORY_SOURCE,STAGE
from fingerprint import validate as validate_compilation
from inline_profile import validate as validate_generated
class Contracts(unittest.TestCase):
 def test_replacement_painter_owns_navigation_document_callback(self):
  # Inline-style uses the latest shared history painter. Its former local
  # painter checkpoint predates the current navigation/document lifecycle.
  painter=(PARENT/'painter.cpp').read_text()
  declaration='extern "C" void native_browser_document_created(Web::DOM::Document* document)'
  self.assertEqual(painter.count(declaration),1)
  for operation in ('NativePage::clear();','NativeScripts::retire();','NativeResources::retire();','NativeScripts::begin(*document);','NativeResources::start(*document);','NativePaint::resources_loading=true;'):
   self.assertIn(operation,painter)
 def test_compiled_stage_fingerprints_are_current(self):
  validate_compilation(HERE,STAGE)
  validate_generated(STAGE)
 def test_navigation_document_callback_is_linked(self):
  llvm_nm=shutil.which('llvm-nm') or '/opt/homebrew/opt/llvm/bin/llvm-nm'
  symbols=subprocess.check_output([llvm_nm,'--defined-only',str(STAGE/'libweb_probe.elf')],text=True)
  self.assertEqual(sum('native_browser_document_created' in line for line in symbols.splitlines()),1)
 def test_inline_limits(self):
  with tempfile.TemporaryDirectory(prefix='ladybird-inline-policy-') as d:
   out=Path(d)/'test';subprocess.run(['c++','-std=c++20','-Wall','-Wextra','-Werror','-fsanitize=address,undefined',str(HERE/'inline_limits_test.cpp'),'-o',str(out)],check=True);subprocess.run([out],check=True)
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
