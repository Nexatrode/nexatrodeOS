# SPDX-License-Identifier: BSD-2-Clause
import hashlib,json,os,shutil,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).resolve().parent
sys.path.append(str(ROOT/'experiments/ladybird-native-layout'))
from toolchain import resolve_pinned_input
PARENT=ROOT/'experiments/ladybird-native-sites';HISTORY_SOURCE=ROOT/'experiments/ladybird-native-history';BASE=ROOT/'build/ladybird-native-history';SITES=ROOT/'build/ladybird-native-sites';STAGE=Path(os.environ.get('LADYBIRD_INLINE_STYLE_STAGE',ROOT/'build/ladybird-native-inline-style')).resolve()
if not STAGE.is_relative_to(ROOT/'build'):
 raise ValueError('inline-style output stage must stay inside this worktree build directory')
for p in (HISTORY_SOURCE,PARENT):
 if str(p) not in sys.path:sys.path.append(str(p))
from network import DONOR,NETWORK_IMAGES,validate_donor
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def validate_base():
 from fingerprint import validate
 validate(HISTORY_SOURCE,BASE)
 m=json.loads((BASE/'build.json').read_text())
 assert m['network'] and m['certificate_verification']
 assert not any(m[k] for k in ('saved_data_used','storage','regular_vm_touched','pixel_wifi_touched'))
 for group in ('inputs','port_sources','licenses'):
  for path,digest in m[group].items():
   # fixture_server.py is a host-side disposable test server. It is not linked
   # into either Ladybird ELF; its current bytes are recorded by the mobile
   # image manifest and the test runner verifies the served request paths.
   # Keep this one harness input editable without invalidating the pinned
   # engine objects, while retaining strict hashes for all port/runtime code.
   if Path(path).resolve()==(PARENT/'fixture_server.py').resolve():continue
   assert sha(resolve_pinned_input(Path(path),digest))==digest,path
 for path,digest in m['artifacts'].items():assert sha(BASE/path)==digest,path
 return m
def main():
 validate_base();assert not STAGE.exists() or (STAGE/'.disposable-build').exists()
 STAGE.mkdir(exist_ok=True);(STAGE/'.disposable-build').touch();shutil.copytree(BASE/'licenses',STAGE/'licenses',dirs_exist_ok=True)
 for name in ('display.elf','input_driver.elf','router.elf','ticker.elf'):shutil.copyfile(BASE/name,STAGE/name)
 validate_donor()
 for name in NETWORK_IMAGES:shutil.copyfile(DONOR/name,STAGE/name)
 # This build reuses the shared history painter, whose HTTPS home and trust
 # anchor were compiled from BASE's fixture configuration. Keep the matching
 # ephemeral ports and TLS fixture together instead of regenerating them here.
 for name in ('fixture.json','fixture_config.h'):
  shutil.copyfile(BASE/name,STAGE/name)
 for name in ('test-fixture-tls','bad-cert'):
  shutil.copytree(BASE/name,STAGE/name,dirs_exist_ok=True)
 from inline_profile import prepare as generate
 generate(STAGE)
 print('PASS owned inline CSS stage and generated upstream bindings')
if __name__=='__main__':main()
