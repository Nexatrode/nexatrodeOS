#!/usr/bin/env python3
"""Package only the browser, bounded surface and native presentation broker."""
import json,os,shutil,subprocess
from pathlib import Path
from prepare import ROOT,HERE,BASE,STAGE,sha,validate_base
from contract import SYSTEM,validate
def files(root):return {str(p):sha(p) for p in root.rglob('*') if p.is_file() and p.name!='.DS_Store' and '__pycache__' not in p.parts}
def main():
    base=validate_base();validate(SYSTEM);(STAGE/'paint.system').write_text(SYSTEM)
    sdk=next(Path(p).parent.parent for p in base['inputs'] if p.endswith('/bin/microkit'))
    with (STAGE/'compose.log').open('w') as out:
        subprocess.run([str(sdk/'bin/microkit'),str(STAGE/'paint.system'),'--board','qemu_virt_aarch64_el1','--config','smp-debug','--search-path',str(STAGE),'-o',str(STAGE/'loader.img'),'-r',str(STAGE/'report.txt')],env=dict(os.environ,MICROKIT_SDK=str(sdk)),stdout=out,stderr=subprocess.STDOUT,check=True)
    inputs=dict(base['inputs']);inputs[str(BASE/'build.json')]=sha(BASE/'build.json')
    inputs.update(files(STAGE/'profile'));inputs[str(STAGE/'stb_truetype.h')]=sha(STAGE/'stb_truetype.h')
    for a in json.loads((STAGE/'link-command.json').read_text()):
        p=Path(a)
        if p.is_absolute() and p.is_file() and p.suffix in ('.a','.o','.ld'):inputs[str(p)]=sha(p)
    inputs[str(STAGE/'display.o')]=sha(STAGE/'display.o')
    sources=dict(base['port_sources']);sources.update(files(HERE))
    licenses=STAGE/'licenses';shutil.copytree(BASE/'licenses',licenses,dirs_exist_ok=True)
    stb=(STAGE/'stb_truetype.h').read_text();start=stb.rfind('ALTERNATIVE A - MIT License');assert start>0
    (licenses/'stb_truetype-license.txt').write_text(stb[start:])
    m=dict(scope='First visible native Ladybird page; native painter over real upstream layout and glyphs',upstream_commit=base['upstream_commit'],saved_data_used=False,regular_vm_touched=False,pixel_wifi_touched=False,network=False,storage=False,resolution=[1600,1000],scale=2,upstream_painting_pipeline=False,native_software_raster=True,virtio_2d_presentation=True,artifacts={n:sha(STAGE/n) for n in ('libweb_probe.elf','display.elf','loader.img','paint.system')},inputs=inputs,port_sources=sources,licenses=files(licenses))
    (STAGE/'build.json').write_text(json.dumps(m,indent=2)+'\n');print('PASS diskless native visible-page image')
if __name__=='__main__':main()
