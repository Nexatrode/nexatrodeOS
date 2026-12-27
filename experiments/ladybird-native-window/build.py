#!/usr/bin/env python3
"""Build genuine Window objects and native HTML scheduling over the input ABI."""
import json,subprocess,concurrent.futures,re,argparse
from pathlib import Path
from prepare import ROOT,HERE,BASE,LAYOUT,STAGE
import sys
sys.path.append(str(Path(__file__).resolve().parents[1]/'ladybird-native-layout'))
from toolchain import manifest_tool
CLANG=str(manifest_tool(ROOT/'build/ladybird-native-layout/build.json','clang'))
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--only',action='append',help='Development-only object rebuild; final verification uses a full build');a=ap.parse_args()
    old=json.loads((LAYOUT/'objects/profile_Probe.cpp.command.json').read_text());flags=old[1:old.index('-c')]
    flags=['-I',str(HERE/'support'),'-I',str(HERE),'-I',str(STAGE),'-I',str(STAGE/'generated'),'-I',str(STAGE/'header_override'),'-I',str(ROOT/'experiments/ladybird-native-paint'),*flags]
    def cpp(name,source):
        target=STAGE/(name+'.o')
        if a.only and name not in a.only:
            assert target.is_file(),target
            return str(target)
        with (STAGE/(name+'.log')).open('w') as log:r=subprocess.run([CLANG+'++',*flags,'-c',str(source),'-o',str(target)],stdout=log,stderr=subprocess.STDOUT)
        if r.returncode:raise RuntimeError((STAGE/(name+'.log')).read_text()[-5500:])
        return str(target)
    text=(STAGE/'generated/LibWeb/Bindings/IntrinsicDefinitions.cpp').read_text()
    found=re.findall(r'template<>\nWEB_API void Intrinsics::create_web_prototype_and_constructor<WindowPrototype>\(JS::Realm& realm\)\n\{.*?^\}',text,re.M|re.S);assert len(found)==1
    (STAGE/'profile/WindowIntrinsic.cpp').write_text('#include <LibJS/Runtime/Realm.h>\n#include <LibWeb/Bindings/Intrinsics.h>\n#include <LibWeb/Bindings/InterfaceObject.h>\n#include <LibWeb/Bindings/Window.h>\n#include <LibWeb/Bindings/EventTarget.h>\nnamespace Web::Bindings {\n'+found[0]+'\n}\n')
    profiles=('Window','WindowProxy','WindowResources','BrowsingContext','WindowEnvironmentSettingsObject','WindowTimers','UniversalGlobalScope','Environments','EventDispatcher','Event','Navigable','HTMLLoop','PlatformObject','Probe','WindowIntrinsic','Task')
    originals=('HTML/Timer','PerformanceTimeline/EntryTypes')
    jobs=[('PublicSuffix',STAGE/'generated/LibURL/PublicSuffixData.cpp'),('URLSite',STAGE/'source/Libraries/LibURL/Site.cpp'),('painter',HERE/'painter.cpp'),('WindowHost',HERE/'window_host.cpp'),('NativeLoop',ROOT/'experiments/ladybird-native-page/event_loop.cpp'),('PlatformTimer',STAGE/'source/Libraries/LibWeb/Platform/Timer.cpp'),('GCHeap',STAGE/'source/Libraries/LibGC/Heap.cpp'),('GCTimer',STAGE/'source/Libraries/LibGC/Timer.cpp')]
    jobs += [(n,STAGE/'profile'/(n+'.cpp')) for n in profiles]
    jobs += [('upstream_'+n.replace('/','_'),STAGE/'source/Libraries/LibWeb'/(n+'.cpp')) for n in originals]
    jobs += [('binding_Window',STAGE/'generated/LibWeb/Bindings/Window.cpp')]
    if a.only:assert set(a.only)<={name for name,source in jobs}
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:objects=list(pool.map(lambda pair:cpp(*pair),jobs))
    byname=dict(zip((n for n,p in jobs),objects))
    link=json.loads((BASE/'link-command.json').read_text());link[0]=str(manifest_tool(ROOT/'build/ladybird-native-layout/build.json','ld.lld'));board=Path(link[link.index('-L')+1]).parent
    cflags=['--target=aarch64-none-elf','-mcpu=cortex-a53','-O2','-g','-ffreestanding','-fno-stack-protector','-ffunction-sections','-fdata-sections','-I',str(HERE),'-I',str(STAGE),'-I',str(BASE),'-I',str(ROOT/'build/ladybird-native-paint'),'-I',str(board/'include')]
    subprocess.run([CLANG,*cflags,'-I',str(ROOT/'build/netsurf-native/sysroot/include'),'-c',str(HERE/'raster.c'),'-o',str(STAGE/'raster.o')],check=True)
    sddf=Path('/Volumes/untitled/sel4-personal-os/.cache/sddf-personal-os')
    libs=ROOT/'build/desktop-surfaces/interactive-final/gpu'
    timer_inputs=Path('/Volumes/untitled/sel4-personal-os/.cache/utm-accelerated/pds')
    for name in ('timer_driver.elf','timer_poller.elf'):
        source=timer_inputs/name
        assert source.is_file(),source
        subprocess.run(['cp',str(source),str(STAGE/name)],check=True)
    for name,source in [('router',HERE/'router.c'),('input_driver',STAGE/'profile/InputDriver.c'),('ticker',HERE/'ticker.c')]:
        subprocess.run([CLANG,*cflags,'-mgeneral-regs-only','-mstrict-align','-fno-builtin','-I',str(sddf/'include'),'-I',str(sddf/'include/microkit'),'-I',str(sddf/'include/sddf/util/custom_libc'),'-c',str(source),'-o',str(STAGE/(name+'.o'))],check=True)
        subprocess.run([link[0],'-L',str(board/'lib'),'-L',str(libs),str(STAGE/(name+'.o')),'--start-group','-lmicrokit','-lsddf_util_debug','--end-group','-T',str(board/'lib/microkit.ld'),'-o',str(STAGE/(name+'.elf'))],check=True)
    replacements={str(BASE/'painter.o'):byname['painter'],str(BASE/'raster.o'):str(STAGE/'raster.o'),str(ROOT/'build/ladybird-native-paint/Probe.o'):byname['Probe']}
    replacements[str(LAYOUT/'objects/profile_BrowsingContext.cpp.o')]=byname['BrowsingContext']
    for profile in ('EventDispatcher','Event'):
        replacements[str(BASE/(profile+'.o'))]=byname[profile]
    for profile in ('Environments','Navigable','HTMLLoop','PlatformObject'):
        replacements[str(LAYOUT/'objects'/('profile_'+profile+'.cpp.o'))]=byname[profile]
    replacements[str(LAYOUT/'objects/LibWeb_HTML_EventLoop_Task.cpp.o')]=byname['Task']
    for name,obj in [('NativeLoop','NativeLoop.o'),('PlatformTimer','PlatformTimer.o'),('GCHeap','Libraries_LibGC_Heap.cpp.o'),('GCTimer','Libraries_LibGC_Timer.cpp.o')]:
        replacements[str(ROOT/'build/ladybird-native-page/runtime-objects'/obj)]=byname[name]
    assert all(link.count(name)==1 for name in replacements),{name:link.count(name) for name in replacements}
    link=[replacements.get(arg,arg) for arg in link];link[link.index('-o')+1]=str(STAGE/'libweb_probe.elf')
    link += [obj for obj in objects if obj not in replacements.values()]
    (STAGE/'link-command.json').write_text(json.dumps(link,indent=2)+'\n')
    with (STAGE/'link.log').open('w') as log:r=subprocess.run(link,stdout=log,stderr=subprocess.STDOUT)
    if r.returncode:raise RuntimeError((STAGE/'link.log').read_text()[-9000:])
    (STAGE/'build-mode.json').write_text(json.dumps(dict(full_rebuild=not bool(a.only),selected=a.only))+'\n')
    print('PASS strict genuine Window link')
if __name__=='__main__':main()
