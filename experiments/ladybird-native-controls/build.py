# SPDX-License-Identifier: BSD-2-Clause
import argparse,json,subprocess
from pathlib import Path
from prepare import ROOT,HERE,BASE,SITES,STAGE,FLEX_SOURCE,sha,validate_base
import fingerprint,controls_profile
CLANG='/opt/homebrew/opt/llvm/bin/clang++'
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--baseline',action='store_true');args=ap.parse_args()
 validate_base();generated=controls_profile.validate(STAGE)
 inputs=[BASE/'build.json',STAGE/'generated-inputs.json',STAGE/'fixture.json',STAGE/'test-fixture-tls/ca.der']+[Path(p) for group in ('inputs','outputs') for p in generated[group]]
 old=json.loads((BASE/'painter.command.json').read_text());flags=['-I',str(HERE),'-I',str(STAGE),'-I',str(STAGE/'generated'),*old[1:old.index('-c')]]
 mode=json.loads((BASE/'build-mode.json').read_text());jobs=[]
 own={'painter':(FLEX_SOURCE if args.baseline else HERE)/'painter.cpp',**{n:STAGE/(n+'.cpp') for n in ('CSSStyleProperties','CSSParser','StyleServices','StyleIntrinsics','NamedStyles','FormattingContext','NativeCSS')},'DOMElement':STAGE/'Element.cpp'}
 for name in mode['owned_units']:
  command=json.loads((BASE/(name+'.command.json')).read_text());source=Path(command[command.index('-c')+1])
  if name.startswith('binding_'):source=STAGE/'generated/LibWeb/Bindings'/(name.removeprefix('binding_')+'.cpp')
  jobs.append((name,own.get(name,source),BASE/(name+'.o')))
 jobs += [('HTMLInputElement',STAGE/'HTMLInputElement.cpp',ROOT/'build/ladybird-native-forms/HTMLInputElement.o'),('binding_HTMLInputElement',STAGE/'generated/LibWeb/Bindings/HTMLInputElement.cpp',ROOT/'build/ladybird-native-forms/binding_HTMLInputElement.o'),('TextInputBox',SITES/'source/Libraries/LibWeb/Layout/TextInputBox.cpp',None),('HTMLNumbers',SITES/'source/Libraries/LibWeb/HTML/Numbers.cpp',None),('NativeFonts',STAGE/'NativeFonts.cpp',ROOT/'build/ladybird-native-layout/objects/profile_NativeFonts.cpp.o'),('raster',HERE/'raster.c',SITES/'raster.o')]
 before=fingerprint.begin(HERE,STAGE,inputs+[s for n,s,o in jobs]);replace={};outputs=[];deps=[]
 for name,source,old_object in jobs:
  target=STAGE/(name+'.o')
  compiler=CLANG;selected=flags
  if name=='raster':
   link=json.loads((BASE/'link-command.json').read_text());board=Path(link[link.index('-L')+1]).parent
   compiler='/opt/homebrew/opt/llvm/bin/clang';selected=['--target=aarch64-none-elf','-mcpu=cortex-a53','-O2','-g','-ffreestanding','-fno-stack-protector','-ffunction-sections','-fdata-sections','-I',str(HERE),'-I',str(ROOT/'experiments/ladybird-native-images'),'-I',str(STAGE),'-I',str(ROOT/'build/ladybird-native-paint'),'-I',str(board/'include'),'-I',str(ROOT/'build/netsurf-native/sysroot/include')]
  cmd=[compiler,*selected,'-MD','-MF',str(STAGE/(name+'.d')),'-c',str(source),'-o',str(target)];(STAGE/(name+'.command.json')).write_text(json.dumps(cmd,indent=2)+'\n')
  with (STAGE/(name+'.log')).open('w') as out:r=subprocess.run(cmd,stdout=out,stderr=subprocess.STDOUT)
  if r.returncode:raise RuntimeError(name+': '+(STAGE/(name+'.log')).read_text()[-7500:])
  outputs += [target,STAGE/(name+'.command.json')];deps+=fingerprint.dependencies(STAGE/(name+'.d'))
  if old_object:replace[str(old_object)]=str(target)
 link=json.loads((BASE/'link-command.json').read_text());assert all(link.count(p)==1 for p in replace),{p:link.count(p) for p in replace}
 if args.baseline:
  for name in ('NativeCSS','FormattingContext'):replace.pop(str(BASE/(name+'.o')))
  replace.pop(str(ROOT/'build/ladybird-native-forms/HTMLInputElement.o'))
 link=[replace.get(p,p) for p in link]+[str(STAGE/(n+'.o')) for n,s,o in jobs if o is None];link[link.index('-o')+1]=str(STAGE/'libweb_probe.elf');(STAGE/'link-command.json').write_text(json.dumps(link,indent=2)+'\n')
 with (STAGE/'link.log').open('w') as out:r=subprocess.run(link,stdout=out,stderr=subprocess.STDOUT)
 if r.returncode:raise RuntimeError((STAGE/'link.log').read_text()[-7500:])
 from network import build_worker
 build_worker(STAGE)
 (STAGE/'build-mode.json').write_text(json.dumps(dict(development=args.baseline,owned_units=[n for n,s,o in jobs],all_owned_units_rebuilt=True,inherited_engine=True,base_manifest_sha256=sha(BASE/'build.json')))+'\n')
 validate_base();controls_profile.validate(STAGE)
 outputs += [STAGE/n for n in ('libweb_probe.elf','https-worker.elf','link-command.json','build-mode.json')];fingerprint.finish(HERE,STAGE,before,deps,outputs)
 print('PASS native text-control units compiled and strict link')
if __name__=='__main__':main()
