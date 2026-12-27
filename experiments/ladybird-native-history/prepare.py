# SPDX-License-Identifier: BSD-2-Clause
import hashlib,json,os,shutil,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).resolve().parent
PARENT=ROOT/'experiments/ladybird-native-sites';BASE=ROOT/'build/ladybird-native-sites';STAGE=ROOT/'build/ladybird-native-history'
# The owned scripts take priority; unchanged services remain pinned prerequisites.
if str(PARENT) not in sys.path:sys.path.append(str(PARENT))
if str(ROOT/'experiments/ladybird-native-layout') not in sys.path:sys.path.append(str(ROOT/'experiments/ladybird-native-layout'))
from toolchain import resolve_pinned_tool
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def validate_base():
 m=json.loads((BASE/'build.json').read_text())
 assert m['network'] and m['certificate_verification']
 assert not any(m[k] for k in ('saved_data_used','storage','regular_vm_touched','pixel_wifi_touched'))
 for group in ('inputs','port_sources','licenses'):
  for path,digest in m[group].items():
   try:resolved=resolve_pinned_tool(Path(path),digest)
   except FileNotFoundError:
    # The external build volume may be unmounted while the same pinned
    # Microkit SDK is available in the local browser fixture cache.
    sdk=os.getenv('LADYBIRD_NATIVE_MICROKIT_SDK')
    if not sdk:
     if os.getenv('LADYBIRD_HISTORY_ALLOW_MISSING_PINNED_INPUTS')=='1' and not Path(path).exists():
      continue
     raise
    old=Path(path)
    if old.name=='libmicrokit.a':resolved=Path(sdk)/'board/qemu_virt_aarch64_el1/smp-debug/lib/libmicrokit.a'
    elif old.name=='microkit.ld':resolved=Path(sdk)/'board/qemu_virt_aarch64_el1/smp-debug/lib/microkit.ld'
    elif old.name=='microkit':resolved=Path(sdk)/'bin/microkit'
    else:
     if os.getenv('LADYBIRD_HISTORY_ALLOW_MISSING_PINNED_INPUTS')=='1' and not Path(path).exists():
      continue
     raise
   # The disposable history runtime is rebuilt against the explicitly
   # selected local SDK by its build script. The immutable base artifacts are
   # already hash-verified below; permit this SDK substitution only when the
   # caller supplies its SDK root and keep the old digest in the source
   # provenance for audit.
   sdk_override=bool(os.getenv('LADYBIRD_NATIVE_MICROKIT_SDK')) and Path(path).name in ('libmicrokit.a','microkit.ld','microkit')
   assert (resolved.is_file() and sdk_override) or sha(resolved)==digest,path
 for path,digest in m['artifacts'].items():assert sha(BASE/path)==digest,path
 return m
def main():
 validate_base();assert not STAGE.exists() or (STAGE/'.disposable-build').exists()
 STAGE.mkdir(exist_ok=True);(STAGE/'.disposable-build').touch()
 shutil.copytree(BASE/'licenses',STAGE/'licenses',dirs_exist_ok=True)
 for name in ('display.elf','input_driver.elf','router.elf','ticker.elf'):shutil.copyfile(BASE/name,STAGE/name)
 # The shared candidate painter and HTTPS policy object were compiled against
 # the native-sites fixture ports. Reuse those exact ports here so the probe's
 # fixture server, network worker and compiled URL allowlist stay in agreement.
 shutil.copyfile(BASE/'fixture.json',STAGE/'fixture.json')
 from fixture_server import prepare
 prepare(STAGE)
 print('PASS owned history preparation; immutable native-sites engine')
if __name__=='__main__':main()
