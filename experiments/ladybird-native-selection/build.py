# SPDX-License-Identifier: BSD-2-Clause
import json,subprocess
from pathlib import Path
from prepare import ROOT,HERE,BASE,STAGE,sha,validate_base
import fingerprint,selection_profile,rust_inputs

def main():
 validate_base();generated=selection_profile.validate(STAGE)
 mode=json.loads((BASE/'build-mode.json').read_text());jobs=[]
 overlays={name:STAGE/(name+'.cpp') for name in ('CSSStyleProperties','CSSParser','StyleServices','StyleIntrinsics','NamedStyles','FormattingContext','NativeCSS','NativeFonts','HTMLInputElement')};overlays['DOMElement']=STAGE/'Element.cpp';overlays['painter']=HERE/'painter.cpp'
 for name in mode['owned_units']:
  old=json.loads((BASE/(name+'.command.json')).read_text());source=Path(old[old.index('-c')+1])
  if name.startswith('binding_'):source=STAGE/'generated/LibWeb/Bindings'/(name.removeprefix('binding_')+'.cpp')
  jobs.append((name,overlays.get(name,source),BASE/(name+'.o'),old))
 old=json.loads((BASE/'HTMLInputElement.command.json').read_text())
 jobs.append(('FormAssociatedElement',STAGE/'FormAssociatedElement.cpp',ROOT/'build/ladybird-native-forms/FormAssociatedElement.o',old))
 jobs.append(('HTMLOrSVGOrMathMLElement',STAGE/'HTMLOrSVGOrMathMLElement.cpp',ROOT/'build/ladybird-native-layout/objects/LibWeb_HTML_HTMLOrSVGOrMathMLElement.cpp.o',old))
 extra=[HERE/'rust_inputs.py',BASE/'build.json',STAGE/'generated-inputs.json',STAGE/'aarch64-nexatrode.json',STAGE/'fixture.json',STAGE/'test-fixture-tls/ca.der']
 extra += [Path(p) for group in ('inputs','outputs') for p in generated[group]]+[source for name,source,old,cmd in jobs]
 extra += [p for directory in (HERE/'unicode',STAGE/'port') for p in directory.rglob('*') if p.is_file()]
 before=fingerprint.begin(HERE,STAGE,extra)
 from rust_build import build
 build(STAGE)
 outputs=[STAGE/'rust-target/aarch64-nexatrode/release/liblibjs_rust.a',STAGE/'rust-command.json',STAGE/'rust-ffi-identity.json']
 graph=rust_inputs.capture(STAGE/'rust-target/aarch64-nexatrode/release/liblibjs_rust.d',STAGE/'rust-dependencies.json')
 outputs += [STAGE/'rust-dependencies.json',STAGE/'rust-target/aarch64-nexatrode/release/liblibjs_rust.d']
 deps=[Path(path) for path in graph['files']]
 for a,b in json.loads((STAGE/'rust-ffi-identity.json').read_text()).items():deps += [Path(a),Path(b)]
 replacements={};names=[]
 for name,source,original,old in jobs:
  target=STAGE/(name+'.o');flags=['-I',str(STAGE/'overrides'),'-I',str(HERE),'-I',str(STAGE),'-I',str(STAGE/'generated'),*old[1:old.index('-c')]]
  command=[old[0],*flags,'-MD','-MF',str(STAGE/(name+'.d')),'-c',str(source),'-o',str(target)]
  (STAGE/(name+'.command.json')).write_text(json.dumps(command,indent=2)+'\n')
  with (STAGE/(name+'.log')).open('w') as log:result=subprocess.run(command,stdout=log,stderr=subprocess.STDOUT)
  if result.returncode:raise RuntimeError(name+': '+(STAGE/(name+'.log')).read_text()[-6500:])
  replacements[str(original)]=str(target);outputs += [target,STAGE/(name+'.command.json')];deps+=fingerprint.dependencies(STAGE/(name+'.d'));names.append(name)
 link=json.loads((BASE/'link-command.json').read_text());rust=[p for p in link if p.endswith('/liblibjs_rust.a')];assert len(rust)==1
 replacements[rust[0]]=str(STAGE/'rust-target/aarch64-nexatrode/release/liblibjs_rust.a')
 assert all(link.count(p)==1 for p in replacements),{p:link.count(p) for p in replacements}
 link=[replacements.get(p,p) for p in link];link[link.index('-o')+1]=str(STAGE/'libweb_probe.elf');(STAGE/'link-command.json').write_text(json.dumps(link,indent=2)+'\n')
 with (STAGE/'link.log').open('w') as log:result=subprocess.run(link,stdout=log,stderr=subprocess.STDOUT)
 if result.returncode:raise RuntimeError((STAGE/'link.log').read_text()[-8500:])
 from network import build_worker
 build_worker(STAGE)
 (STAGE/'build-mode.json').write_text(json.dumps(dict(development=False,owned_units=names,all_owned_units_rebuilt=True,inherited_engine=True,base_manifest_sha256=sha(BASE/'build.json')))+'\n')
 validate_base();selection_profile.validate(STAGE)
 outputs += [STAGE/name for name in ('libweb_probe.elf','https-worker.elf','link-command.json','build-mode.json')]
 rust_inputs.validate(STAGE/'rust-dependencies.json');fingerprint.finish(HERE,STAGE,before,deps,outputs)
 print('PASS native range bindings, upstream algorithms and actual Unicode archive strict link')
if __name__=='__main__':main()
