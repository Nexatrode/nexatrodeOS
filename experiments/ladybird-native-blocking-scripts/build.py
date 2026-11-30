# SPDX-License-Identifier: BSD-2-Clause
import json,subprocess
from prepare import ROOT,HERE,BASE,STAGE,validate_base
import fingerprint
def main():
 validate_base();inline=ROOT/'build/ladybird-native-inline-scripts'
 jobs=[('HTMLParser',BASE/'HTMLParser.command.json',STAGE/'HTMLParser.cpp'),('ParserBoundary',BASE/'ParserBoundary.command.json',HERE/'bridge.cpp'),('HTMLScriptElement',inline/'HTMLScriptElement.command.json',STAGE/'HTMLScriptElement.cpp'),('Scripts',inline/'Scripts.command.json',STAGE/'Scripts.cpp'),('painter',inline/'painter.command.json',STAGE/'painter.cpp')]
 jobs.append(('HTMLLoop',ROOT/'build/ladybird-native-resources/HTMLLoop.command.json',STAGE/'HTMLLoop.cpp'))
 before=fingerprint.begin(HERE,STAGE,[BASE/'build.json',HERE/'profile.py',HERE/'frontend_profile.py',*[p for n,r,p in jobs]])
 outputs=[];deps=[];replacements={}
 for name,recipe,source in jobs:
  old=json.loads(recipe.read_text());target=STAGE/(name+'.o')
  args=[old[0],'-I',str(STAGE),'-I',str(HERE),*old[1:old.index('-c')],'-MD','-MF',str(STAGE/(name+'.d')),'-c',str(source),'-o',str(target)]
  command=STAGE/(name+'.command.json');command.write_text(json.dumps(args,indent=2)+'\n')
  with (STAGE/(name+'.log')).open('w') as f:r=subprocess.run(args,stdout=f,stderr=subprocess.STDOUT)
  assert r.returncode==0,(STAGE/(name+'.log')).read_text()[-7500:]
  outputs.extend((target,command));deps+=fingerprint.dependencies(STAGE/(name+'.d'))
  replacements[old[old.index('-o')+1]]=str(target)
 link=json.loads((BASE/'link-command.json').read_text());assert all(link.count(p)==1 for p in replacements)
 link=[replacements.get(p,p) for p in link];link[link.index('-o')+1]=str(STAGE/'libweb_probe.elf')
 (STAGE/'link-command.json').write_text(json.dumps(link,indent=2)+'\n')
 with (STAGE/'link.log').open('w') as f:r=subprocess.run(link,stdout=f,stderr=subprocess.STDOUT)
 assert r.returncode==0,(STAGE/'link.log').read_text()[-10000:]
 outputs.extend((STAGE/'libweb_probe.elf',STAGE/'link-command.json'));fingerprint.finish(HERE,STAGE,before,deps,outputs)
 print('PASS six native asynchronous parser/script/frontend/event-loop units strict linked')
if __name__=='__main__':main()
