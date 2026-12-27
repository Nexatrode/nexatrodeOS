#!/usr/bin/env python3
import json,shutil,os,subprocess
from pathlib import Path
from prepare import ROOT,HERE,BASE,LAYOUT,STAGE,sha,validate_base
from contract import SYSTEM,POLL_SYSTEM,validate
def files(root):return {str(p):sha(p) for p in root.rglob('*') if p.is_file() and '__pycache__' not in str(p)}
def main():
    from network import validate_donor,NETWORK_IMAGES
    donor=validate_donor()
    for name in NETWORK_IMAGES:assert sha(STAGE/name)==donor['artifacts'][name],name
    m=validate_base();validate(SYSTEM);(STAGE/'input.system').write_text(SYSTEM)
    sdk=next(Path(p).parent.parent for p in m['inputs'] if p.endswith('/bin/microkit'))
    for name in ('display.elf','input_driver.elf','router.elf','ticker.elf','image_decoder.elf'):shutil.copyfile(BASE/name,STAGE/name)
    for label,system,image in (('normal',SYSTEM,'loader.img'),('poll',POLL_SYSTEM,'loader-poll.img')):
        validate(system,poll_only=label=='poll');path=STAGE/('input.system' if label=='normal' else 'poll.system');path.write_text(system)
        with (STAGE/(label+'-compose.log')).open('w') as log:subprocess.run([str(sdk/'bin/microkit'),str(path),'--board','qemu_virt_aarch64_el1','--config','smp-debug','--search-path',str(STAGE),'-o',str(STAGE/image),'-r',str(STAGE/(label+'-report.txt'))],env=dict(os.environ,MICROKIT_SDK=str(sdk)),stdout=log,stderr=subprocess.STDOUT,check=True)
    psl=ROOT/'build/ladybird-native-dom/caches/PublicSuffix/public_suffix_list.dat'
    inputs=dict(m['inputs']);inputs[str(ROOT/'build/netsurf-native/guest-https-js-2x/native.system')]=sha(ROOT/'build/netsurf-native/guest-https-js-2x/native.system');inputs[str(ROOT/'build/netsurf-native/guest-https-js-2x/build.json')]=sha(ROOT/'build/netsurf-native/guest-https-js-2x/build.json');inputs.update(files(ROOT/'experiments/guest-https'));inputs.update(files(ROOT/'rust/vendor/ring-0.17.14'));inputs[str(ROOT/'rust/src/freestanding.rs')]=sha(ROOT/'rust/src/freestanding.rs');inputs[str(STAGE/'fixture-entropy.bin')]=sha(STAGE/'fixture-entropy.bin');inputs[str(psl)]=sha(psl);inputs[str(STAGE/'build-mode.json')]=sha(STAGE/'build-mode.json');inputs[str(BASE/'build.json')]=sha(BASE/'build.json');inputs.update(files(STAGE/'profile'));inputs.update(files(STAGE/'generated'));inputs.update(files(STAGE/'source'));inputs.update(files(STAGE/'assets'));inputs[str(STAGE/'Assets.cpp')]=sha(STAGE/'Assets.cpp');inputs[str(STAGE/'stb_image.h')]=sha(STAGE/'stb_image.h');inputs[str(STAGE/'binding-profile.json')]=sha(STAGE/'binding-profile.json');inputs.update(files(STAGE/'idl'))
    inputs[str(STAGE/'input_handoff.h')]=sha(STAGE/'input_handoff.h');inputs[str(ROOT/'tests/input/driver.c')]=sha(ROOT/'tests/input/driver.c')
    sddf_root=Path(os.getenv('LADYBIRD_NATIVE_SDDF_DIR','/Volumes/untitled/sel4-personal-os/.cache/sddf-personal-os'))
    if (sddf_root/'include').is_dir():inputs.update(files(sddf_root/'include'))
    lib=ROOT/'build/desktop-surfaces/interactive-final/gpu/libsddf_util_debug.a';inputs[str(lib)]=sha(lib)
    for arg in json.loads((STAGE/'link-command.json').read_text()):
        p=Path(arg)
        if p.is_absolute() and p.is_file() and p.suffix in ('.a','.o','.ld'):inputs[str(p)]=sha(p)
    inputs[str(ROOT/'build/netsurf-native/deps/stb/stb_image.h')]=sha(ROOT/'build/netsurf-native/deps/stb/stb_image.h')
    sources=dict(m['port_sources']);sources.update(files(HERE));sources[str(ROOT/'experiments/netsurf-native/network.py')]=sha(ROOT/'experiments/netsurf-native/network.py');sources[str(ROOT/'experiments/netsurf-native/fixtures.py')]=sha(ROOT/'experiments/netsurf-native/fixtures.py');inputs[str(STAGE/'fixture.json')]=sha(STAGE/'fixture.json');inputs[str(STAGE/'fixture_config.h')]=sha(STAGE/'fixture_config.h');inputs[str(STAGE/'test-fixture-tls/ca.der')]=sha(STAGE/'test-fixture-tls/ca.der')
    licenses=STAGE/'licenses';shutil.copytree(BASE/'licenses',licenses,dirs_exist_ok=True)
    shutil.copyfile(ROOT/'build/netsurf-native/deps/stb/LICENSE',licenses/'stb-image-LICENSE.txt')
    (licenses/'native-input-driver-attribution.txt').write_text('Personal OS contributors, 2026. BSD-2-Clause.\nDriver and ring source: tests/input/driver.c and input_handoff.h.\n')
    if sddf_root.is_dir():
        shutil.copyfile(sddf_root/'LICENSE.md',licenses/'sDDF-LICENSE.md')
        shutil.copytree(sddf_root/'LICENSES',licenses/'sDDF-LICENSES',dirs_exist_ok=True)
    else:
        assert (licenses/'sDDF-LICENSE.md').is_file() and (licenses/'sDDF-LICENSES').is_dir()
    result=dict(scope='Native verified HTTPS with CSS, classic JS and bounded PNG/JPEG',upstream_commit=m['upstream_commit'],storage=False,network=True,certificate_verification=True,fixture=json.loads((STAGE/'fixture.json').read_text()),saved_data_used=False,regular_vm_touched=False,pixel_wifi_touched=False,resolution=[1600,1000],scale=2,upstream_event_dispatch=True,native_input_router=True,artifacts={p:sha(STAGE/p) for p in ('https-worker.elf','poller.elf','eth_driver.elf','network_virt_tx.elf','network_virt_rx.elf','network_copy.elf','dhcp_client.elf','rust_entropy_rng.elf','timer_driver.elf','libweb_probe.elf','display.elf','input_driver.elf','router.elf','ticker.elf','image_decoder.elf','loader.img','input.system','loader-poll.img','poll.system')},inputs=inputs,port_sources=sources,licenses=files(licenses))
    (STAGE/'build.json').write_text(json.dumps(result,indent=2)+'\n');print('PASS disposable native interactive-browser image')
if __name__=='__main__':main()
