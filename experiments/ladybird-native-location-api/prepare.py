# SPDX-License-Identifier: BSD-2-Clause
import hashlib,importlib.util,json,shutil,sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
HERE=Path(__file__).resolve().parent
PREDECESSOR_SOURCE=ROOT/'experiments/ladybird-native-fragments'
BASE=ROOT/'build/ladybird-native-fragments'
STAGE=ROOT/'build/ladybird-native-location-api'
spec=importlib.util.spec_from_file_location('location_api_fragment_prepare',PREDECESSOR_SOURCE/'prepare.py')
parent=importlib.util.module_from_spec(spec);spec.loader.exec_module(parent)
for name in dir(parent):
 if name.isupper() and name not in ('ROOT','HERE','BASE','STAGE'):globals()[name]=getattr(parent,name)
PREDECESSOR_SOURCE=ROOT/'experiments/ladybird-native-fragments'
BASE=ROOT/'build/ladybird-native-fragments'
STAGE=ROOT/'build/ladybird-native-location-api'
COMPLETION_SOURCE=parent.COMPLETION_SOURCE
SELECTION_SOURCE=parent.SELECTION_SOURCE
if str(COMPLETION_SOURCE) not in sys.path:sys.path.append(str(COMPLETION_SOURCE))

def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def validate_base():
 parent.validate_base()
 from fingerprint import validate
 validate(PREDECESSOR_SOURCE,BASE)
 build=json.loads((BASE/'build.json').read_text())
 evidence=json.loads((ROOT/'docs/ladybird-native-fragments-verification.json').read_text())
 assert evidence['passed'] and evidence['normal_cold_boots']==2
 assert evidence['artifacts']==build['artifacts']
 assert evidence['build_manifest_sha256']==sha(BASE/'build.json')
 assert evidence['port_sources']==build['port_sources']
 for group in ('inputs','port_sources','licenses'):
  for path,digest in build[group].items():assert sha(path)==digest,path
 for name,digest in build['artifacts'].items():assert sha(BASE/name)==digest,name
 assert build['network'] and build['certificate_verification']
 assert not any(build[key] for key in ('saved_data_used','storage','regular_vm_touched','pixel_wifi_touched'))
 return build

def main():
 validate_base();STAGE.mkdir(exist_ok=True)
 for name in ('fixture.json','fixture_config.h','display.elf','input_driver.elf','router.elf','ticker.elf','https-worker.elf'):
  shutil.copy2(BASE/name,STAGE/name)
 for name in ('Location.cpp','painter.cpp'):
  shutil.copy2(BASE/name,STAGE/name)
 from network import NETWORK_IMAGES
 for name in NETWORK_IMAGES:shutil.copy2(BASE/name,STAGE/name)
 for name in ('test-fixture-tls','bad-cert','licenses','LibWeb'):shutil.copytree(BASE/name,STAGE/name,dirs_exist_ok=True)
 from bindings import emit as bindings
 from location_profile import emit as location
 from frontend_profile import emit as frontend
 bindings(ROOT,BASE,STAGE);location(ROOT,BASE,STAGE);frontend(BASE,STAGE)
 print('PASS isolated native Location API source and genuine WebIDL preparation')

if __name__=='__main__':main()
