# SPDX-License-Identifier: BSD-2-Clause
import json,subprocess
from pathlib import Path
from prepare import ROOT,HERE,PARENT,BASE,STAGE,validate_base
import fingerprint
CLANG='/opt/homebrew/opt/llvm/bin/clang++'
def main():
 validate_base()
 inputs=[BASE/'build.json',PARENT/'broker.cpp',PARENT/'policy.h',STAGE/'fixture.json',STAGE/'test-fixture-tls/ca.der']
 before=fingerprint.begin(HERE,STAGE,inputs)
 old=json.loads((BASE/'painter.command.json').read_text());flags=old[1:old.index('-c')]
 flags=['-I',str(HERE),'-I',str(STAGE),*flags]
 objects={}
 for name,source in (('painter',HERE/'painter.cpp'),('HTTPS',PARENT/'broker.cpp')):
  target=STAGE/(name+'.o');cmd=[CLANG,*flags,'-MD','-MF',str(STAGE/(name+'.d')),'-c',str(source),'-o',str(target)]
  (STAGE/(name+'.command.json')).write_text(json.dumps(cmd,indent=2)+'\n')
  with (STAGE/(name+'.log')).open('w') as out:r=subprocess.run(cmd,stdout=out,stderr=subprocess.STDOUT)
  if r.returncode:raise RuntimeError((STAGE/(name+'.log')).read_text()[-6500:])
  objects[str(BASE/(name+'.o'))]=str(target)
 link=json.loads((BASE/'link-command.json').read_text());assert all(link.count(p)==1 for p in objects)
 link=[objects.get(p,p) for p in link];link[link.index('-o')+1]=str(STAGE/'libweb_probe.elf')
 (STAGE/'link-command.json').write_text(json.dumps(link,indent=2)+'\n')
 with (STAGE/'link.log').open('w') as out:r=subprocess.run(link,stdout=out,stderr=subprocess.STDOUT)
 if r.returncode:raise RuntimeError((STAGE/'link.log').read_text()[-6500:])
 from network import build_worker
 build_worker(STAGE)
 (STAGE/'build-mode.json').write_text(json.dumps(dict(owned_units=['painter','HTTPS'],all_owned_units_rebuilt=True,inherited_engine=True,base_manifest_sha256=__import__('prepare').sha(BASE/'build.json')))+'\n')
 validate_base()
 deps=[p for name in ('painter','HTTPS') for p in fingerprint.dependencies(STAGE/(name+'.d'))]
 outputs=[STAGE/name for name in ('painter.o','HTTPS.o','libweb_probe.elf','https-worker.elf','painter.command.json','HTTPS.command.json','link-command.json','build-mode.json')]
 fingerprint.finish(HERE,STAGE,before,deps,outputs)
 print('PASS native history UI/broker rebuilt; strict engine link')
if __name__=='__main__':main()
