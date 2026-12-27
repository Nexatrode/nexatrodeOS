# SPDX-License-Identifier: BSD-2-Clause
import hashlib, importlib.util, json, shutil, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).resolve().parent
sys.path.append(str(ROOT/'experiments/ladybird-native-layout'))
from toolchain import resolve_pinned_input
SELECTION_SOURCE=ROOT/'experiments/ladybird-native-selection'
CONTROLS_SOURCE=ROOT/'experiments/ladybird-native-controls'
FLEX_SOURCE=ROOT/'experiments/ladybird-native-flex'
INLINE_SOURCE=ROOT/'experiments/ladybird-native-inline-style'
HISTORY_SOURCE=ROOT/'experiments/ladybird-native-history'
PARENT=ROOT/'experiments/ladybird-native-sites'
GLOBALS_SOURCE=ROOT/'experiments/ladybird-native-globals'
BASE=ROOT/'build/ladybird-native-globals';STAGE=ROOT/'build/ladybird-native-inline-scripts'
for path in (GLOBALS_SOURCE,SELECTION_SOURCE,CONTROLS_SOURCE,FLEX_SOURCE,INLINE_SOURCE,HISTORY_SOURCE,PARENT):
 if str(path) not in sys.path:sys.path.append(str(path))
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def validate_base():
 spec=importlib.util.spec_from_file_location('globals_selection_fingerprints',SELECTION_SOURCE/'fingerprint.py');parent=importlib.util.module_from_spec(spec);spec.loader.exec_module(parent);parent.validate(SELECTION_SOURCE,ROOT/'build/ladybird-native-selection');parent.validate(GLOBALS_SOURCE,BASE)
 m=json.loads((BASE/'build.json').read_text());v=json.loads((ROOT/'docs/ladybird-native-globals-verification.json').read_text())
 assert v['passed'] and v['disposable_fixture_deleted'] and len(v['boots'])==2 and v['artifacts']==m['artifacts']
 assert m['network'] and m['certificate_verification'] and not any(m[k] for k in ('saved_data_used','storage','regular_vm_touched','pixel_wifi_touched'))
 for group in ('inputs','port_sources','licenses'):
  for name,digest in m[group].items():assert sha(resolve_pinned_input(Path(name),digest))==digest,name
 for name,digest in m['artifacts'].items():assert sha(BASE/name)==digest,name
 return m
def main():
 validate_base();STAGE.mkdir(exist_ok=True)
 for name in ('fixture.json','fixture_config.h','display.elf','input_driver.elf','router.elf','ticker.elf','https-worker.elf'):
  shutil.copy2(BASE/name,STAGE/name)
 from network import NETWORK_IMAGES
 for name in NETWORK_IMAGES:shutil.copy2(BASE/name,STAGE/name)
 for name in ('test-fixture-tls','bad-cert','licenses'):shutil.copytree(BASE/name,STAGE/name,dirs_exist_ok=True)
 from profile import emit
 emit(ROOT,BASE,STAGE,HERE)
 print('PASS immutable prerequisite and owned inline realm profile')
if __name__=='__main__':main()
