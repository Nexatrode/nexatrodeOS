# SPDX-License-Identifier: BSD-2-Clause
import importlib.util,subprocess,tempfile,unittest
from pathlib import Path
from prepare import ROOT,HERE,PARENT,STAGE
spec=importlib.util.spec_from_file_location('history_parent_verify',PARENT/'verify.py');parent=importlib.util.module_from_spec(spec);spec.loader.exec_module(parent)
# The inherited contracts describe the immutable native-sites prerequisite.
# Run them against that image; the history image has a different link shape
# and is checked separately by its own exact-fingerprint tests below.
parent.HERE=PARENT;parent.STAGE=ROOT/'build/ladybird-native-sites'
prepare_spec=importlib.util.spec_from_file_location('history_parent_prepare',PARENT/'prepare.py')
parent.prepare=importlib.util.module_from_spec(prepare_spec);prepare_spec.loader.exec_module(parent.prepare)
class Contracts(parent.Contracts):
 def test_history_model(self):
  with tempfile.TemporaryDirectory(prefix='ladybird-history-model-') as d:
   out=Path(d)/'test';subprocess.run(['c++','-std=c++20','-Wall','-Wextra','-Werror','-fsanitize=address,undefined',str(HERE/'history_test.cpp'),'-o',str(out)],check=True);subprocess.run([out],check=True)
 def test_history_fixture_routes(self):
  from fixture_server import routes
  r=routes();self.assertTrue({'/history-a.html','/history-b.html','/history-c.html','/history-delayed.html','/focus.html','/focus-single.html'}<=set(r))
  self.assertIn(b'removeAttribute',r['/focus.html'][1]);self.assertIn(b'/slow.css',r['/history-delayed.html'][1]);self.assertIn(b'#history-tail',r['/style.css'][1])
 def test_candidate_startup_does_not_wait_for_bounded_resource_ready(self):
  exercise=(HERE/'exercise.py').read_text()
  candidate=exercise.index("upstream_history_candidate = any(os.getenv(flag)")
  startup=exercise.index("wait(r'BROWSER\\|READY\\|interactive-local-forms')")
  resource_wait=exercise.index("wait(r'RES\\|READY')")
  self.assertLess(candidate,startup)
  self.assertLess(startup,resource_wait)
  self.assertIn("if not upstream_history_candidate:\n  wait(r'RES\\|READY')",exercise)
 def test_candidate_packaged_navigation_uses_upstream_lifecycle(self):
  exercise=(HERE/'exercise.py').read_text()
  self.assertIn("else:\n    wait(r'SCRIPT\\|DOCUMENT-COMPLETE',start)\n    wait(r'HISTORY\\|SETTLED\\|scroll=[\\d.-]+\\|index=\\d+',start)",exercise)
  nav=exercise[exercise.index(' def nav('):exercise.index(' def reload(')]
  self.assertIn("if result['url'].startswith('https://'):",nav)
  self.assertNotIn("else r'RES\\|READY'",nav)
  self.assertIn("wait(r'HISTORY\\|SETTLED\\|scroll=[\\d.-]+\\|index='+str(result['index'])",nav)
 def test_composed_candidate_attests_the_mobile_https_worker(self):
  compose=(HERE/'compose.py').read_text()
  self.assertIn("sha(BASE/'https-worker-mobile.elf')==m['artifacts']['https-worker-mobile.elf']",compose)
  self.assertIn("shutil.copyfile(BASE/'https-worker-mobile.elf',STAGE/'https-worker-mobile.elf')",compose)
  self.assertIn("shutil.copyfile(BASE/'ladybird_mobile.elf',STAGE/'ladybird_mobile.elf')",compose)
  self.assertIn("'https-worker-mobile.elf','ladybird_mobile.elf',*NETWORK_IMAGES",compose)
 def test_mobile_fetch_probe_matches_the_compiled_candidate_profile(self):
  compose=(HERE/'compose.py').read_text();mobile_build=(ROOT/'experiments/mobile-browser/build.py').read_text()
  mobile_test=(ROOT/'tests/mobile_browser_utm.py').read_text();input_test=(ROOT/'tests/mobile_ladybird_input.py').read_text()
  self.assertIn("native_fetch_https_probe_candidate=bool(base_mode.get('fetch_https_probe_candidate',False))",compose)
  self.assertIn("native_fetch_https_probe_candidate=bool(ladybird_manifest.get('native_fetch_https_probe_candidate',False))",mobile_build)
  self.assertIn("fetch_https_probe_candidate=bool(manifest.get('native_fetch_https_probe_candidate',False))",mobile_test)
  self.assertIn("if fetch_https_probe_candidate:",input_test)
 def test_document_top_shortcut_preserves_input_home_behavior(self):
  painter=(HERE/'painter.cpp').read_text();shared_painter=(PARENT/'painter.cpp').read_text();exercise=(HERE/'exercise.py').read_text()
  self.assertIn('a==38||a==19||a==102||a==107',painter)
  self.assertIn('(flags&2)&&(a==102||a==107||a==38||a==19)',shared_painter)
  self.assertIn('else if(a==102)scroll_y=0;else if(a==107)scroll_y=maximum_scroll;',shared_painter)
  self.assertIn("combo('ctrl','home')",exercise)
  self.assertIn('active_document=GC::Root<Web::DOM::Document>{*document};',painter)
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
