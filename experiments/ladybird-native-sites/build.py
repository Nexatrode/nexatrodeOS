#!/usr/bin/env python3
import argparse,json,subprocess,concurrent.futures,re,shutil,os
from pathlib import Path
from prepare import ROOT,HERE,BASE,LAYOUT,STAGE
ORIGINAL=ROOT/'experiments/ladybird-native-images'
CLANG='/opt/homebrew/opt/llvm/bin/clang'
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--only',action='append');a=ap.parse_args()
 from rust_build import build as build_rust
 build_rust(STAGE)
 # Diskless trusted test only: host OS entropy per fixture, finite and
 # excluded from Git. Keep the immutable prerequisite's smaller pool untouched.
 entropy=STAGE/'fixture-entropy.bin'
 if not entropy.exists():entropy.write_bytes(os.urandom(65536))
 assert entropy.stat().st_size==65536
 assembly=''
 for symbol,path in (('roboto',LAYOUT/'assets/Roboto-Regular.ttf'),('entropy',entropy)):
  assembly+=f'.section .rodata.native_{symbol},"a"\n.balign 16\n.global native_{symbol}_start\n.global native_{symbol}_end\nnative_{symbol}_start:\n.incbin "{path}"\nnative_{symbol}_end:\n'
 source=STAGE/'profile/FixtureAssets.S';source.write_text(assembly);asset_object=STAGE/'FixtureAssets.o'
 command=[CLANG,'--target=aarch64-none-elf','-c',str(source),'-o',str(asset_object)]
 (STAGE/'FixtureAssets.command.json').write_text(json.dumps(command,indent=2)+'\n');subprocess.run(command,check=True)
 old=json.loads((BASE/'painter.command.json').read_text());flags=old[1:old.index('-c')]
 flags=['-I',str(HERE),'-I',str(ORIGINAL),'-I',str(ORIGINAL/'support'),'-I',str(LAYOUT/'support'),'-I',str(ROOT/'build/ladybird-native/overlay'),'-I',str(HERE),'-I',str(STAGE),'-I',str(STAGE/'generated'),'-I',str(STAGE/'source'),'-I',str(STAGE/'source/Libraries'),*flags]
 def cpp(name,source):
  target=STAGE/(name+'.o')
  if a.only and name not in a.only:assert target.is_file(),target;return str(target)
  command=[CLANG+'++',*flags,*(['-include',str(STAGE/'source/Libraries/LibWeb/DOM/Document.h')] if name in ('binding_HTMLLinkElement','binding_HTMLScriptElement','binding_Document','binding_HTMLImageElement') else []),'-c',str(source),'-o',str(target)];(STAGE/(name+'.command.json')).write_text(json.dumps(command,indent=2)+'\n')
  with (STAGE/(name+'.log')).open('w') as log:r=subprocess.run(command,stdout=log,stderr=subprocess.STDOUT)
  if r.returncode:raise RuntimeError(name+': '+(STAGE/(name+'.log')).read_text()[-8000:])
  return str(target)
 names=('HTMLLinkElement','StyleSheetList','HTMLScriptElement','ErrorEvent','HTMLImageElement');text=(STAGE/'generated/LibWeb/Bindings/IntrinsicDefinitions.cpp').read_text();blocks=[]
 for name in names:
  found=re.findall(r'template<>\nWEB_API void Intrinsics::create_web_prototype_and_constructor<'+name+r'Prototype>\(JS::Realm& realm\)\n\{.*?^\}',text,re.M|re.S);assert len(found)==1;blocks+=[found[0].replace('    auto legacy_constructor = realm.create<ImageConstructor>(realm);\n    m_constructors.set("Image"_fly_string, legacy_constructor.ptr());\n','')]
 (STAGE/'profile/LinkIntrinsics.cpp').write_text('#include <LibJS/Runtime/Realm.h>\n#include <LibWeb/Bindings/Intrinsics.h>\n#include <LibWeb/Bindings/InterfaceObject.h>\n#include <LibWeb/Bindings/HTMLElement.h>\n'+''.join('#include <LibWeb/Bindings/'+n+'.h>\n' for n in names)+'namespace Web::Bindings {\n'+'\n'.join(blocks)+'\n}\n')
 jobs=[('painter',HERE/'painter.cpp'),('Resources',ORIGINAL/'resources.cpp'),('PackageBackend',ORIGINAL/'package_backend.cpp'),('Assets',STAGE/'Assets.cpp'),('NativeCSS',HERE/'native_css.cpp'),('LinkTransport',HERE/'link_transport.cpp'),('Scripts',ORIGINAL/'scripts.cpp'),('Images',ORIGINAL/'images.cpp')]
 jobs += [('LayoutHost',HERE/'layout_host.cpp'),('StyleComputer',HERE/'style_computer.cpp'),('DOMElement',HERE/'element.cpp'),('CallbackOperations',HERE/'callback_operations.cpp')]
 jobs += [('HTTPFunctions',STAGE/'source/Libraries/LibHTTP/HTTP.cpp'),('HTTPS',HERE/'broker.cpp'),('WindowHost',HERE/'window_host.cpp')]
 jobs += [(n,STAGE/'profile'/(n+'.cpp')) for n in ('Document','HTMLLinkElement','Responses','CSSStyleSheet','StyleSheetList','MediaList','MediaQuery','ElementFactory','LinkIntrinsics','HTMLScriptElement','ClassicScript','Script','ParserBridge','ExceptionReport','ExceptionReporter','EventDispatcher','ErrorEvent','Environments','Node','MimeType','ResourceLoader','HTMLImageElement','ImageRequest','SharedResourceRequest','DecodedImageData','DocumentObserver','SourceSet')]
 jobs += [('binding_'+n,STAGE/'generated/LibWeb/Bindings'/(n+'.cpp')) for n in ('HTMLLinkElement','StyleSheetList','HTMLScriptElement','ErrorEvent','Document','Element','HTMLImageElement')]
 if a.only:assert set(a.only)<={n for n,p in jobs}
 with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:objects=list(pool.map(lambda pair:cpp(*pair),jobs))
 byname=dict(zip((n for n,p in jobs),objects));
 command=[CLANG,'--target=aarch64-none-elf','-mcpu=cortex-a53','-O2','-g','-ffreestanding','-fno-stack-protector','-ffunction-sections','-fdata-sections','-I',str(STAGE),'-I',str(ROOT/'build/netsurf-native/sysroot/include'),'-c',str(ORIGINAL/'image.c'),'-o',str(STAGE/'ImageCodec.o')];subprocess.run(command,check=True);
 link=json.loads((BASE/'link-command.json').read_text())
 replace={str(BASE/(n+'.o')):o for n,o in byname.items() if str(BASE/(n+'.o')) in link}
 replace[str(BASE/'FixtureAssets.o')]=str(asset_object)
 replace[str(ROOT/'build/ladybird-native-layout/objects/profile_AbstractOperations.cpp.o')]=str(STAGE/'CallbackOperations.o')
 replace[str(ROOT/'build/ladybird-native-layout/objects/profile_Element.cpp.o')]=str(STAGE/'DOMElement.o')
 replace[str(ROOT/'build/ladybird-native-paint/LayoutHost.o')]=str(STAGE/'LayoutHost.o')
 replace[str(ROOT/'build/ladybird-native-layout/objects/profile_StyleComputer.cpp.o')]=str(STAGE/'StyleComputer.o')
 # WindowHost is now provided by the HTTPS prerequisite and replaced above.
 board=Path(link[link.index('-L')+1]).parent
 raster=[CLANG,'--target=aarch64-none-elf','-mcpu=cortex-a53','-O2','-g','-ffreestanding','-fno-stack-protector','-ffunction-sections','-fdata-sections','-I',str(ORIGINAL),'-I',str(STAGE),'-I',str(ROOT/'build/ladybird-native-paint'),'-I',str(board/'include'),'-I',str(ROOT/'build/netsurf-native/sysroot/include'),'-c',str(HERE/'raster.c'),'-o',str(STAGE/'raster.o')];subprocess.run(raster,check=True)
 replace[str(BASE/'raster.o')]=str(STAGE/'raster.o')
 assert all(link.count(n)==1 for n in replace),{n:link.count(n) for n in replace}
 replace[str(BASE/'FixtureAssets.o')]=str(asset_object)
 link=[str(STAGE/'rust-target/aarch64-nexatrode/release/liblibjs_rust.a') if x.endswith('/liblibjs_rust.a') else x for x in link]
 link=[replace.get(x,x) for x in link if not x.endswith('/PNG.o') and not x.endswith('/png.o') and not x.endswith('/image.o')]
 link=[str(STAGE/'ImageCodec.o') if x==str(BASE/'ImageCodec.o') else x for x in link];link[link.index('-o')+1]=str(STAGE/'libweb_probe.elf');link += [o for o in objects if o not in replace.values()]
 (STAGE/'link-command.json').write_text(json.dumps(link,indent=2)+'\n')
 with (STAGE/'link.log').open('w') as log:r=subprocess.run(link,stdout=log,stderr=subprocess.STDOUT)
 if r.returncode:raise RuntimeError((STAGE/'link.log').read_text()[-14000:])
 for name in ('display.elf','input_driver.elf','router.elf','ticker.elf'):shutil.copyfile(BASE/name,STAGE/name)
 (STAGE/'build-mode.json').write_text(json.dumps(dict(full_rebuild=not bool(a.only),selected=a.only))+'\n')
 from network import build_worker
 build_worker(STAGE)
 print('PASS strict native HTTPS pipeline link')
if __name__=='__main__':main()
