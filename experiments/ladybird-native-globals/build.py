# SPDX-License-Identifier: BSD-2-Clause
import json,subprocess
from pathlib import Path
from prepare import ROOT,HERE,BASE,STAGE,validate_base,sha
import fingerprint
def main():
 validate_base();old=json.loads((ROOT/'build/ladybird-native-sites/ParserBoundary.command.json').read_text());source=STAGE/'ParserBoundary.cpp';target=STAGE/'ParserBoundary.o'
 before=fingerprint.begin(HERE,STAGE,[BASE/'build.json',source,HERE/'profile.py'])
 args=[*old[:old.index('-c')],'-MD','-MF',str(STAGE/'ParserBoundary.d'),'-c',str(source),'-o',str(target)]
 (STAGE/'ParserBoundary.command.json').write_text(json.dumps(args,indent=2)+'\n')
 with (STAGE/'ParserBoundary.log').open('w') as log:r=subprocess.run(args,stdout=log,stderr=subprocess.STDOUT)
 assert r.returncode==0,(STAGE/'ParserBoundary.log').read_text()[-8000:]
 link=json.loads((BASE/'link-command.json').read_text());original=old[old.index('-o')+1];assert link.count(original)==1
 link=[str(target) if p==original else p for p in link];link[link.index('-o')+1]=str(STAGE/'libweb_probe.elf')
 (STAGE/'link-command.json').write_text(json.dumps(link,indent=2)+'\n')
 with (STAGE/'link.log').open('w') as log:r=subprocess.run(link,stdout=log,stderr=subprocess.STDOUT)
 assert r.returncode==0,(STAGE/'link.log').read_text()[-8000:]
 outputs=[target,STAGE/'libweb_probe.elf',STAGE/'ParserBoundary.command.json',STAGE/'link-command.json']
 fingerprint.finish(HERE,STAGE,before,fingerprint.dependencies(STAGE/'ParserBoundary.d'),outputs);validate_base()
 print('PASS strict upstream parser-boundary inline realm compile/link; inherited engine unchanged')
if __name__=='__main__':main()
