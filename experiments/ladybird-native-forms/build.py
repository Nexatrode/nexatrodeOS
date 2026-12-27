#!/usr/bin/env python3
"""Build genuine DOM events and bounded text forms over the native input ABI."""
import json,subprocess,concurrent.futures,re
from pathlib import Path
from prepare import ROOT,HERE,BASE,LAYOUT,STAGE
import sys
sys.path.append(str(Path(__file__).resolve().parents[1]/'ladybird-native-layout'))
from toolchain import manifest_tool
CLANG=str(manifest_tool(ROOT/'build/ladybird-native-layout/build.json','clang'))
def main():
    old=json.loads((LAYOUT/'objects/profile_Probe.cpp.command.json').read_text());flags=old[1:old.index('-c')]
    flags=['-I',str(HERE),'-I',str(STAGE),'-I',str(STAGE/'generated'),'-I',str(ROOT/'experiments/ladybird-native-paint'),*flags]
    def cpp(name,source):
        target=STAGE/(name+'.o')
        with (STAGE/(name+'.log')).open('w') as log:r=subprocess.run([CLANG+'++',*flags,'-c',str(source),'-o',str(target)],stdout=log,stderr=subprocess.STDOUT)
        if r.returncode:raise RuntimeError((STAGE/(name+'.log')).read_text()[-5500:])
        return str(target)
    interfaces=('HTMLAnchorElement','HTMLInputElement','HTMLButtonElement','HTMLFormElement','Event','UIEvent','MouseEvent','KeyboardEvent','FocusEvent','InputEvent','SubmitEvent')
    text=(STAGE/'generated/LibWeb/Bindings/IntrinsicDefinitions.cpp').read_text();blocks=[]
    for name in interfaces:
        found=re.findall(r'template<>\nWEB_API void Intrinsics::create_web_prototype_and_constructor<'+name+r'Prototype>\(JS::Realm& realm\)\n\{.*?^\}',text,re.M|re.S);assert len(found)==1,name;blocks+=found
    (STAGE/'profile/FormIntrinsics.cpp').write_text('#include <LibJS/Runtime/Realm.h>\n#include <LibWeb/Bindings/Intrinsics.h>\n#include <LibWeb/Bindings/InterfaceObject.h>\n#include <LibWeb/Bindings/HTMLElement.h>\n'+''.join('#include <LibWeb/Bindings/'+n+'.h>\n' for n in interfaces)+'namespace Web::Bindings {\n'+'\n'.join(blocks)+'\n}\n')
    profiles=('ElementFactory','HTMLInputElement','HTMLButtonElement','HTMLFormElement','FormAssociatedElement','EventTarget','EventDispatcher','FormattingContext','Document','HTMLElement','Event','FormResources','TreeBuilder')
    original=('DOM/IDLEventListener','DOM/DOMEventListener','UIEvents/UIEvent','UIEvents/MouseEvent','UIEvents/KeyboardEvent','UIEvents/FocusEvent','UIEvents/InputEvent','HTML/SubmitEvent','HTML/FormAssociatedElement','Layout/ImageProvider','HighResolutionTime/TimeOrigin')
    jobs=[('painter',HERE/'painter.cpp'),('FormIntrinsics',STAGE/'profile/FormIntrinsics.cpp')]
    jobs += [(n,STAGE/'profile'/(n+'.cpp')) for n in profiles]
    jobs += [('upstream_'+n.replace('/','_'),STAGE/'source/Libraries/LibWeb'/(n+'.cpp')) for n in original if n!='HTML/FormAssociatedElement']
    jobs += [('binding_'+n,STAGE/'generated/LibWeb/Bindings'/(n+'.cpp')) for n in (*interfaces,'EventTarget','Document')]
    # The input fixture's headless helper predates real upstream form cells and
    # contains two form-association methods. Keep its other explicit services,
    # but omit those methods so the genuine HTMLFormElement object owns them.
    headless_source=(ROOT/'experiments/ladybird-native-layout/headless_services.cpp').read_text()
    html_start=headless_source.find('namespace Web::HTML {')
    trusted_start=headless_source.find('namespace Web::TrustedTypes {',html_start)
    assert html_start>=0 and trusted_start>html_start
    headless_source=headless_source[:html_start]+'namespace Web::HTML {}\n'+headless_source[trusted_start:]
    noforms=STAGE/'profile/NativeHeadlessServices.noforms.cpp';noforms.write_text(headless_source)
    jobs.append(('NativeHeadlessServicesNoForms',noforms))
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:objects=list(pool.map(lambda pair:cpp(*pair),jobs))
    byname=dict(zip((n for n,p in jobs),objects))
    link=json.loads((BASE/'link-command.json').read_text());link[0]=str(manifest_tool(BASE/'build.json','ld.lld'));link[0]=str(manifest_tool(BASE/'build.json','ld.lld'));board=Path(link[link.index('-L')+1]).parent
    cflags=['--target=aarch64-none-elf','-mcpu=cortex-a53','-O2','-g','-ffreestanding','-fno-stack-protector','-ffunction-sections','-fdata-sections','-I',str(HERE),'-I',str(STAGE),'-I',str(BASE),'-I',str(ROOT/'build/ladybird-native-paint'),'-I',str(board/'include')]
    subprocess.run([CLANG,*cflags,'-I',str(ROOT/'build/netsurf-native/sysroot/include'),'-c',str(HERE/'raster.c'),'-o',str(STAGE/'raster.o')],check=True)
    sddf=Path('/Volumes/untitled/sel4-personal-os/.cache/sddf-personal-os')
    libs=ROOT/'build/desktop-surfaces/interactive-final/gpu'
    for name,source in [('router',HERE/'router.c'),('input_driver',STAGE/'profile/InputDriver.c')]:
        subprocess.run([CLANG,*cflags,'-mgeneral-regs-only','-mstrict-align','-fno-builtin','-I',str(sddf/'include'),'-I',str(sddf/'include/microkit'),'-I',str(sddf/'include/sddf/util/custom_libc'),'-c',str(source),'-o',str(STAGE/(name+'.o'))],check=True)
        subprocess.run([link[0],'-L',str(board/'lib'),'-L',str(libs),str(STAGE/(name+'.o')),'--start-group','-lmicrokit','-lsddf_util_debug','--end-group','-T',str(board/'lib/microkit.ld'),'-o',str(STAGE/(name+'.elf'))],check=True)
    replacements={str(BASE/'painter.o'):byname['painter'],str(BASE/'raster.o'):str(STAGE/'raster.o'),str(BASE/'ElementFactory.o'):byname['ElementFactory'],str(BASE/'AnchorIntrinsic.o'):byname['FormIntrinsics'],str(BASE/'AnchorBinding.o'):byname['binding_HTMLAnchorElement']}
    replacements[str(LAYOUT/'objects/native_headless_services.cpp.o')]=byname['NativeHeadlessServicesNoForms']
    for profile in ('EventTarget','FormattingContext','FormAssociatedElement','HTMLElement','TreeBuilder'):
        replacements[str(LAYOUT/'objects'/('profile_'+profile+'.cpp.o'))]=byname[profile]
    # The current native-input stage carries a navigation-capable Document
    # object of its own; replace that inherited object with this stage's real
    # focus/form integration rather than looking for the older layout object.
    replacements[str(BASE/'Document.o')]=byname['Document']
    for binding in ('Document','EventTarget'):
        replacements[str(LAYOUT/'objects'/('generated_LibWeb_Bindings_'+binding+'.cpp.o'))]=byname['binding_'+binding]
    assert all(link.count(name)==1 for name in replacements),{name:link.count(name) for name in replacements}
    link=[replacements.get(arg,arg) for arg in link];link[link.index('-o')+1]=str(STAGE/'libweb_probe.elf')
    link += [obj for obj in objects if obj not in replacements.values()]
    (STAGE/'link-command.json').write_text(json.dumps(link,indent=2)+'\n')
    with (STAGE/'link.log').open('w') as log:r=subprocess.run(link,stdout=log,stderr=subprocess.STDOUT)
    if r.returncode:raise RuntimeError((STAGE/'link.log').read_text()[-9000:])
    print('PASS strict native forms link')
if __name__=='__main__':main()
