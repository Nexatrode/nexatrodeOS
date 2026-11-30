# SPDX-License-Identifier: BSD-2-Clause
import hashlib,json,shutil,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).resolve().parent
PARENT=ROOT/'experiments/ladybird-native-sites';HISTORY_SOURCE=ROOT/'experiments/ladybird-native-history';BASE=ROOT/'build/ladybird-native-history';SITES=ROOT/'build/ladybird-native-sites';STAGE=ROOT/'build/ladybird-native-inline-style'
for p in (HISTORY_SOURCE,PARENT):
 if str(p) not in sys.path:sys.path.append(str(p))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def validate_base():
 from fingerprint import validate
 validate(HISTORY_SOURCE,BASE)
 m=json.loads((BASE/'build.json').read_text())
 assert m['network'] and m['certificate_verification']
 assert not any(m[k] for k in ('saved_data_used','storage','regular_vm_touched','pixel_wifi_touched'))
 for group in ('inputs','port_sources','licenses'):
  for path,digest in m[group].items():assert sha(Path(path))==digest,path
 for path,digest in m['artifacts'].items():assert sha(BASE/path)==digest,path
 return m
def main():
 validate_base();assert not STAGE.exists() or (STAGE/'.disposable-build').exists()
 STAGE.mkdir(exist_ok=True);(STAGE/'.disposable-build').touch();shutil.copytree(BASE/'licenses',STAGE/'licenses',dirs_exist_ok=True)
 for name in ('display.elf','input_driver.elf','router.elf','ticker.elf'):shutil.copyfile(BASE/name,STAGE/name)
 from fixture_server import prepare
 prepare(STAGE)
 from inline_profile import prepare as generate
 generate(STAGE)
 print('PASS owned inline CSS stage and generated upstream bindings')
if __name__=='__main__':main()
