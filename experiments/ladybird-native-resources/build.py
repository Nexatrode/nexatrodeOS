#!/usr/bin/env python3
import argparse,json,subprocess,concurrent.futures
from pathlib import Path
from prepare import ROOT,HERE,BASE,LAYOUT,STAGE
import sys
sys.path.append(str(Path(__file__).resolve().parents[1]/'ladybird-native-layout'))
from toolchain import manifest_tool
CLANG=str(manifest_tool(ROOT/'build/ladybird-native-layout/build.json','clang'))
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--only',action='append',help='Development rebuild; final validation requires a full build');a=ap.parse_args()
 old=json.loads((LAYOUT/'objects/profile_Probe.cpp.command.json').read_text());flags=old[1:old.index('-c')]
 flags=['-I',str(HERE/'support'),'-I',str(LAYOUT/'support'),'-I',str(ROOT/'build/ladybird-native/overlay'),'-I',str(HERE),'-I',str(STAGE),'-I',str(STAGE/'generated'),'-I',str(STAGE/'source'),'-I',str(STAGE/'source/Libraries'),'-I',str(STAGE/'source/Services'),'-I',str(ROOT/'experiments/ladybird-native-paint'),*flags]
 def cpp(name,source):
  target=STAGE/(name+'.o')
  if a.only and name not in a.only:assert target.is_file(),target;return str(target)
  command=[CLANG+'++',*flags,'-c',str(source),'-o',str(target)]
  (STAGE/(name+'.command.json')).write_text(json.dumps(command,indent=2)+'\n')
  with (STAGE/(name+'.log')).open('w') as log:r=subprocess.run(command,stdout=log,stderr=subprocess.STDOUT)
  if r.returncode:raise RuntimeError((STAGE/(name+'.log')).read_text()[-6500:])
  return str(target)
 jobs=[('painter',HERE/'painter.cpp'),('Resources',HERE/'resources.cpp'),('PackageBackend',HERE/'package_backend.cpp'),('Assets',STAGE/'Assets.cpp')]
 jobs += [(n,STAGE/'profile'/(n+'.cpp')) for n in ('ResourceLoader','ResourceImplementation','EventReceiver','ElementFactory','ParserBridge','HTMLLoop')]
 jobs += [('CoreResource',STAGE/'profile/CoreResource.cpp'),('HTTPHeaderList',STAGE/'source/Libraries/LibHTTP/HeaderList.cpp')]
 if a.only:assert set(a.only)<={n for n,p in jobs}
 with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:objects=list(pool.map(lambda pair:cpp(*pair),jobs))
 byname=dict(zip((n for n,p in jobs),objects));link=json.loads((BASE/'link-command.json').read_text());link[0]=str(manifest_tool(BASE/'build.json','ld.lld'));link[0]=str(manifest_tool(BASE/'build.json','ld.lld'));board=Path(link[link.index('-L')+1]).parent
 cflags=['--target=aarch64-none-elf','-mcpu=cortex-a53','-O2','-g','-ffreestanding','-fno-stack-protector','-ffunction-sections','-fdata-sections','-I',str(HERE),'-I',str(STAGE),'-I',str(ROOT/'build/ladybird-native-paint'),'-I',str(board/'include'),'-I',str(ROOT/'build/netsurf-native/sysroot/include')]
 for name in ('raster','image'):
  with (STAGE/(name+'.log')).open('w') as log:subprocess.run([CLANG,*cflags,'-c',str(HERE/(name+'.c')),'-o',str(STAGE/(name+'.o'))],stdout=log,stderr=subprocess.STDOUT,check=True)
 sddf=Path('/Volumes/untitled/sel4-personal-os/.cache/sddf-personal-os');libs=ROOT/'build/desktop-surfaces/interactive-final/gpu'
 for name in ('router','ticker'):
  subprocess.run([CLANG,*cflags,'-mgeneral-regs-only','-mstrict-align','-fno-builtin','-I',str(sddf/'include'),'-I',str(sddf/'include/microkit'),'-I',str(sddf/'include/sddf/util/custom_libc'),'-c',str(HERE/(name+'.c')),'-o',str(STAGE/(name+'.o'))],check=True)
  subprocess.run([link[0],'-L',str(board/'lib'),'-L',str(libs),str(STAGE/(name+'.o')),'--start-group','-lmicrokit','-lsddf_util_debug','--end-group','-T',str(board/'lib/microkit.ld'),'-o',str(STAGE/(name+'.elf'))],check=True)
 replacements={str(BASE/'painter.o'):byname['painter'],str(BASE/'raster.o'):str(STAGE/'raster.o'),str(ROOT/'build/ladybird-native-forms/ElementFactory.o'):byname['ElementFactory'],str(LAYOUT/'objects/native_parser_bridge.cpp.o'):byname['ParserBridge'],str(BASE/'HTMLLoop.o'):byname['HTMLLoop']}
 assert all(link.count(n)==1 for n in replacements),{n:link.count(n) for n in replacements}
 link=[replacements.get(x,x) for x in link];link[link.index('-o')+1]=str(STAGE/'libweb_probe.elf');link += [o for o in objects if o not in replacements.values()]+[str(STAGE/'image.o')]
 (STAGE/'link-command.json').write_text(json.dumps(link,indent=2)+'\n')
 with (STAGE/'link.log').open('w') as log:r=subprocess.run(link,stdout=log,stderr=subprocess.STDOUT)
 if r.returncode:raise RuntimeError((STAGE/'link.log').read_text()[-10000:])
 (STAGE/'build-mode.json').write_text(json.dumps(dict(full_rebuild=not bool(a.only),selected=a.only))+'\n')
 print('PASS strict native package ResourceLoader link')
if __name__=='__main__':main()
