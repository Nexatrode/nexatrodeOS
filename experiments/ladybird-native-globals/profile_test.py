# SPDX-License-Identifier: BSD-2-Clause
import importlib.util,tempfile,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent
class InlineRealm(unittest.TestCase):
 def test_parser_boundary_enters_document_realm_before_parse_and_run(self):
  spec=importlib.util.spec_from_file_location('globals_profile_test',HERE/'profile.py');module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
  source=HERE.parent/'ladybird-native-sites'/'upstream_parser_bridge.cpp';original=source.read_text()
  with tempfile.TemporaryDirectory(prefix='ladybird-inline-realm-') as directory:
   target=Path(directory)/'ParserBoundary.cpp';module.emit(source,target);text=target.read_text()
   marker='Optional<Web::HTML::TemporaryExecutionContext> context;'
   parsed='auto parsed = JS::Script::parse(source, document.realm(), "native-inline.js"sv);'
   self.assertEqual(text.count(marker),1);self.assertLess(text.index(marker),text.index(parsed))
   self.assertIn('if (document.window())',text)
   self.assertIn('context.emplace(document.realm(), Web::HTML::TemporaryExecutionContext::CallbacksEnabled::Yes);',text)
   self.assertIn('AK::TemporaryChange active { document.vm().running_execution_context().script_or_module, JS::ScriptOrModule { script } };',text)
   self.assertEqual(source.read_text(),original)
 def test_provider_drift_is_rejected(self):
  spec=importlib.util.spec_from_file_location('globals_profile_drift_test',HERE/'profile.py');module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
  with tempfile.TemporaryDirectory(prefix='ladybird-inline-realm-drift-') as directory:
   source=Path(directory)/'provider.cpp';source.write_text('void headless() {}')
   with self.assertRaises(AssertionError):module.emit(source,Path(directory)/'out.cpp')
if __name__=='__main__':unittest.main()
