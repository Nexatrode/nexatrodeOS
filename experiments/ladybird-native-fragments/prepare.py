# SPDX-License-Identifier: BSD-2-Clause
import hashlib,json,shutil,sys,importlib.util
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).resolve().parent
sys.path.append(str(ROOT/'experiments/ladybird-native-layout'))
from toolchain import resolve_pinned_input
COMPLETION_SOURCE=ROOT/'experiments/ladybird-native-completion'
spec=importlib.util.spec_from_file_location('fragments_completion_prepare',COMPLETION_SOURCE/'prepare.py');parent=importlib.util.module_from_spec(spec);spec.loader.exec_module(parent)
for name in dir(parent):
 if name.isupper() and name not in ('ROOT','HERE','BASE','STAGE'):globals()[name]=getattr(parent,name)
BASE=ROOT/'build/ladybird-native-sites';STAGE=ROOT/'build/ladybird-native-fragments'
if str(COMPLETION_SOURCE) not in sys.path:sys.path.append(str(COMPLETION_SOURCE))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def validate_base():
 # Use the current native-sites build as the sole parent. The old completion
 # fixture build was intentionally cleaned up; do not recreate it or allocate
 # another VM just to continue this native fragment/navigation experiment.
 m=json.loads((BASE/'build.json').read_text())
 assert m['network'] and m['certificate_verification']
 assert not any(m[k] for k in ('saved_data_used','storage','regular_vm_touched','pixel_wifi_touched'))
 for name in ('fixture.json','fixture_config.h','https-worker.elf','display.elf','input_driver.elf','router.elf','ticker.elf','input.system'):
  assert (BASE/name).is_file() and (BASE/name).stat().st_size>0,BASE/name
 assert (BASE/'generated/LibWeb/HTMLTokenizerRustFFI.h').is_file()
 return m
def main():
 m=validate_base();STAGE.mkdir(exist_ok=True)
 # Native-sites has gained a separate mobile TLS worker and prebuilt app
 # images since the older completion parent. Carry every declared parent
 # artifact needed by the input system, excluding only loader outputs that
 # this profile regenerates.
 for name in m['artifacts']:
  if name in ('loader.img','loader-poll.img','poll.system'):continue
  shutil.copy2(BASE/name,STAGE/name)
 # Runtime configuration files are not all declared ELF/image artifacts, but
 # they must follow the exact parent build whose transport object is compiled.
 for name in ('fixture.json','fixture_config.h'):
  shutil.copy2(BASE/name,STAGE/name)
 from network import NETWORK_IMAGES
 for name in NETWORK_IMAGES:shutil.copy2(BASE/name,STAGE/name)
 for name in ('test-fixture-tls','bad-cert','licenses'):shutil.copytree(BASE/name,STAGE/name,dirs_exist_ok=True)
 (STAGE/'LibWeb').mkdir(exist_ok=True)
 (STAGE/'LibWeb/DOM').mkdir(exist_ok=True)
 # Generated WebIDL binding recipes force-include the profile's Document
 # declaration. Keep it adjacent to this stage so binding compilation cannot
 # accidentally consume a different predecessor profile's header.
 shutil.copy2(BASE/'source/Libraries/LibWeb/DOM/Document.h',STAGE/'LibWeb/DOM/Document.h')
 shutil.copy2(BASE/'generated/LibWeb/HTMLTokenizerRustFFI.h',STAGE/'LibWeb/HTMLTokenizerRustFFI.h')
 from bindings import emit as bindings
 from location_profile import emit as location
 from frontend_profile import emit as frontend
 bindings(ROOT,BASE,STAGE);location(ROOT,BASE,STAGE);frontend(ROOT,BASE,STAGE)
 print('PASS isolated native fragment source and genuine WebIDL preparation')
if __name__=='__main__':main()
