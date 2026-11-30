# SPDX-License-Identifier: BSD-2-Clause
import json,subprocess
from prepare import ROOT,HERE,BASE,STAGE,validate_base
import fingerprint
def main():
 validate_base();old=json.loads((BASE/'ParserBridge.command.json').read_text())
 jobs=[(name,STAGE/(name+'.cpp')) for name in ('HTMLParser','HTMLTokenizer','FFIHelpers','Microtask')]+[('ParserBoundary',HERE/'bridge.cpp')]
 document_old=json.loads((ROOT/'build/ladybird-native-sites/Document.command.json').read_text())
 jobs.append(('Document',STAGE/'Document.cpp'))
 jobs.append(('ParserProbe',STAGE/'ParserProbe.cpp'))
 before=fingerprint.begin(HERE,STAGE,[BASE/'build.json',HERE/'profile.py',*[p for n,p in jobs]])
 outputs=[];deps=[];objects=[];replacements={}
 for name,source in jobs:
  recipe=document_old if name=='Document' else old
  target=STAGE/(name+'.o');args=[recipe[0],'-I',str(STAGE),'-I',str(HERE),*recipe[1:recipe.index('-c')],'-MD','-MF',str(STAGE/(name+'.d')),'-c',str(source),'-o',str(target)]
  command=STAGE/(name+'.command.json');command.write_text(json.dumps(args,indent=2)+'\n')
  with (STAGE/(name+'.log')).open('w') as f:r=subprocess.run(args,stdout=f,stderr=subprocess.STDOUT)
  assert r.returncode==0,(STAGE/(name+'.log')).read_text()[-7000:]
  outputs.extend((target,command));deps+=fingerprint.dependencies(STAGE/(name+'.d'))
  if name=='Document':replacements[document_old[document_old.index('-o')+1]]=str(target)
  elif name=='ParserProbe':replacements[str(ROOT/'build/ladybird-native-window/Probe.o')]=str(target)
  else:objects.append(str(target))
 link=json.loads((BASE/'link-command.json').read_text());old_object=str(BASE/'ParserBridge.o');assert link.count(old_object)==1
 i=link.index(old_object);link[i:i+1]=objects
 assert all(link.count(p)==1 for p in replacements);link=[replacements.get(p,p) for p in link]
 link[link.index('-o')+1]=str(STAGE/'libweb_probe.elf')
 (STAGE/'link-command.json').write_text(json.dumps(link,indent=2)+'\n')
 with (STAGE/'link.log').open('w') as f:r=subprocess.run(link,stdout=f,stderr=subprocess.STDOUT)
 assert r.returncode==0,(STAGE/'link.log').read_text()[-10000:]
 outputs.extend((STAGE/'libweb_probe.elf',STAGE/'link-command.json'));fingerprint.finish(HERE,STAGE,before,deps,outputs)
 print('PASS actual upstream parser/tokenizer and native boundary strict linked')
if __name__=='__main__':main()
