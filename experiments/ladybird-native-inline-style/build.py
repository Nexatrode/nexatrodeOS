# SPDX-License-Identifier: BSD-2-Clause
import argparse,json,subprocess
from pathlib import Path
from prepare import ROOT,HERE,PARENT,HISTORY_SOURCE,BASE,SITES,STAGE,sha,validate_base
import fingerprint,inline_profile
CLANG='/opt/homebrew/opt/llvm/bin/clang++'
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--baseline',action='store_true');a=ap.parse_args()
 validate_base();generated=inline_profile.validate(STAGE)
 inputs=[BASE/'build.json',STAGE/'generated-inputs.json',PARENT/'broker.cpp',PARENT/'policy.h',STAGE/'fixture.json',STAGE/'test-fixture-tls/ca.der']+[Path(p) for group in ('inputs','outputs') for p in generated[group]]
 old=json.loads((BASE/'painter.command.json').read_text());flags=old[1:old.index('-c')];flags=['-I',str(HERE),'-I',str(STAGE),'-I',str(STAGE/'generated'),'-I',str(HISTORY_SOURCE),*flags]
 # The current shared-sites link already carries the current painter, HTTPS
 # worker adapter and bounded CSS parser. Replace only the inline-style-owned
 # DOM/CSSOM units; using the older history experiment's painter/parser here
 # would drop services added to the shared browser since that checkpoint.
 jobs=[('DOMElement',STAGE/'Element.cpp',SITES/'DOMElement.o'),('CSSStyleProperties',STAGE/'CSSStyleProperties.cpp',SITES/'CSSStyleProperties.o')]
 binding_objects={'HTMLElement':'binding_HTMLElement_inline.o','CSSStyleDeclaration':'binding_CSSStyleDeclaration_inline.o','CSSStyleProperties':'binding_CSSStyleProperties_inline.o'}
 jobs += [('binding_'+name,STAGE/'generated/LibWeb/Bindings'/(name+'.cpp'),SITES/binding_objects[name]) for name in ('HTMLElement','CSSStyleDeclaration','CSSStyleProperties')]
 jobs += [('CSSStyleDeclaration',SITES/'source/Libraries/LibWeb/CSS/CSSStyleDeclaration.cpp',SITES/'CSSStyleDeclaration_inline.o')]
 jobs += [('StyleServices',STAGE/'StyleServices.cpp',SITES/'HeadlessServicesTrustedTypes.o')]
 jobs += [('MutationObserverService',STAGE/'MutationObserverService.cpp',SITES/'MutationObserverService.o')]
 jobs += [('NamedStyles',STAGE/'NamedStyles.cpp',SITES/'InlineStyleNamedStyles.o')]
 before=fingerprint.begin(HERE,STAGE,inputs+[source for name,source,old_object in jobs])
 replace={};outputs=[];deps=[]
 for name,source,old_object in jobs:
  target=STAGE/(name+'.o');cmd=[CLANG,*flags,'-MD','-MF',str(STAGE/(name+'.d')),'-c',str(source),'-o',str(target)];(STAGE/(name+'.command.json')).write_text(json.dumps(cmd,indent=2)+'\n')
  with (STAGE/(name+'.log')).open('w') as out:r=subprocess.run(cmd,stdout=out,stderr=subprocess.STDOUT)
  if r.returncode:raise RuntimeError(name+': '+(STAGE/(name+'.log')).read_text()[-6500:])
  outputs += [target,STAGE/(name+'.command.json')];deps += fingerprint.dependencies(STAGE/(name+'.d'))
  if old_object is not None:replace[str(old_object)]=str(target)
 link=json.loads((BASE/'link-command.json').read_text());assert all(link.count(p)==1 for p in replace),{p:link.count(p) for p in replace}
 if a.baseline:replace.pop(str(SITES/'DOMElement.o'))
 link=[replace.get(p,p) for p in link];link[link.index('-o')+1]=str(STAGE/'libweb_probe.elf');(STAGE/'link-command.json').write_text(json.dumps(link,indent=2)+'\n')
 with (STAGE/'link.log').open('w') as out:r=subprocess.run(link,stdout=out,stderr=subprocess.STDOUT)
 if r.returncode:raise RuntimeError((STAGE/'link.log').read_text()[-6500:])
 from network import build_worker
 build_worker(STAGE)
 (STAGE/'build-mode.json').write_text(json.dumps(dict(development=a.baseline,owned_units=[n for n,s,o in jobs],all_owned_units_rebuilt=True,inherited_engine=True,base_manifest_sha256=sha(BASE/'build.json')))+'\n')
 validate_base();inline_profile.validate(STAGE)
 outputs += [STAGE/name for name in ('libweb_probe.elf','https-worker.elf','link-command.json','build-mode.json')]
 fingerprint.finish(HERE,STAGE,before,deps,outputs)
 print('PASS native inline CSS units compiled and strict link')
if __name__=='__main__':main()
