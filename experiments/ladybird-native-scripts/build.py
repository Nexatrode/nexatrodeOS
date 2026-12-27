#!/usr/bin/env python3
import argparse,json,subprocess,concurrent.futures,re,shutil,os
from pathlib import Path
from prepare import ROOT,HERE,BASE,LAYOUT,STAGE,validate_base
import sys
sys.path.append(str(Path(__file__).resolve().parents[1]/'ladybird-native-layout'))
from toolchain import manifest_tool
from stage_validation import relocate_sdk_search_paths
CLANG=str(manifest_tool(ROOT/'build/ladybird-native-layout/build.json','clang'))
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--only',action='append');a=ap.parse_args()
 # Diskless trusted test only: host OS entropy per fixture, finite and
 # excluded from Git. Keep the immutable prerequisite's smaller pool untouched.
 entropy=STAGE/'fixture-entropy.bin'
 if not entropy.exists():entropy.write_bytes(os.urandom(65536))
 assert entropy.stat().st_size==65536
 assembly=''
 for symbol,path in (
  ('roboto',LAYOUT/'assets/Roboto-Regular.ttf'),
  ('roboto_bold',LAYOUT/'assets/Roboto-Bold.ttf'),
  ('roboto_italic',LAYOUT/'assets/Roboto-Italic.ttf'),
  ('roboto_bold_italic',LAYOUT/'assets/Roboto-BoldItalic.ttf'),
  ('source_code_pro',LAYOUT/'assets/SourceCodePro-Regular.ttf'),
  ('source_code_pro_bold',LAYOUT/'assets/SourceCodePro-Bold.ttf'),
  ('source_code_pro_italic',LAYOUT/'assets/SourceCodePro-It.ttf'),
  ('source_code_pro_bold_italic',LAYOUT/'assets/SourceCodePro-BoldIt.ttf'),
  ('entropy',entropy),
 ):
  assembly+=f'.section .rodata.native_{symbol},"a"\n.balign 16\n.global native_{symbol}_start\n.global native_{symbol}_end\nnative_{symbol}_start:\n.incbin "{path}"\nnative_{symbol}_end:\n'
 source=STAGE/'profile/FixtureAssets.S';source.write_text(assembly);asset_object=STAGE/'FixtureAssets.o'
 command=[CLANG,'--target=aarch64-none-elf','-c',str(source),'-o',str(asset_object)]
 (STAGE/'FixtureAssets.command.json').write_text(json.dumps(command,indent=2)+'\n');subprocess.run(command,check=True)
 old=json.loads((BASE/'painter.command.json').read_text());flags=old[1:old.index('-c')]
 flags=['-I',str(HERE/'support'),'-I',str(LAYOUT/'support'),'-I',str(ROOT/'build/ladybird-native/overlay'),'-I',str(HERE),'-I',str(STAGE),'-I',str(STAGE/'generated'),'-I',str(STAGE/'source'),'-I',str(STAGE/'source/Libraries'),*flags]
 def cpp(name,source):
  target=STAGE/(name+'.o')
  if a.only and name not in a.only:assert target.is_file(),target;return str(target)
  command=[CLANG+'++',*flags,*(['-include',str(STAGE/'source/Libraries/LibWeb/DOM/Document.h')] if name in ('binding_HTMLLinkElement','binding_HTMLScriptElement','binding_Document') else []),'-c',str(source),'-o',str(target)];(STAGE/(name+'.command.json')).write_text(json.dumps(command,indent=2)+'\n')
  with (STAGE/(name+'.log')).open('w') as log:r=subprocess.run(command,stdout=log,stderr=subprocess.STDOUT)
  if r.returncode:raise RuntimeError(name+': '+(STAGE/(name+'.log')).read_text()[-8000:])
  return str(target)
 # The stylesheet prerequisite already supplies its bounded StyleSheetList
 # implementation and generated binding. This stage adds only the script
 # interfaces, avoiding a second copy of the upstream binding symbols.
 names=('HTMLLinkElement','HTMLScriptElement','ErrorEvent');text=(STAGE/'generated/LibWeb/Bindings/IntrinsicDefinitions.cpp').read_text();blocks=[]
 for name in names:
  found=re.findall(r'template<>\nWEB_API void Intrinsics::create_web_prototype_and_constructor<'+name+r'Prototype>\(JS::Realm& realm\)\n\{.*?^\}',text,re.M|re.S);assert len(found)==1;blocks+=found
 (STAGE/'profile/LinkIntrinsics.cpp').write_text('#include <LibJS/Runtime/Realm.h>\n#include <LibWeb/Bindings/Intrinsics.h>\n#include <LibWeb/Bindings/InterfaceObject.h>\n#include <LibWeb/Bindings/HTMLElement.h>\n'+''.join('#include <LibWeb/Bindings/'+n+'.h>\n' for n in names)+'namespace Web::Bindings {\n'+'\n'.join(blocks)+'\n}\n')
 jobs=[('painter',HERE/'painter.cpp'),('Resources',HERE/'resources.cpp'),('PackageBackend',HERE/'package_backend.cpp'),('Assets',STAGE/'Assets.cpp'),('NativeCSS',HERE/'native_css.cpp'),('LinkTransport',HERE/'link_transport.cpp'),('Scripts',HERE/'scripts.cpp')]
 jobs += [(n,STAGE/'profile'/(n+'.cpp')) for n in ('Document','HTMLLinkElement','Responses','CSSStyleSheet','MediaList','MediaQuery','ElementFactory','LinkIntrinsics','HTMLScriptElement','ClassicScript','ModuleScript','Script','ParserBridge','ExceptionReport','ExceptionReporter','EventDispatcher','ErrorEvent','Environments','Node','MimeType','ResourceLoader')]
 jobs += [('binding_'+n,STAGE/'generated/LibWeb/Bindings'/(n+'.cpp')) for n in ('HTMLLinkElement','HTMLScriptElement','ErrorEvent','Document','Element')]
 if a.only:assert set(a.only)<={n for n,p in jobs}
 with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:objects=list(pool.map(lambda pair:cpp(*pair),jobs))
 byname=dict(zip((n for n,p in jobs),objects));manifest=validate_base();link=json.loads((BASE/'link-command.json').read_text());link=relocate_sdk_search_paths(link,manifest);link[0]=str(manifest_tool(BASE/'build.json','ld.lld'))
 replace={str(BASE/(n+'.o')):o for n,o in byname.items() if str(BASE/(n+'.o')) in link}
 replace.update({str(LAYOUT/'profile/assets.o'):str(asset_object),str(ROOT/'build/ladybird-native-resources/ResourceLoader.o'):byname['ResourceLoader'],str(ROOT/'build/ladybird-native-input/Node.o'):byname['Node'],str(ROOT/'build/ladybird-native-resources/ParserBridge.o'):byname['ParserBridge'],str(ROOT/'build/ladybird-native-window/EventDispatcher.o'):byname['EventDispatcher'],str(ROOT/'build/ladybird-native-window/Environments.o'):byname['Environments']})
 assert all(link.count(n)==1 for n in replace),{n:link.count(n) for n in replace}
 link=[replace.get(x,x) for x in link];link[link.index('-o')+1]=str(STAGE/'libweb_probe.elf');link += [o for o in objects if o not in replace.values()]
 (STAGE/'link-command.json').write_text(json.dumps(link,indent=2)+'\n')
 with (STAGE/'link.log').open('w') as log:r=subprocess.run(link,stdout=log,stderr=subprocess.STDOUT)
 if r.returncode:raise RuntimeError((STAGE/'link.log').read_text()[-14000:])
 for name in ('display.elf','input_driver.elf','router.elf','ticker.elf'):shutil.copyfile(BASE/name,STAGE/name)
 (STAGE/'build-mode.json').write_text(json.dumps(dict(full_rebuild=not bool(a.only),selected=a.only))+'\n')
 print('PASS strict native upstream stylesheet link')
if __name__=='__main__':main()
