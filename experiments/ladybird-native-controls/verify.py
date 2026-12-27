# SPDX-License-Identifier: BSD-2-Clause
import json,subprocess,sys,unittest
from pathlib import Path
from prepare import HERE,STAGE
from fingerprint import validate as validate_compilation
from controls_profile import validate as validate_generated


class Contracts(unittest.TestCase):
 def test_profile_contracts(self):
  subprocess.run([sys.executable,str(HERE/'profile_test.py')],check=True)
 def test_interaction_acceptance_contracts(self):
  subprocess.run([sys.executable,str(HERE/'acceptance_test.py')],check=True)
 def test_harness_contracts(self):
  subprocess.run([sys.executable,str(HERE/'harness_test.py')],check=True)
 def test_control_metrics(self):
  subprocess.run([sys.executable,str(HERE/'metrics_test.py')],check=True)
 def test_raster_bounds(self):
  subprocess.run([sys.executable,str(HERE/'raster_test.py')],check=True)
 def test_replacement_painter_owns_navigation_document_callback(self):
  painter=(HERE/'painter.cpp').read_text()
  declaration='extern "C" void native_browser_document_created(Web::DOM::Document* document)'
  self.assertEqual(painter.count(declaration),1)
  for operation in ('NativePage::clear();','NativeScripts::retire();','NativeResources::retire();','NativeScripts::begin(*document);','NativeResources::start(*document);','NativePaint::resources_loading=true;'):
   self.assertIn(operation,painter)
 def test_compiled_and_generated_stage_fingerprints_are_current(self):
  validate_compilation(HERE,STAGE)
  validate_generated(STAGE)
 def test_inherited_html_numbers_object_is_linked_once(self):
  link=json.loads((STAGE/'link-command.json').read_text())
  self.assertEqual(sum(Path(item).name=='HTMLNumbers.o' for item in link),1)
 def test_navigation_document_callback_is_linked_once(self):
  symbols=subprocess.check_output(['/opt/homebrew/Cellar/llvm/23.1.6/bin/llvm-nm','--defined-only',str(STAGE/'libweb_probe.elf')],text=True)
  self.assertEqual(sum('native_browser_document_created' in line for line in symbols.splitlines()),1)
 def test_stage_has_no_private_or_runtime_artifacts(self):
  self.assertFalse(any(p.suffix in ('.key','.pem','.der','.elf','.img') for p in HERE.rglob('*')))


if __name__=='__main__':unittest.main()
