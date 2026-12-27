#!/usr/bin/env python3
"""Reuse the verified native painting ABI; add an actual Anchor and routed input."""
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
    text=(STAGE/'generated/LibWeb/Bindings/IntrinsicDefinitions.cpp').read_text()
    blocks=re.findall(r'template<>\nWEB_API void Intrinsics::create_web_prototype_and_constructor<HTMLAnchorElementPrototype>\(JS::Realm& realm\)\n\{.*?^\}',text,re.M|re.S);assert len(blocks)==1
    (STAGE/'profile/AnchorIntrinsic.cpp').write_text('#include <LibJS/Runtime/Realm.h>\n#include <LibWeb/Bindings/Intrinsics.h>\n#include <LibWeb/Bindings/InterfaceObject.h>\n#include <LibWeb/Bindings/HTMLElement.h>\n#include <LibWeb/Bindings/HTMLAnchorElement.h>\nnamespace Web::Bindings {\n'+blocks[0]+'\n}\n')
    jobs=[('painter',HERE/'painter.cpp'),('ElementFactory',STAGE/'profile/ElementFactory.cpp'),('Anchor',STAGE/'profile/HTMLAnchorElement.cpp'),('AnchorBinding',STAGE/'generated/LibWeb/Bindings/HTMLAnchorElement.cpp'),('AnchorIntrinsic',STAGE/'profile/AnchorIntrinsic.cpp'),('Hyperlink',STAGE/'source/Libraries/LibWeb/HTML/HTMLHyperlinkElementUtils.cpp'),('LinkInvalidator',STAGE/'source/Libraries/LibWeb/CSS/Invalidation/LinkInvalidator.cpp'),('Node',STAGE/'profile/Node.cpp'),('URLParse',STAGE/'profile/URLParse.cpp'),('Document',STAGE/'profile/Document.cpp')]
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:objects=list(pool.map(lambda pair:cpp(*pair),jobs))
    link=json.loads((BASE/'link-command.json').read_text());link[0]=str(manifest_tool(BASE/'build.json','ld.lld'));link[0]=str(manifest_tool(BASE/'build.json','ld.lld'));board=Path(link[link.index('-L')+1]).parent
    cflags=['--target=aarch64-none-elf','-mcpu=cortex-a53','-O2','-g','-ffreestanding','-fno-stack-protector','-ffunction-sections','-fdata-sections','-I',str(HERE),'-I',str(STAGE),'-I',str(BASE),'-I',str(board/'include')]
    subprocess.run([CLANG,*cflags,'-I',str(ROOT/'build/netsurf-native/sysroot/include'),'-c',str(HERE/'raster.c'),'-o',str(STAGE/'raster.o')],check=True)
    sddf=Path('/Volumes/untitled/sel4-personal-os/.cache/sddf-personal-os')
    libs=ROOT/'build/desktop-surfaces/interactive-final/gpu'
    for name,source in [('router',HERE/'router.c'),('input_driver',STAGE/'profile/InputDriver.c')]:
        subprocess.run([CLANG,*cflags,'-mgeneral-regs-only','-mstrict-align','-fno-builtin','-I',str(sddf/'include'),'-I',str(sddf/'include/microkit'),'-I',str(sddf/'include/sddf/util/custom_libc'),'-c',str(source),'-o',str(STAGE/(name+'.o'))],check=True)
        subprocess.run([link[0],'-L',str(board/'lib'),'-L',str(libs),str(STAGE/(name+'.o')),'--start-group','-lmicrokit','-lsddf_util_debug','--end-group','-T',str(board/'lib/microkit.ld'),'-o',str(STAGE/(name+'.elf'))],check=True)
    url_parse_source=str(LAYOUT/'objects/LibWeb_DOMURL_DOMURL.cpp.o')
    url_rust_integration=str(LAYOUT/'objects/LibURL_RustIntegration.cpp.o')
    unicode_idna=str(LAYOUT/'objects/LibUnicode_IDNA.cpp.o')
    replacements={str(BASE/'painter.o'):objects[0],str(BASE/'raster.o'):str(STAGE/'raster.o'),str(LAYOUT/'objects/native_element_factory.cpp.o'):objects[1],str(LAYOUT/'objects/profile_Node.cpp.o'):objects[7],str(LAYOUT/'objects/profile_Document.cpp.o'):objects[9]}
    assert all(link.count(name)==1 for name in replacements),replacements
    # The latest verified layout fixture may dead-strip DOMURL.cpp because it
    # has no interactive anchors. Add the native URL parser object when it is
    # first needed instead of requiring a nonexistent replacement input.
    assert link.count(url_parse_source) in (0,1)
    url_parse_needs_add=link.count(url_parse_source)==0
    if not url_parse_needs_add:replacements[url_parse_source]=objects[8]
    link=[replacements.get(arg,arg) for arg in link];link[link.index('-o')+1]=str(STAGE/'libweb_probe.elf');link+=objects[2:7]
    # Place newly required URL objects before the static Rust/runtime group so
    # its archive scan sees their unresolved RustIntegration references.
    additions=[]
    if url_parse_needs_add:additions.append(objects[8])
    if link.count(url_rust_integration)==0:additions.append(url_rust_integration)
    if link.count(unicode_idna)==0:additions.append(unicode_idna)
    if additions:link[link.index('--start-group'):link.index('--start-group')]=additions
    (STAGE/'link-command.json').write_text(json.dumps(link,indent=2)+'\n')
    with (STAGE/'link.log').open('w') as log:r=subprocess.run(link,stdout=log,stderr=subprocess.STDOUT)
    if r.returncode:raise RuntimeError((STAGE/'link.log').read_text()[-9000:])
    print('PASS strict native interactive-page link')
if __name__=='__main__':main()
