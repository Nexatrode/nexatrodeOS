# SPDX-License-Identifier: BSD-2-Clause
import json,subprocess
from pathlib import Path
from prepare import ROOT,HERE,BASE,STAGE,validate_base
import fingerprint

def main():
 manifest=validate_base();sites=ROOT/'build/ladybird-native-sites'
 generic=BASE/'HTMLParser.command.json';binding=sites/'binding_HTMLScriptElement.command.json'
 jobs=[
  ('Location',generic,STAGE/'Location.cpp',BASE/'Location.o'),
  ('painter',BASE/'painter.command.json',STAGE/'painter.cpp',BASE/'painter.o'),
  ('binding_Location',binding,STAGE/'generated/LibWeb/Bindings/Location.cpp',BASE/'binding_Location.o'),
  ('FragmentIntrinsic',binding,STAGE/'FragmentIntrinsic.cpp',BASE/'FragmentIntrinsic.o'),
 ]
 profiles=[HERE/name for name in ('prepare.py','bindings.py','location_profile.py','frontend_profile.py','location_api_profile_test.py')]
 subprocess.run(['python3',str(HERE/'location_api_profile_test.py')],check=True,cwd=HERE)
 before=fingerprint.begin(HERE,STAGE,[BASE/'build.json',*profiles,*[source for _,_,source,_ in jobs],*STAGE.joinpath('LibWeb').rglob('*.h')])
 replacements={};dependencies=[];outputs=[]
 for name,recipe,source,replaced in jobs:
  old=json.loads(recipe.read_text());flags=[];index=1
  while index<old.index('-c'):
   option=old[index];index+=1
   if option=='-MD':continue
   if option=='-MF':index+=1;continue
   flags.append(option)
  flags=[str(STAGE/'LibWeb/DOM/Document.h') if flag.endswith('/LibWeb/DOM/Document.h') else flag for flag in flags]
  target=STAGE/(name+'.o');command=STAGE/(name+'.command.json')
  args=[old[0],'-I',str(STAGE/'generated'),'-I',str(STAGE),'-I',str(HERE),*flags,'-MD','-MF',str(STAGE/(name+'.d')),'-c',str(source),'-o',str(target)]
  command.write_text(json.dumps(args,indent=2)+'\n')
  with (STAGE/(name+'.log')).open('w') as log:process=subprocess.run(args,stdout=log,stderr=subprocess.STDOUT)
  assert process.returncode==0,(STAGE/(name+'.log')).read_text()[-7500:]
  outputs.extend((target,command));dependencies.extend(fingerprint.dependencies(STAGE/(name+'.d')));replacements[str(replaced)]=str(target)
 link=json.loads((BASE/'link-command.json').read_text())
 assert all(link.count(path)==1 for path in replacements),[path for path in replacements if link.count(path)!=1]
 link=[replacements.get(path,path) for path in link];link[link.index('-o')+1]=str(STAGE/'libweb_probe.elf')
 (STAGE/'link-command.json').write_text(json.dumps(link,indent=2)+'\n')
 with (STAGE/'link.log').open('w') as log:process=subprocess.run(link,stdout=log,stderr=subprocess.STDOUT)
 assert process.returncode==0,(STAGE/'link.log').read_text()[-12000:]
 outputs.extend((STAGE/'libweb_probe.elf',STAGE/'link-command.json'));fingerprint.finish(HERE,STAGE,before,dependencies,outputs)
 print('PASS four native Location API units strict linked')

if __name__=='__main__':main()
