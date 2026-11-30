# SPDX-License-Identifier: BSD-2-Clause
import json,subprocess
from pathlib import Path
from prepare import ROOT,HERE,BASE,STAGE,validate_base
import fingerprint
def main():
 m=validate_base();parser=ROOT/'build/ladybird-native-parser';window=ROOT/'build/ladybird-native-window';scripts=ROOT/'build/ladybird-native-scripts';sites=ROOT/'build/ladybird-native-sites'
 generic=BASE/'HTMLParser.command.json';binding=sites/'binding_HTMLScriptElement.command.json'
 sdk=next(Path(p).parent.parent for p in m['inputs'] if p.endswith('/bin/microkit'))
 clock_recipe=STAGE/'Clock.recipe.json'
 clock_recipe.write_text(json.dumps(['/opt/homebrew/opt/llvm/bin/clang','--target=aarch64-none-elf','-mcpu=cortex-a53','-O2','-D_GNU_SOURCE','-ffreestanding','-ffunction-sections','-fdata-sections','-fno-stack-protector','-I',str(ROOT/'experiments/ladybird-native/vm-include'),'-I',str(ROOT/'build/ladybird-native/overlay'),'-I',str(ROOT/'build/netsurf-native/sysroot/include'),'-I',str(next(Path(p).parent.parent/'include' for p in m['inputs'] if p.endswith('/lib/libmicrokit.a'))),'-c',str(HERE/'vm_runtime.c'),'-o',str(ROOT/'build/ladybird-native-vm/vm_runtime.c.o')]))

 def inherited(name,recipe,source):
  command=json.loads(recipe.read_text());return name,recipe,source,command[command.index('-o')+1]
 jobs=[inherited('HTMLParser',generic,STAGE/'HTMLParser.cpp'),inherited('ParserBoundary',BASE/'ParserBoundary.command.json',HERE/'bridge.cpp'),inherited('HTMLScriptElement',BASE/'HTMLScriptElement.command.json',STAGE/'HTMLScriptElement.cpp'),inherited('Scripts',BASE/'Scripts.command.json',STAGE/'Scripts.cpp'),inherited('painter',BASE/'painter.command.json',STAGE/'painter.cpp'),inherited('Document',parser/'Document.command.json',STAGE/'Document.cpp'),('Window',generic,STAGE/'Window.cpp',str(window/'Window.o')),('Task',generic,STAGE/'Task.cpp',str(window/'Task.o')),('PageTransitionEvent',generic,sites/'source/Libraries/LibWeb/HTML/PageTransitionEvent.cpp',None),('binding_PageTransitionEvent',binding,scripts/'generated/LibWeb/Bindings/PageTransitionEvent.cpp',None),('CompletionIntrinsic',binding,STAGE/'CompletionIntrinsic.cpp',None),('Completion',generic,HERE/'completion.cpp',None),('NavigableCompletion',generic,STAGE/'NavigableCompletion.cpp',None),inherited('Clock',clock_recipe,HERE/'vm_runtime.c')]
 profiles=[HERE/n for n in ('profile.py','completion_profile.py','document_profile.py','window_profile.py','scripts_profile.py','frontend_profile.py','element_profile.py')]
 before=fingerprint.begin(HERE,STAGE,[BASE/'build.json',*profiles,*[p for n,r,p,o in jobs],*STAGE.joinpath('LibWeb').rglob('*.h')])
 outputs=[];deps=[];replacements={};extra=[]
 for name,recipe,source,replaced in jobs:
  old=json.loads(recipe.read_text());flags=[];index=1
  while index<old.index('-c'):
   option=old[index];index+=1
   if option=='-MD':continue
   if option=='-MF':index+=1;continue
   flags.append(option)
  target=STAGE/(name+'.o')
  args=[old[0],'-I',str(STAGE),'-I',str(HERE),'-I',str(ROOT/'experiments/ladybird-native-window/support'),*flags,'-MD','-MF',str(STAGE/(name+'.d')),'-c',str(source),'-o',str(target)]
  command=STAGE/(name+'.command.json');command.write_text(json.dumps(args,indent=2)+'\n')
  with (STAGE/(name+'.log')).open('w') as f:process=subprocess.run(args,stdout=f,stderr=subprocess.STDOUT)
  assert process.returncode==0,(STAGE/(name+'.log')).read_text()[-7500:]
  outputs.extend((target,command));deps+=fingerprint.dependencies(STAGE/(name+'.d'))
  if replaced:replacements[replaced]=str(target)
  else:extra.append(str(target))
 link=json.loads((BASE/'link-command.json').read_text());assert all(link.count(p)==1 for p in replacements)
 link=[replacements.get(p,p) for p in link];link[link.index('-o')+1]=str(STAGE/'libweb_probe.elf');link+=extra
 (STAGE/'link-command.json').write_text(json.dumps(link,indent=2)+'\n')
 with (STAGE/'link.log').open('w') as f:process=subprocess.run(link,stdout=f,stderr=subprocess.STDOUT)
 assert process.returncode==0,(STAGE/'link.log').read_text()[-12000:]
 outputs.extend((STAGE/'libweb_probe.elf',STAGE/'link-command.json'));fingerprint.finish(HERE,STAGE,before,deps,outputs)
 print('PASS fourteen native document-completion units strict linked')
if __name__=='__main__':main()
