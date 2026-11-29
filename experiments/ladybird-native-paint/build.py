#!/usr/bin/env python3
"""Strict link using unchanged tested layout ABI and three explicit replacements."""
import hashlib,json,os,subprocess,concurrent.futures
from pathlib import Path
from prepare import ROOT,HERE,BASE,STAGE
CLANG='/opt/homebrew/opt/llvm/bin/clang';CXX=CLANG+'++'
def main():
    flags=json.loads((BASE/'objects/profile_Probe.cpp.command.json').read_text())[1:]
    flags=flags[:flags.index('-c')];flags=['-I',str(HERE),'-I',str(STAGE),*flags]
    def cpp(name,source):
        out=STAGE/(name+'.o');cmd=[CXX,*flags,'-c',str(source),'-o',str(out)]
        with (STAGE/(name+'.log')).open('w') as log:r=subprocess.run(cmd,stdout=log,stderr=subprocess.STDOUT)
        if r.returncode:raise RuntimeError((STAGE/(name+'.log')).read_text()[-4500:])
        return str(out)
    jobs=[('Probe',STAGE/'profile/Probe.cpp'),('LayoutHost',STAGE/'profile/LayoutHost.cpp'),('CSSParser',STAGE/'profile/CSSParser.cpp'),('painter',HERE/'painter.cpp')]
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:objects=list(pool.map(lambda pair:cpp(*pair),jobs))
    link=json.loads((BASE/'link-command.json').read_text());board=Path(link[link.index('-L')+1]).parent
    cflags=['--target=aarch64-none-elf','-mcpu=cortex-a53','-O2','-g','-ffreestanding','-fno-stack-protector','-ffunction-sections','-fdata-sections','-I',str(HERE),'-I',str(STAGE),'-I',str(board/'include')]
    libc=ROOT/'build/netsurf-native/sysroot/include'
    subprocess.run([CLANG,*cflags,'-I',str(libc),'-c',str(HERE/'raster.c'),'-o',str(STAGE/'raster.o')],check=True)
    subprocess.run([CLANG,*cflags,'-mgeneral-regs-only','-mstrict-align','-fno-builtin','-Wall','-Wextra','-Werror','-c',str(HERE/'display.c'),'-o',str(STAGE/'display.o')],check=True)
    subprocess.run([link[0],'-L',str(board/'lib'),str(STAGE/'display.o'),'-lmicrokit','-T',str(board/'lib/microkit.ld'),'-o',str(STAGE/'display.elf')],check=True)
    replacements={str(BASE/'objects'/('profile_'+name+'.cpp.o')):str(STAGE/(name+'.o')) for name in ('Probe','LayoutHost','CSSParser')}
    assert all(link.count(name)==1 for name in replacements)
    link=[replacements.get(arg,arg) for arg in link];link[link.index('-o')+1]=str(STAGE/'libweb_probe.elf');link+=objects[3:]+[str(STAGE/'raster.o')]
    (STAGE/'link-command.json').write_text(json.dumps(link,indent=2)+'\n')
    with (STAGE/'link.log').open('w') as log:r=subprocess.run(link,stdout=log,stderr=subprocess.STDOUT)
    if r.returncode:raise RuntimeError((STAGE/'link.log').read_text()[-7000:])
    print('PASS strict native visible-page link')
if __name__=='__main__':main()
