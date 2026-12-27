# SPDX-License-Identifier: BSD-2-Clause
import hashlib,json,shutil,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).resolve().parent
sys.path.append(str(ROOT/'experiments/ladybird-native-layout'))
from toolchain import resolve_pinned_input
PARENT=ROOT/'experiments/ladybird-native-sites';CONTROLS_SOURCE=ROOT/'experiments/ladybird-native-controls';HISTORY_SOURCE=ROOT/'experiments/ladybird-native-history';INLINE_SOURCE=ROOT/'experiments/ladybird-native-inline-style';FLEX_SOURCE=ROOT/'experiments/ladybird-native-flex'
BASE=ROOT/'build/ladybird-native-controls';SITES=ROOT/'build/ladybird-native-sites';STAGE=ROOT/'build/ladybird-native-selection';LAYOUT=ROOT/'build/ladybird-native-layout'
for path in (CONTROLS_SOURCE,FLEX_SOURCE,INLINE_SOURCE,HISTORY_SOURCE,PARENT):
 if str(path) not in sys.path:sys.path.append(str(path))
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def validate_base():
 from fingerprint import validate
 from controls_profile import validate as generated
 validate(CONTROLS_SOURCE,BASE);generated(BASE)
 m=json.loads((BASE/'build.json').read_text());v=json.loads((ROOT/'docs/ladybird-native-controls-verification.json').read_text())
 assert v['passed'] and v['disposable_fixture_deleted'] and len(v['boots'])==2 and v['artifacts']==m['artifacts']
 assert m['network'] and m['certificate_verification'] and not any(m[k] for k in ('saved_data_used','storage','regular_vm_touched','pixel_wifi_touched'))
 for group in ('inputs','port_sources','licenses'):
  for name,digest in m[group].items():assert sha(resolve_pinned_input(Path(name),digest))==digest,name
 for name,digest in m['artifacts'].items():assert sha(BASE/name)==digest,name
 return m
def main():
 validate_base();assert not STAGE.exists() or (STAGE/'.disposable-build').exists()
 STAGE.mkdir(exist_ok=True);(STAGE/'.disposable-build').touch();shutil.copytree(BASE/'licenses',STAGE/'licenses',dirs_exist_ok=True)
 for name in ('display.elf','input_driver.elf','router.elf','ticker.elf','fixture.json','fixture_config.h'):shutil.copyfile(BASE/name,STAGE/name)
 for name in ('test-fixture-tls','bad-cert'):shutil.copytree(BASE/name,STAGE/name,dirs_exist_ok=True)
 from fixture_server import prepare
 prepare(STAGE)
 from selection_profile import prepare as generate
 generate(STAGE)
 # A wholly owned Rust workspace; no file in an ancestor is edited.
 if not (STAGE/'port').exists():shutil.copytree(SITES/'port',STAGE/'port',ignore=shutil.ignore_patterns('target','__pycache__'))
 shutil.copytree(HERE/'unicode',STAGE/'port/native-shaping',dirs_exist_ok=True)
 shutil.copyfile(SITES/'aarch64-nexatrode.json',STAGE/'aarch64-nexatrode.json')
 print('PASS owned native range/IDL overlays and private Unicode workspace')
if __name__=='__main__':main()
