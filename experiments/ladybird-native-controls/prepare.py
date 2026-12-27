# SPDX-License-Identifier: BSD-2-Clause
import hashlib,json,shutil,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).resolve().parent
sys.path.append(str(ROOT/'experiments/ladybird-native-layout'))
from toolchain import resolve_pinned_input
PARENT=ROOT/'experiments/ladybird-native-sites';HISTORY_SOURCE=ROOT/'experiments/ladybird-native-history';INLINE_SOURCE=ROOT/'experiments/ladybird-native-inline-style';FLEX_SOURCE=ROOT/'experiments/ladybird-native-flex'
BASE=ROOT/'build/ladybird-native-flex';SITES=ROOT/'build/ladybird-native-sites';STAGE=ROOT/'build/ladybird-native-controls'
for path in (FLEX_SOURCE,INLINE_SOURCE,HISTORY_SOURCE,PARENT):
 if str(path) not in sys.path:sys.path.append(str(path))
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def validate_base():
 from fingerprint import validate
 from flex_profile import validate as generated
 validate(FLEX_SOURCE,BASE);generated(BASE)
 m=json.loads((BASE/'build.json').read_text());v=json.loads((ROOT/'docs/ladybird-native-flex-verification.json').read_text())
 assert v['passed'] and v['disposable_fixture_deleted'] and len(v['boots'])==2 and v['artifacts']==m['artifacts']
 assert m['network'] and m['certificate_verification'] and not any(m[k] for k in ('saved_data_used','storage','regular_vm_touched','pixel_wifi_touched'))
 for group in ('inputs','port_sources','licenses'):
  for path,digest in m[group].items():assert sha(resolve_pinned_input(Path(path),digest))==digest,path
 for path,digest in m['artifacts'].items():assert sha(BASE/path)==digest,path
 return m
def main():
 validate_base();assert not STAGE.exists() or (STAGE/'.disposable-build').exists()
 STAGE.mkdir(exist_ok=True);(STAGE/'.disposable-build').touch();shutil.copytree(BASE/'licenses',STAGE/'licenses',dirs_exist_ok=True)
 for name in ('display.elf','input_driver.elf','router.elf','ticker.elf'):shutil.copyfile(BASE/name,STAGE/name)
 from fixture_server import prepare
 prepare(STAGE)
 from controls_profile import prepare as generate
 generate(STAGE);print('PASS owned native text-control overlays and generated size binding')
if __name__=='__main__':main()
