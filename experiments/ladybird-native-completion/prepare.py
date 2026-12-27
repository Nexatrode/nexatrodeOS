# SPDX-License-Identifier: BSD-2-Clause
import hashlib,json,shutil,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).resolve().parent
sys.path.append(str(ROOT/'experiments/ladybird-native-layout'))
from toolchain import resolve_pinned_input
BLOCKING_SOURCE=ROOT/'experiments/ladybird-native-blocking-scripts'
PARSER_SOURCE=ROOT/'experiments/ladybird-native-parser'
INLINE_SCRIPTS_SOURCE=ROOT/'experiments/ladybird-native-inline-scripts'
GLOBALS_SOURCE=ROOT/'experiments/ladybird-native-globals'
SELECTION_SOURCE=ROOT/'experiments/ladybird-native-selection'
CONTROLS_SOURCE=ROOT/'experiments/ladybird-native-controls'
FLEX_SOURCE=ROOT/'experiments/ladybird-native-flex'
INLINE_SOURCE=ROOT/'experiments/ladybird-native-inline-style'
HISTORY_SOURCE=ROOT/'experiments/ladybird-native-history'
PARENT=ROOT/'experiments/ladybird-native-sites'
BASE=ROOT/'build/ladybird-native-blocking-scripts';STAGE=ROOT/'build/ladybird-native-completion'
for p in (BLOCKING_SOURCE,PARSER_SOURCE,INLINE_SCRIPTS_SOURCE,GLOBALS_SOURCE,SELECTION_SOURCE,CONTROLS_SOURCE,FLEX_SOURCE,INLINE_SOURCE,HISTORY_SOURCE,PARENT):
 if str(p) not in sys.path:sys.path.append(str(p))
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def validate_base():
 from fingerprint import validate
 validate(BLOCKING_SOURCE,BASE)
 m=json.loads((BASE/'build.json').read_text());v=json.loads((ROOT/'docs/ladybird-native-blocking-scripts-verification.json').read_text())
 assert v['passed'] and v['normal_cold_boots']==2 and v['artifacts']==m['artifacts']
 assert m['network'] and m['certificate_verification'] and not any(m[k] for k in ('saved_data_used','storage','regular_vm_touched','pixel_wifi_touched'))
 for group in ('inputs','port_sources','licenses'):
  for path,digest in m[group].items():assert sha(resolve_pinned_input(Path(path),digest))==digest,path
 for path,digest in m['artifacts'].items():assert sha(BASE/path)==digest,path
 return m
def main():
 validate_base();STAGE.mkdir(exist_ok=True)
 for name in ('fixture.json','fixture_config.h','display.elf','input_driver.elf','router.elf','ticker.elf','https-worker.elf'):
  shutil.copy2(BASE/name,STAGE/name)
 from network import NETWORK_IMAGES
 for name in NETWORK_IMAGES:shutil.copy2(BASE/name,STAGE/name)
 for name in ('test-fixture-tls','bad-cert','licenses'):shutil.copytree(BASE/name,STAGE/name,dirs_exist_ok=True)
 (STAGE/'LibWeb').mkdir(exist_ok=True)
 shutil.copy2(ROOT/'build/ladybird-native-web/generated/HTMLTokenizerRustFFI.h',STAGE/'LibWeb/HTMLTokenizerRustFFI.h')
 from profile import emit
 emit(ROOT,BASE,STAGE,HERE)
 print('PASS immutable prerequisite and native upstream completion source profile')
if __name__=='__main__':main()
