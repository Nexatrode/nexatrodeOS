#!/usr/bin/env python3
import json,shutil,os,subprocess
from pathlib import Path
from prepare import ROOT,HERE,BASE,LAYOUT,STAGE,sha,validate_base
from contract import SYSTEM,validate
def files(root):return {str(p):sha(p) for p in root.rglob('*') if p.is_file() and p.name!='.DS_Store' and '__pycache__' not in p.parts}
def main():
    m=validate_base();validate(SYSTEM);(STAGE/'input.system').write_text(SYSTEM)
    sdk=next(Path(p).parent.parent for p in m['inputs'] if p.endswith('/bin/microkit'))
    shutil.copyfile(BASE/'display.elf',STAGE/'display.elf')
    with (STAGE/'compose.log').open('w') as log:subprocess.run([str(sdk/'bin/microkit'),str(STAGE/'input.system'),'--board','qemu_virt_aarch64_el1','--config','smp-debug','--search-path',str(STAGE),'-o',str(STAGE/'loader.img'),'-r',str(STAGE/'report.txt')],env=dict(os.environ,MICROKIT_SDK=str(sdk)),stdout=log,stderr=subprocess.STDOUT,check=True)
    psl=ROOT/'build/ladybird-native-dom/caches/PublicSuffix/public_suffix_list.dat'
    inputs=dict(m['inputs']);inputs[str(psl)]=sha(psl);inputs[str(STAGE/'build-mode.json')]=sha(STAGE/'build-mode.json');inputs[str(BASE/'build.json')]=sha(BASE/'build.json');inputs.update(files(STAGE/'profile'));inputs.update(files(STAGE/'generated'));inputs.update(files(STAGE/'source'))
    for name in ('timer_driver.elf','timer_poller.elf'):
        source=Path('/Volumes/untitled/sel4-personal-os/.cache/utm-accelerated/pds')/name
        assert sha(source)==sha(STAGE/name),name
        inputs[str(source)]=sha(source)
    inputs[str(STAGE/'input_handoff.h')]=sha(STAGE/'input_handoff.h');inputs[str(ROOT/'tests/input/driver.c')]=sha(ROOT/'tests/input/driver.c')
    sddf=Path('/Volumes/untitled/sel4-personal-os/.cache/sddf-personal-os/include');inputs.update(files(sddf))
    lib=ROOT/'build/desktop-surfaces/interactive-final/gpu/libsddf_util_debug.a';inputs[str(lib)]=sha(lib)
    for arg in json.loads((STAGE/'link-command.json').read_text()):
        p=Path(arg)
        if p.is_absolute() and p.is_file() and p.suffix in ('.a','.o','.ld'):inputs[str(p)]=sha(p)
    for name in ('router.o','input_driver.o','ticker.o'):inputs[str(STAGE/name)]=sha(STAGE/name)
    sources=dict(m['port_sources']);sources.update(files(HERE))
    licenses=STAGE/'licenses';shutil.copytree(BASE/'licenses',licenses,dirs_exist_ok=True)
    shutil.copytree(HERE/'notices',licenses/'PublicSuffix',dirs_exist_ok=True)
    shutil.copyfile(psl,licenses/'PublicSuffix/public_suffix_list.dat')
    (licenses/'native-input-driver-attribution.txt').write_text('Personal OS contributors, 2026. BSD-2-Clause.\nDriver and ring source: tests/input/driver.c and input_handoff.h.\n')
    sddf_root=Path('/Volumes/untitled/sel4-personal-os/.cache/sddf-personal-os')
    shutil.copyfile(sddf_root/'LICENSE.md',licenses/'sDDF-LICENSE.md')
    shutil.copytree(sddf_root/'LICENSES',licenses/'sDDF-LICENSES',dirs_exist_ok=True)
    result=dict(scope='Genuine native Window, timers and Promise event scheduling',upstream_commit=m['upstream_commit'],storage=False,network=False,saved_data_used=False,regular_vm_touched=False,pixel_wifi_touched=False,resolution=[1600,1000],scale=2,upstream_event_dispatch=True,native_input_router=True,artifacts={p:sha(STAGE/p) for p in ('libweb_probe.elf','display.elf','input_driver.elf','router.elf','ticker.elf','timer_driver.elf','timer_poller.elf','loader.img','input.system')},inputs=inputs,port_sources=sources,licenses=files(licenses))
    (STAGE/'build.json').write_text(json.dumps(result,indent=2)+'\n');print('PASS disposable native interactive-browser image')
if __name__=='__main__':main()
