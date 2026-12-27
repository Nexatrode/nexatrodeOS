#!/usr/bin/env python3
import argparse,json,subprocess,concurrent.futures,re,shutil,os
import sys
from pathlib import Path
from prepare import ROOT,HERE,BASE,LAYOUT,STAGE,validate_base
ORIGINAL=ROOT/'experiments/ladybird-native-images'
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'ladybird-native-layout'))
from toolchain import manifest_tool
from stage_validation import relocate_sdk_search_paths
CLANG=str(manifest_tool(ROOT/'build/ladybird-native-layout/build.json','clang'))
sys.path.append(str(ROOT/'experiments/ladybird-native-layout'))
from adapt import function
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--only',action='append');a=ap.parse_args()
 # Diskless trusted test only: host OS entropy per fixture, finite and
 # excluded from Git. Keep the immutable prerequisite's smaller pool untouched.
 entropy=STAGE/'fixture-entropy.bin'
 if not entropy.exists():entropy.write_bytes(os.urandom(65536))
 assert entropy.stat().st_size==65536
 assembly=''
 for symbol,path in (('roboto',LAYOUT/'assets/Roboto-Regular.ttf'),('roboto_bold',LAYOUT/'assets/Roboto-Bold.ttf'),('roboto_italic',LAYOUT/'assets/Roboto-Italic.ttf'),('roboto_bold_italic',LAYOUT/'assets/Roboto-BoldItalic.ttf'),('entropy',entropy)):
  assembly+=f'.section .rodata.native_{symbol},"a"\n.balign 16\n.global native_{symbol}_start\n.global native_{symbol}_end\nnative_{symbol}_start:\n.incbin "{path}"\nnative_{symbol}_end:\n'
 source=STAGE/'profile/FixtureAssets.S';source.write_text(assembly);asset_object=STAGE/'FixtureAssets.o'
 command=[CLANG,'--target=aarch64-none-elf','-c',str(source),'-o',str(asset_object)]
 (STAGE/'FixtureAssets.command.json').write_text(json.dumps(command,indent=2)+'\n');subprocess.run(command,check=True)
 old=json.loads((BASE/'painter.command.json').read_text());flags=old[1:old.index('-c')]
 flags=['-I',str(ORIGINAL),'-I',str(ORIGINAL/'support'),'-I',str(LAYOUT/'support'),'-I',str(ROOT/'build/ladybird-native/overlay'),'-I',str(HERE),'-I',str(STAGE),'-I',str(STAGE/'generated'),'-I',str(STAGE/'source'),'-I',str(STAGE/'source/Libraries'),*flags]
 def cpp(name,source):
  target=STAGE/(name+'.o')
  if a.only and name not in a.only:assert target.is_file(),target;return str(target)
  command=[CLANG+'++',*flags,*(['-include',str(STAGE/'source/Libraries/LibWeb/DOM/Document.h')] if name in ('binding_HTMLLinkElement','binding_HTMLScriptElement','binding_Document','binding_HTMLImageElement') else []),'-c',str(source),'-o',str(target)];(STAGE/(name+'.command.json')).write_text(json.dumps(command,indent=2)+'\n')
  with (STAGE/(name+'.log')).open('w') as log:r=subprocess.run(command,stdout=log,stderr=subprocess.STDOUT)
  if r.returncode:raise RuntimeError(name+': '+(STAGE/(name+'.log')).read_text()[-8000:])
  return str(target)
 # Keep the stylesheet and generated StyleSheetList symbols from the image
 # prerequisite; only add interfaces owned by this HTTPS/script/image stage.
 names=('HTMLLinkElement','HTMLScriptElement','ErrorEvent','HTMLImageElement','HTMLPictureElement','HTMLSourceElement');text=(STAGE/'generated/LibWeb/Bindings/IntrinsicDefinitions.cpp').read_text();blocks=[]
 for name in names:
  found=re.findall(r'template<>\nWEB_API void Intrinsics::create_web_prototype_and_constructor<'+name+r'Prototype>\(JS::Realm& realm\)\n\{.*?^\}',text,re.M|re.S);assert len(found)==1;blocks+=[found[0]]
 (STAGE/'profile/LinkIntrinsics.cpp').write_text('#include <LibJS/Runtime/Realm.h>\n#include <LibWeb/Bindings/Intrinsics.h>\n#include <LibWeb/Bindings/InterfaceObject.h>\n#include <LibWeb/Bindings/HTMLElement.h>\n#include <LibWeb/Bindings/ImageConstructor.h>\n'+''.join('#include <LibWeb/Bindings/'+n+'.h>\n' for n in names)+'namespace Web::Bindings {\n'+'\n'.join(blocks)+'\n}\n')
 source=(STAGE/'source/Libraries/LibWeb/HTML/HTMLSourceElement.cpp').read_text()
 inserted=function(source,'void HTMLSourceElement::inserted()')
 assert 'media_element->select_resource();' in inserted and 'update_image_children_of_picture(*picture);' in inserted
 picture_only='''void HTMLSourceElement::inserted()
{
    Base::inserted();
    // Media playback is unavailable in this profile. Preserve the real
    // picture/source mutation path used by the supported image pipeline.
    if (auto* picture = as_if<HTMLPictureElement>(parent()))
        update_image_children_of_picture(*picture);
}'''
 adapted=source.replace(inserted,picture_only)
 assert adapted.count('media_element->select_resource();')==0
 (STAGE/'profile/HTMLSourceElement.cpp').write_text(adapted)
 # Some upstream Promise jobs (notably HTMLImageElement.decode rejection)
 # arrive without a handler realm. Route them through the active document's
 # environment, matching the established native image profile.
 window_host=(HERE/'window_host.cpp').read_text()
 window_host=window_host.replace('static Vector<GC::Weak<Web::HTML::Window>> retired;','static Vector<GC::Weak<Web::HTML::Window>> retired;\nstatic GC::Weak<Web::DOM::Document> active_document;')
 window_host=window_host.replace('auto document=GC::make_root(DOM::Document::create(realm,*url));','auto document=GC::make_root(DOM::Document::create(realm,*url));\n active_document=GC::Weak<DOM::Document>{*document};')
 window_host=window_host.replace('VERIFY(realm);GC::Ptr<Web::HTML::EnvironmentSettingsObject> settings=&Web::HTML::principal_realm_settings_object(*realm);','GC::Ptr<Web::HTML::EnvironmentSettingsObject> settings;\n  if(realm)settings=&Web::HTML::principal_realm_settings_object(*realm);\n  else{auto document=active_document.ptr();VERIFY(document);settings=&Web::HTML::principal_realm_settings_object(document->realm());}')
 assert 'if(realm)settings=' in window_host and 'VERIFY(realm);GC::Ptr' not in window_host
 (STAGE/'profile/WindowHost.cpp').write_text(window_host)
 # The package adapter in the image prerequisite owns the current upstream
 # fetch contract (script/CORS/credentials flags). The older HTTPS-local copy
 # predates those arguments and leaves HTMLLinkElement/HTMLScriptElement
 # unresolved after a fresh rebuild.
 jobs=[('painter',HERE/'painter.cpp'),('Resources',ORIGINAL/'resources.cpp'),('PackageBackend',ORIGINAL/'package_backend.cpp'),('Assets',STAGE/'Assets.cpp'),('NativeCSS',ORIGINAL/'native_css.cpp'),('LinkTransport',ORIGINAL/'link_transport.cpp'),('Scripts',ORIGINAL/'scripts.cpp'),('Images',ORIGINAL/'images.cpp')]
 jobs += [('HTTPFunctions',STAGE/'source/Libraries/LibHTTP/HTTP.cpp'),('HTTPS',HERE/'broker.cpp'),('WindowHost',STAGE/'profile/WindowHost.cpp')]
 jobs += [(n,STAGE/'profile'/(n+'.cpp')) for n in ('Document','HTMLLinkElement','Responses','CSSStyleSheet','MediaList','MediaQuery','ElementFactory','LinkIntrinsics','HTMLScriptElement','ClassicScript','Script','ParserBridge','ExceptionReport','ExceptionReporter','EventDispatcher','ErrorEvent','Environments','Node','MimeType','ResourceLoader','HTMLImageElement','ImageRequest','SharedResourceRequest','DecodedImageData','DocumentObserver','SourceSet')]
 jobs += [('HTMLPictureElement',STAGE/'source/Libraries/LibWeb/HTML/HTMLPictureElement.cpp'),('HTMLSourceElement',STAGE/'profile/HTMLSourceElement.cpp')]
 jobs += [('binding_'+n,STAGE/'generated/LibWeb/Bindings'/(n+'.cpp')) for n in ('HTMLLinkElement','HTMLScriptElement','ErrorEvent','Document','Element','HTMLImageElement','HTMLPictureElement','HTMLSourceElement')]
 jobs += [('ImageConstructor',STAGE/'source/Libraries/LibWeb/Bindings/ImageConstructor.cpp')]
 if a.only:assert set(a.only)<={n for n,p in jobs}
 with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:objects=list(pool.map(lambda pair:cpp(*pair),jobs))
 byname=dict(zip((n for n,p in jobs),objects));
 command=[CLANG,'--target=aarch64-none-elf','-mcpu=cortex-a53','-O2','-g','-ffreestanding','-fno-stack-protector','-ffunction-sections','-fdata-sections','-I',str(STAGE),'-I',str(ROOT/'build/netsurf-native/sysroot/include'),'-c',str(ORIGINAL/'image.c'),'-o',str(STAGE/'ImageCodec.o')];subprocess.run(command,check=True);
 manifest=validate_base();link=json.loads((BASE/'link-command.json').read_text());link=relocate_sdk_search_paths(link,manifest);link[0]=str(manifest_tool(BASE/'build.json','ld.lld'))
 replace={str(BASE/(n+'.o')):o for n,o in byname.items() if str(BASE/(n+'.o')) in link}
 replace[str(BASE/'FixtureAssets.o')]=str(asset_object)
 # The image stage has already substituted its owned WindowHost object into
 # its link recipe; replace that exact prerequisite with the HTTPS host.
 replace[str(BASE/'WindowHost.o')]=str(STAGE/'WindowHost.o')
 board=Path(link[link.index('-L')+1]).parent
 raster=[CLANG,'--target=aarch64-none-elf','-mcpu=cortex-a53','-O2','-g','-ffreestanding','-fno-stack-protector','-ffunction-sections','-fdata-sections','-I',str(ORIGINAL),'-I',str(STAGE),'-I',str(ROOT/'build/ladybird-native-paint'),'-I',str(board/'include'),'-I',str(ROOT/'build/netsurf-native/sysroot/include'),'-c',str(HERE/'raster.c'),'-o',str(STAGE/'raster.o')];subprocess.run(raster,check=True)
 replace[str(ROOT/'build/ladybird-native-resources/raster.o')]=str(STAGE/'raster.o')
 assert all(link.count(n)==1 for n in replace),{n:link.count(n) for n in replace}
 replace[str(BASE/'FixtureAssets.o')]=str(asset_object)
 link=[replace.get(x,x) for x in link if not x.endswith('/PNG.o') and not x.endswith('/png.o') and not x.endswith('/image.o')]
 link=[str(STAGE/'ImageCodec.o') if x==str(BASE/'ImageCodec.o') else x for x in link];link[link.index('-o')+1]=str(STAGE/'libweb_probe.elf');link += [o for o in objects if o not in replace.values()]
 (STAGE/'link-command.json').write_text(json.dumps(link,indent=2)+'\n')
 with (STAGE/'link.log').open('w') as log:r=subprocess.run(link,stdout=log,stderr=subprocess.STDOUT)
 if r.returncode:raise RuntimeError((STAGE/'link.log').read_text()[-14000:])
 for name in ('display.elf','input_driver.elf','router.elf','ticker.elf','image_decoder.elf'):shutil.copyfile(BASE/name,STAGE/name)
 (STAGE/'build-mode.json').write_text(json.dumps(dict(full_rebuild=not bool(a.only),selected=a.only))+'\n')
 from network import build_worker
 build_worker(STAGE)
 print('PASS strict native HTTPS pipeline link')
if __name__=='__main__':main()
