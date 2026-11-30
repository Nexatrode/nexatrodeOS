# SPDX-License-Identifier: BSD-2-Clause
import hashlib,json,shutil,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).resolve().parent
PARENT=ROOT/'experiments/ladybird-native-sites';BASE=ROOT/'build/ladybird-native-sites';STAGE=ROOT/'build/ladybird-native-history'
# The owned scripts take priority; unchanged services remain pinned prerequisites.
if str(PARENT) not in sys.path:sys.path.append(str(PARENT))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def validate_base():
 m=json.loads((BASE/'build.json').read_text())
 assert m['network'] and m['certificate_verification']
 assert not any(m[k] for k in ('saved_data_used','storage','regular_vm_touched','pixel_wifi_touched'))
 for group in ('inputs','port_sources','licenses'):
  for path,digest in m[group].items():assert sha(Path(path))==digest,path
 for path,digest in m['artifacts'].items():assert sha(BASE/path)==digest,path
 return m
def main():
 validate_base();assert not STAGE.exists() or (STAGE/'.disposable-build').exists()
 STAGE.mkdir(exist_ok=True);(STAGE/'.disposable-build').touch()
 shutil.copytree(BASE/'licenses',STAGE/'licenses',dirs_exist_ok=True)
 for name in ('display.elf','input_driver.elf','router.elf','ticker.elf'):shutil.copyfile(BASE/name,STAGE/name)
 from fixture_server import prepare
 prepare(STAGE)
 print('PASS owned history preparation; immutable native-sites engine')
if __name__=='__main__':main()
