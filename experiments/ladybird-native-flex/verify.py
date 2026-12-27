# SPDX-License-Identifier: BSD-2-Clause
import subprocess,sys,unittest
from pathlib import Path
from prepare import HERE,STAGE
from fingerprint import validate as validate_compilation
from flex_profile import validate as validate_generated
from toolchain import manifest_tool


class Contracts(unittest.TestCase):
 def test_flex_profile_contracts(self):
  subprocess.run([sys.executable,str(HERE/'profile_test.py')],check=True)
 def test_flex_result_harness_contracts(self):
  subprocess.run([sys.executable,str(HERE/'harness_test.py')],check=True)
 def test_flex_acceptance_contracts(self):
  subprocess.run([sys.executable,str(HERE/'acceptance_test.py')],check=True)
 def test_replacement_painter_owns_navigation_document_callback(self):
  painter=(HERE/'painter.cpp').read_text()
  declaration='extern "C" void native_browser_document_created(Web::DOM::Document* document)'
  self.assertEqual(painter.count(declaration),1)
  for operation in ('NativePage::clear();','NativeScripts::retire();','NativeResources::retire();','NativeScripts::begin(*document);','NativeResources::start(*document);','NativePaint::resources_loading=true;'):
   self.assertIn(operation,painter)
 def test_compiled_and_generated_stage_fingerprints_are_current(self):
  validate_compilation(HERE,STAGE)
  validate_generated(STAGE)
 def test_navigation_document_callback_is_linked_once(self):
  nm=manifest_tool(STAGE/'build.json','llvm-nm')
  symbols=subprocess.check_output([str(nm),'--defined-only',str(STAGE/'libweb_probe.elf')],text=True)
  self.assertEqual(sum('native_browser_document_created' in line for line in symbols.splitlines()),1)
 def test_flex_layout_policy_is_present(self):
  self.assertTrue((HERE/'flex_limits.h').is_file())
  self.assertTrue((HERE/'paint_order.h').is_file())
 def test_stage_has_no_private_or_runtime_artifacts(self):
  self.assertFalse(any(p.suffix in ('.key','.pem','.der','.elf','.img') for p in HERE.rglob('*')))


if __name__=='__main__':unittest.main()
