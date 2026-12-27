#!/usr/bin/env python3
import argparse,json,subprocess,concurrent.futures,re,shutil,os
from pathlib import Path
from prepare import ROOT,HERE,BASE,LAYOUT,STAGE,validate_base
import sys
sys.path.append(str(Path(__file__).resolve().parents[1]/'ladybird-native-layout'))
from toolchain import manifest_tool
def function_definition(text,signature):
 start=text.index(signature);opening=text.index('{',start);depth=1;end=opening+1
 while depth:
  if text[end]=='{':depth+=1
  elif text[end]=='}':depth-=1
  end+=1
 return text[start:end]
def remove_definition(text,signature):
 match=re.search(re.escape(signature)+r'\s*=\s*default;',text)
 if match:return text[:match.start()]+text[match.end():]
 return text.replace(function_definition(text,signature),'\n',1)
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
 for symbol,path in (('roboto',LAYOUT/'assets/Roboto-Regular.ttf'),('roboto_bold',LAYOUT/'assets/Roboto-Bold.ttf'),('roboto_italic',LAYOUT/'assets/Roboto-Italic.ttf'),('roboto_bold_italic',LAYOUT/'assets/Roboto-BoldItalic.ttf'),('source_code_pro',LAYOUT/'assets/SourceCodePro-Regular.ttf'),('source_code_pro_bold',LAYOUT/'assets/SourceCodePro-Bold.ttf'),('source_code_pro_italic',LAYOUT/'assets/SourceCodePro-It.ttf'),('source_code_pro_bold_italic',LAYOUT/'assets/SourceCodePro-BoldIt.ttf'),('entropy',entropy)):
  assembly+=f'.section .rodata.native_{symbol},"a"\n.balign 16\n.global native_{symbol}_start\n.global native_{symbol}_end\nnative_{symbol}_start:\n.incbin "{path}"\nnative_{symbol}_end:\n'
 source=STAGE/'profile/FixtureAssets.S';source.write_text(assembly);asset_object=STAGE/'FixtureAssets.o'
 command=[CLANG,'--target=aarch64-none-elf','-c',str(source),'-o',str(asset_object)]
 (STAGE/'FixtureAssets.command.json').write_text(json.dumps(command,indent=2)+'\n');subprocess.run(command,check=True)
 old=json.loads((BASE/'painter.command.json').read_text());flags=old[1:old.index('-c')]
 flags=['-I',str(HERE/'support'),'-I',str(LAYOUT/'support'),'-I',str(ROOT/'build/ladybird-native/overlay'),'-I',str(HERE),'-I',str(STAGE),'-I',str(STAGE/'generated'),'-I',str(STAGE/'source'),'-I',str(STAGE/'source/Libraries'),*flags]
 def cpp(name,source):
  target=STAGE/(name+'.o')
  if a.only and name not in a.only and not (name=='Bitmap' and 'Images' in a.only):assert target.is_file(),target;return str(target)
  command=[CLANG+'++',*flags,*(['-include',str(STAGE/'source/Libraries/LibWeb/DOM/Document.h')] if name in ('binding_HTMLLinkElement','binding_HTMLScriptElement','binding_Document','binding_HTMLImageElement') else []),'-c',str(source),'-o',str(target)];(STAGE/(name+'.command.json')).write_text(json.dumps(command,indent=2)+'\n')
  with (STAGE/(name+'.log')).open('w') as log:r=subprocess.run(command,stdout=log,stderr=subprocess.STDOUT)
  if r.returncode:raise RuntimeError(name+': '+(STAGE/(name+'.log')).read_text()[-8000:])
  return str(target)
 # Reuse StyleSheetList and its generated binding from the stylesheet stage.
 names=('HTMLLinkElement','HTMLScriptElement','ErrorEvent','HTMLImageElement','HTMLPictureElement','HTMLSourceElement');text=(STAGE/'generated/LibWeb/Bindings/IntrinsicDefinitions.cpp').read_text();blocks=[]
 for name in names:
  found=re.findall(r'template<>\nWEB_API void Intrinsics::create_web_prototype_and_constructor<'+name+r'Prototype>\(JS::Realm& realm\)\n\{.*?^\}',text,re.M|re.S);assert len(found)==1;blocks+=[found[0]]
 (STAGE/'profile/LinkIntrinsics.cpp').write_text('#include <LibJS/Runtime/Realm.h>\n#include <LibWeb/Bindings/Intrinsics.h>\n#include <LibWeb/Bindings/InterfaceObject.h>\n#include <LibWeb/Bindings/HTMLElement.h>\n#include <LibWeb/Bindings/ImageConstructor.h>\n'+''.join('#include <LibWeb/Bindings/'+n+'.h>\n' for n in names)+'namespace Web::Bindings {\n'+'\n'.join(blocks)+'\n}\n')
 window_host=(HERE.parent/'ladybird-native-window'/'window_host.cpp').read_text()
 window_host=window_host.replace('static Vector<GC::Weak<Web::HTML::Window>> retired;','static Vector<GC::Weak<Web::HTML::Window>> retired;\nstatic GC::Weak<Web::DOM::Document> active_document;')
 window_host=window_host.replace('auto document=GC::make_root(DOM::Document::create(realm,*url));','auto document=GC::make_root(DOM::Document::create(realm,*url));\n active_document=GC::Weak<DOM::Document>{*document};')
 window_host=window_host.replace('VERIFY(realm);GC::Ptr<Web::HTML::EnvironmentSettingsObject> settings=&Web::HTML::principal_realm_settings_object(*realm);','GC::Ptr<Web::HTML::EnvironmentSettingsObject> settings;\n  if(realm)settings=&Web::HTML::principal_realm_settings_object(*realm);\n  else{auto document=active_document.ptr();VERIFY(document);settings=&Web::HTML::principal_realm_settings_object(document->realm());}')
 assert 'if(realm)settings=' in window_host and 'VERIFY(realm);GC::Ptr' not in window_host
 (STAGE/'profile/WindowHost.cpp').write_text(window_host)
 bitmap_source=STAGE/'profile/Bitmap.no-destructor.cpp'
 bitmap_text=(STAGE/'source/Libraries/LibGfx/Bitmap.cpp').read_text()
 bitmap_text=remove_definition(bitmap_text,'Bitmap::~Bitmap()')
 bitmap_source.write_text(bitmap_text)
 jobs=[('painter',HERE/'painter.cpp'),('Resources',HERE/'resources.cpp'),('PackageBackend',HERE/'package_backend.cpp'),('Assets',STAGE/'Assets.cpp'),('NativeCSS',HERE/'native_css.cpp'),('NativeCSSFetch',STAGE/'profile/NativeCSSFetch.cpp'),('LinkTransport',HERE/'link_transport.cpp'),('Scripts',HERE/'scripts.cpp'),('Images',HERE/'images.cpp'),('Bitmap',bitmap_source),('WindowHost',STAGE/'profile/WindowHost.cpp')]
 jobs += [(n,STAGE/'profile'/(n+'.cpp')) for n in ('Document','HTMLLinkElement','Responses','CSSStyleSheet','MediaList','MediaQuery','Window','ElementFactory','LinkIntrinsics','HTMLScriptElement','ClassicScript','Script','ParserBridge','ExceptionReport','ExceptionReporter','EventDispatcher','ErrorEvent','AbstractOperations','Environments','Node','MimeType','ResourceLoader','HTMLImageElement','HTMLSourceElement','ImageRequest','SharedResourceRequest','DecodedImageData','DocumentObserver','SourceSet')]
 jobs += [('HTMLPictureElement',STAGE/'source/Libraries/LibWeb/HTML/HTMLPictureElement.cpp')]
 jobs += [('ImageConstructor',STAGE/'source/Libraries/LibWeb/Bindings/ImageConstructor.cpp')]
 jobs += [(n,STAGE/'source/Libraries/LibWeb/CSS'/(n+'.cpp')) for n in ('FeatureQuery','BooleanExpression','Sizing')]
 jobs += [('HTMLNumbers',STAGE/'source/Libraries/LibWeb/HTML/Numbers.cpp')]
 jobs += [('SupportedImageTypes',STAGE/'source/Libraries/LibWeb/HTML/SupportedImageTypes.cpp')]
 jobs += [('CORSSettingAttribute',STAGE/'source/Libraries/LibWeb/HTML/CORSSettingAttribute.cpp')]
 jobs += [('binding_'+n,STAGE/'generated/LibWeb/Bindings'/(n+'.cpp')) for n in ('HTMLLinkElement','HTMLScriptElement','ErrorEvent','Document','Element','HTMLImageElement','HTMLPictureElement','HTMLSourceElement')]
 # The forms stage now owns the upstream HTMLFormElement method bodies. The
 # inherited headless backend contains older copies, so compile a copy without
 # those two methods and replace the inherited object when linking. Keeping
 # this generated from the validated prerequisite makes the replacement
 # reproducible instead of relying on a hand-edited object list.
 headless_source=(BASE/'profile/NativeHeadlessServices.cpp').read_text()
 html_start=headless_source.find('namespace Web::HTML {')
 trusted_start=headless_source.find('namespace Web::TrustedTypes {',html_start)
 assert html_start>=0 and trusted_start>html_start
 headless_source=headless_source[:html_start]+'namespace Web::HTML {}\n'+headless_source[trusted_start:]
 headless_noforms=STAGE/'profile/NativeHeadlessServices.noforms.cpp'
 headless_noforms.write_text(headless_source)
 jobs += [('NativeHeadlessServicesNoForms',headless_noforms)]
 if a.only:assert set(a.only)<={n for n,p in jobs}
 with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:objects=list(pool.map(lambda pair:cpp(*pair),jobs))
 byname=dict(zip((n for n,p in jobs),objects));
 command=[CLANG,'--target=aarch64-none-elf','-mcpu=cortex-a53','-O2','-g','-ffreestanding','-fno-stack-protector','-ffunction-sections','-fdata-sections','-I',str(STAGE),'-I',str(ROOT/'build/netsurf-native/sysroot/include'),'-c',str(HERE/'image.c'),'-o',str(STAGE/'ImageCodec.o')];subprocess.run(command,check=True)
 manifest=validate_base();link=json.loads((BASE/'link-command.json').read_text());link=relocate_sdk_search_paths(link,manifest);link[0]=str(manifest_tool(BASE/'build.json','ld.lld'))
 board=Path(link[link.index('-L')+1]).parent
 client_object=STAGE/'ImageDecodeClient.o'
 client_flags=['--target=aarch64-none-elf','-mcpu=cortex-a53','-O2','-g','-ffreestanding','-fno-stack-protector','-ffunction-sections','-fdata-sections','-mgeneral-regs-only','-mstrict-align','-fno-builtin','-I',str(HERE),'-I',str(board/'include')]
 subprocess.run([CLANG,*client_flags,'-c',str(HERE/'image_decode_client.c'),'-o',str(client_object)],check=True)
 sddf=Path(os.getenv('LADYBIRD_NATIVE_SDDF_DIR','/Volumes/untitled/sel4-personal-os/.cache/sddf-personal-os'))
 gpu=ROOT/'build/desktop-surfaces/interactive-final/gpu'
 service_flags=['--target=aarch64-none-elf','-mcpu=cortex-a53','-O2','-g','-ffreestanding','-fno-stack-protector','-ffunction-sections','-fdata-sections','-mgeneral-regs-only','-mstrict-align','-fno-builtin','-I',str(HERE),'-I',str(board/'include'),'-I',str(sddf/'include'),'-I',str(sddf/'include/microkit'),'-I',str(sddf/'include/sddf/util/custom_libc')]
 decoder_object=STAGE/'ImageDecoderService.o'
 subprocess.run([CLANG,*service_flags,'-c',str(HERE/'decoder_service.c'),'-o',str(decoder_object)],check=True)
 decoder_link=[link[0],'-L',str(board/'lib'),'-L',str(gpu),str(decoder_object),str(STAGE/'ImageCodec.o'),'--start-group','-lmicrokit','-lsddf_util_debug','--end-group','-T',str(board/'lib/microkit.ld'),'-o',str(STAGE/'image_decoder.elf')]
 with (STAGE/'image_decoder-link.log').open('w') as log:r=subprocess.run(decoder_link,stdout=log,stderr=subprocess.STDOUT)
 if r.returncode:raise RuntimeError((STAGE/'image_decoder-link.log').read_text()[-7000:])
 replace={str(BASE/(n+'.o')):o for n,o in byname.items() if str(BASE/(n+'.o')) in link}
 # Callback exceptions are reported through the image profile's patched
 # upstream AbstractOperations implementation. The prerequisite linker list
 # still names the layout profile object, so replace that exact object too.
 abstract_operations=LAYOUT/'objects/profile_AbstractOperations.cpp.o'
 assert link.count(str(abstract_operations))==1
 replace[str(abstract_operations)]=byname['AbstractOperations']
 native_window_object=ROOT/'build/ladybird-native-window/Window.o'
 assert str(native_window_object) in link
 replace[str(native_window_object)]=byname['Window']
 window_host_object=ROOT/'build/ladybird-native-window/WindowHost.o'
 assert str(window_host_object) in link
 replace[str(window_host_object)]=byname['WindowHost']
 # The images-stage sizing source is a targeted update to the layout copy.
 sizing_object=LAYOUT/'objects/LibWeb_CSS_Sizing.cpp.o'
 sizing_count=link.count(str(sizing_object))
 assert sizing_count<=1
 if sizing_count==1:replace[str(sizing_object)]=byname['Sizing']
 replace[str(BASE/'FixtureAssets.o')]=str(asset_object)
 # Replace the layout-only no-image stub with the image-stage adapter, which
 # keeps external stylesheet image fetches fail-closed and lets the real
 # SharedResourceRequest implementation own decoded image data.
 native_css_fetch_object=LAYOUT/'objects/profile_NativeCSSFetch.cpp.o'
 assert link.count(str(native_css_fetch_object))==1
 replace[str(native_css_fetch_object)]=byname['NativeCSSFetch']
 # Responsive image selection uses the image-stage media-query methods; the
 # prerequisite's older MediaQuery object lacks these upstream definitions.
 media_query_object=BASE/'MediaQuery.o'
 assert link.count(str(media_query_object))==1
 replace[str(media_query_object)]=byname['MediaQuery']
 headless_services_object=LAYOUT/'objects/profile_NativeHeadlessServices.cpp.o'
 headless_count=link.count(str(headless_services_object))
 assert headless_count<=1
 if headless_count==1:replace[str(headless_services_object)]=byname['NativeHeadlessServicesNoForms']
 assert all(link.count(n)==1 for n in replace),{n:link.count(n) for n in replace}
 replace[str(BASE/'FixtureAssets.o')]=str(asset_object)
 link=[replace.get(x,x) for x in link if not x.endswith('/PNG.o') and not x.endswith('/png.o') and not x.endswith('/image.o')]
 # Native image frames use upstream Gfx bitmaps, color spaces, and display-list
 # recording. Replace two old target lifetime stubs with upstream destructors,
 # while preserving the remaining no-OS lifetime implementations.
 lifetime_replacements=(
  (LAYOUT/'objects/profile_NativeGfxLifetimes.cpp.o',LAYOUT/'objects/profile_NativeGfxLifetimes.cpp.command.json',LAYOUT/'profile/NativeGfxLifetimes.cpp','ColorSpace::~ColorSpace()','NativeGfxLifetimes.no-colorspace.cpp','NativeGfxLifetimesNoColorSpace.o'),
  (LAYOUT/'objects/profile_NativeViewportResources.cpp.o',LAYOUT/'objects/profile_NativeViewportResources.cpp.command.json',LAYOUT/'profile/NativeViewportResources.cpp','DisplayListResourceStorage::~DisplayListResourceStorage()','NativeViewportResources.no-resource-storage.cpp','NativeViewportResourcesNoStorage.o'),
 )
 for original,command_path,source_path,signature,source_name,object_name in lifetime_replacements:
  source=STAGE/'profile'/source_name
  text=source_path.read_text()
  text=remove_definition(text,signature);source.write_text(text)
  command=json.loads(command_path.read_text());command[command.index('-c')+1]=str(source);command[-1]=str(STAGE/object_name)
  with (STAGE/(object_name+'.log')).open('w') as log:r=subprocess.run(command,stdout=log,stderr=subprocess.STDOUT)
  if r.returncode:raise RuntimeError(object_name+': '+(STAGE/(object_name+'.log')).read_text()[-6000:])
  link=[str(STAGE/object_name) if item==str(original) else item for item in link]
  assert str(STAGE/object_name) in link
 # Native image frames use upstream Gfx bitmaps, color spaces, and display-list
 # recording. The earlier CPU-only image renderer did not need these objects.
 for dependency in (LAYOUT/'objects/LibGfx_ColorSpace.cpp.o',STAGE/'NativeGfxLifetimesNoColorSpace.o',LAYOUT/'objects/LibWeb_Painting_DisplayListRecorder.cpp.o',LAYOUT/'objects/LibWeb_Painting_DisplayListResourceStorage.cpp.o',LAYOUT/'objects/LibWeb_Painting_DisplayList.cpp.o'):
  assert dependency.is_file(),dependency
  if str(dependency) not in link:link.append(str(dependency))
 link.append(str(STAGE/'ImageCodec.o'));link.append(str(client_object));link[link.index('-o')+1]=str(STAGE/'libweb_probe.elf')
 link += [o for o in objects if o not in replace.values() and not (sizing_count==1 and o==byname['Sizing']) and not (headless_count==0 and o==byname['NativeHeadlessServicesNoForms'])]
 (STAGE/'link-command.json').write_text(json.dumps(link,indent=2)+'\n')
 with (STAGE/'link.log').open('w') as log:r=subprocess.run(link,stdout=log,stderr=subprocess.STDOUT)
 if r.returncode:raise RuntimeError((STAGE/'link.log').read_text()[-14000:])
 for name in ('display.elf','input_driver.elf','router.elf','ticker.elf'):shutil.copyfile(BASE/name,STAGE/name)
 (STAGE/'build-mode.json').write_text(json.dumps(dict(full_rebuild=not bool(a.only),selected=a.only))+'\n')
 print('PASS strict native image pipeline link')
if __name__=='__main__':main()
