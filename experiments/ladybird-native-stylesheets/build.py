#!/usr/bin/env python3
import argparse,json,subprocess,concurrent.futures,re,shutil
from pathlib import Path
from prepare import ROOT,HERE,BASE,LAYOUT,STAGE
import sys
sys.path.append(str(Path(__file__).resolve().parents[1]/'ladybird-native-layout'))
from toolchain import manifest_tool
CLANG=str(manifest_tool(ROOT/'build/ladybird-native-layout/build.json','clang'))
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--only',action='append');a=ap.parse_args()
 old=json.loads((BASE/'painter.command.json').read_text());flags=old[1:old.index('-c')]
 flags=['-I',str(HERE/'support'),'-I',str(LAYOUT/'support'),'-I',str(ROOT/'build/ladybird-native/overlay'),'-I',str(HERE),'-I',str(STAGE),'-I',str(STAGE/'generated'),'-I',str(STAGE/'source'),'-I',str(STAGE/'source/Libraries'),*flags]
 def cpp(name,source):
  target=STAGE/(name+'.o')
  if a.only and name not in a.only:assert target.is_file(),target;return str(target)
  command=[CLANG+'++',*flags,*(['-include',str(STAGE/'source/Libraries/LibWeb/DOM/Document.h')] if name=='binding_HTMLLinkElement' else []),'-c',str(source),'-o',str(target)];(STAGE/(name+'.command.json')).write_text(json.dumps(command,indent=2)+'\n')
  with (STAGE/(name+'.log')).open('w') as log:r=subprocess.run(command,stdout=log,stderr=subprocess.STDOUT)
  if r.returncode:raise RuntimeError(name+': '+(STAGE/(name+'.log')).read_text()[-8000:])
  return str(target)
 # The layout prerequisite already exports the bounded StyleSheetList
 # interface and binding. Add only the newly supported HTMLLinkElement here.
 names=('HTMLLinkElement',);text=(STAGE/'generated/LibWeb/Bindings/IntrinsicDefinitions.cpp').read_text();blocks=[]
 for name in names:
  found=re.findall(r'template<>\nWEB_API void Intrinsics::create_web_prototype_and_constructor<'+name+r'Prototype>\(JS::Realm& realm\)\n\{.*?^\}',text,re.M|re.S);assert len(found)==1;blocks+=found
 (STAGE/'profile/LinkIntrinsics.cpp').write_text('#include <LibJS/Runtime/Realm.h>\n#include <LibWeb/Bindings/Intrinsics.h>\n#include <LibWeb/Bindings/InterfaceObject.h>\n#include <LibWeb/Bindings/HTMLElement.h>\n'+''.join('#include <LibWeb/Bindings/'+n+'.h>\n' for n in names)+'namespace Web::Bindings {\n'+'\n'.join(blocks)+'\n}\n')
 jobs=[('painter',HERE/'painter.cpp'),('Resources',HERE/'resources.cpp'),('PackageBackend',HERE/'package_backend.cpp'),('Assets',STAGE/'Assets.cpp'),('NativeCSS',HERE/'native_css.cpp'),('LinkTransport',HERE/'link_transport.cpp')]
 jobs += [(n,STAGE/'profile'/(n+'.cpp')) for n in ('Document','HTMLLinkElement','Responses','CSSStyleSheet','StyleSheetList','MediaList','MediaQuery','ElementFactory','LinkIntrinsics')]
 jobs += [('binding_'+n,STAGE/'generated/LibWeb/Bindings'/(n+'.cpp')) for n in ('HTMLLinkElement','Document','Element')]
 if a.only:assert set(a.only)<={n for n,p in jobs}
 with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:objects=list(pool.map(lambda pair:cpp(*pair),jobs))
 byname=dict(zip((n for n,p in jobs),objects));link=json.loads((BASE/'link-command.json').read_text());link[0]=str(manifest_tool(BASE/'build.json','ld.lld'))
 replace={str(BASE/(n+'.o')):byname[n] for n in ('painter','Resources','PackageBackend','Assets','ElementFactory')}
 replace.update({str(ROOT/'build/ladybird-native-forms/Document.o'):byname['Document'],str(LAYOUT/'objects/profile_MediaList.cpp.o'):byname['MediaList'],str(LAYOUT/'objects/profile_CSSStyleSheet.cpp.o'):byname['CSSStyleSheet'],str(LAYOUT/'objects/LibWeb_CSS_StyleSheetList.cpp.o'):byname['StyleSheetList'],str(LAYOUT/'objects/native_native_css.cpp.o'):byname['NativeCSS'],str(ROOT/'build/ladybird-native-forms/binding_Document.o'):byname['binding_Document'],str(LAYOUT/'objects/generated_LibWeb_Bindings_Element.cpp.o'):byname['binding_Element']})
 assert all(link.count(n)==1 for n in replace),{n:link.count(n) for n in replace}
 link=[replace.get(x,x) for x in link];link[link.index('-o')+1]=str(STAGE/'libweb_probe.elf');link += [o for o in objects if o not in replace.values()]
 (STAGE/'link-command.json').write_text(json.dumps(link,indent=2)+'\n')
 with (STAGE/'link.log').open('w') as log:r=subprocess.run(link,stdout=log,stderr=subprocess.STDOUT)
 if r.returncode:raise RuntimeError((STAGE/'link.log').read_text()[-14000:])
 for name in ('display.elf','input_driver.elf','router.elf','ticker.elf'):shutil.copyfile(BASE/name,STAGE/name)
 (STAGE/'build-mode.json').write_text(json.dumps(dict(full_rebuild=not bool(a.only),selected=a.only))+'\n')
 print('PASS strict native upstream stylesheet link')
if __name__=='__main__':main()
