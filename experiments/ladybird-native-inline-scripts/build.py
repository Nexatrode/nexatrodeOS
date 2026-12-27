# SPDX-License-Identifier: BSD-2-Clause
import json,subprocess
from pathlib import Path
from prepare import ROOT,HERE,BASE,STAGE,validate_base
import fingerprint
def owned_jobs(root,stage):
 sites=root/'build/ladybird-native-sites'
 return [(name,recipe,stage/(name+'.cpp')) for name,recipe in (
  ('HTMLScriptElement',sites/'HTMLScriptElement.command.json'),
  ('Scripts',sites/'scripts.command.json'),
  ('ClassicScript',sites/'ClassicScript.command.json'),
  ('painter',root/'build/ladybird-native-selection/painter.command.json'))]
def main():
 validate_base();jobs=[]
 for name,recipe,source in owned_jobs(ROOT,STAGE):
  old=json.loads(recipe.read_text());jobs.append((name,old,source))
 before=fingerprint.begin(HERE,STAGE,[BASE/'build.json',HERE/'profile.py',*[s for n,c,s in jobs]])
 replacements={};outputs=[];deps=[]
 for name,old,source in jobs:
  target=STAGE/(name+'.o');args=[old[0],'-I',str(STAGE),'-I',str(HERE),*old[1:old.index('-c')],'-MD','-MF',str(STAGE/(name+'.d')),'-c',str(source),'-o',str(target)]
  command=STAGE/(name+'.command.json');command.write_text(json.dumps(args,indent=2)+'\n')
  with (STAGE/(name+'.log')).open('w') as log:r=subprocess.run(args,stdout=log,stderr=subprocess.STDOUT)
  assert r.returncode==0,(STAGE/(name+'.log')).read_text()[-6500:]
  replacements[old[old.index('-o')+1]]=str(target);outputs.extend((target,command));deps+=fingerprint.dependencies(STAGE/(name+'.d'))
 link=json.loads((BASE/'link-command.json').read_text());assert all(link.count(p)==1 for p in replacements)
 link=[replacements.get(p,p) for p in link];link[link.index('-o')+1]=str(STAGE/'libweb_probe.elf')
 (STAGE/'link-command.json').write_text(json.dumps(link,indent=2)+'\n')
 with (STAGE/'link.log').open('w') as log:r=subprocess.run(link,stdout=log,stderr=subprocess.STDOUT)
 assert r.returncode==0,(STAGE/'link.log').read_text()[-8000:]
 outputs += [STAGE/'libweb_probe.elf',STAGE/'link-command.json']
 fingerprint.finish(HERE,STAGE,before,deps,outputs);validate_base();print('PASS four owned native inline lifecycle units strict linked; upstream ParserBoundary inherited')
if __name__=='__main__':main()
