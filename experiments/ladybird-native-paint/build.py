#!/usr/bin/env python3
"""Strict link using unchanged tested layout ABI and three explicit replacements."""
import hashlib,json,os,subprocess,concurrent.futures
from pathlib import Path
from prepare import ROOT,HERE,BASE,STAGE
import sys
sys.path.append(str(Path(__file__).resolve().parents[1]/'ladybird-native-layout'))
from toolchain import manifest_tool
CLANG=str(manifest_tool(ROOT/'build/ladybird-native-layout/build.json','clang'));CXX=str(manifest_tool(ROOT/'build/ladybird-native-layout/build.json','clang++'))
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
    link=json.loads((BASE/'link-command.json').read_text());link[0]=str(manifest_tool(BASE/'build.json','ld.lld'));board=Path(link[link.index('-L')+1]).parent
    # The visible-paint candidate doesn't throw C++ exceptions. Keep the VM's
    # small exception/typeinfo ABI and omit Skia libc++'s overlapping exception
    # object. A tiny no-throw shim supplies only the base destructor and the
    # zero-valued uncaught-exception count needed by Skia's compiled templates.
    duplicate_abi=next((path for path in link if path.endswith('/profile/skia/exception.o')),None)
    assert duplicate_abi is not None
    link.remove(duplicate_abi)
    exception_abi=STAGE/'exception_abi.o'
    subprocess.run([CLANG,'--target=aarch64-none-elf','-c',str(HERE/'exception_abi.S'),'-o',str(exception_abi)],check=True)
    link.append(str(exception_abi))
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
