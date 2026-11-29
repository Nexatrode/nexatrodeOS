#!/usr/bin/env python3
"""Pin and cross-build the native Ladybird cell/GC bring-up; no personal inputs."""
import argparse, hashlib, io, json, os, re, shutil, subprocess, tarfile
from pathlib import Path
from contract import validate

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
PIN = '162412c81a44f37b9aa5686a431c1c5b0f9dd31c'
LLVM = Path('/opt/homebrew/opt/llvm/bin')

def digest(p): return hashlib.sha256(p.read_bytes()).hexdigest()

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--source', type=Path, default=Path.home()/'github/ladybird')
    ap.add_argument('--inputs', type=Path, required=True)
    ap.add_argument('--output', type=Path, default=ROOT/'build/ladybird-native')
    a = ap.parse_args(); source=a.source.resolve(); out=a.output.resolve(); inputs=a.inputs.resolve()
    assert out.is_relative_to(ROOT/'build') and not out.is_relative_to(source) and not out.is_relative_to(inputs)
    assert not out.exists() or (out/'.disposable-build').is_file()
    out.mkdir(parents=True, exist_ok=True); (out/'.disposable-build').touch()
    env=dict(os.environ, PATH=str(LLVM)+':/opt/homebrew/bin:'+os.environ['PATH'])
    def run(args, log):
        with (out/log).open('w') as f: r=subprocess.run(list(map(str,args)),cwd=ROOT,env=env,stdout=f,stderr=subprocess.STDOUT)
        if r.returncode: raise RuntimeError((out/log).read_text(errors='replace')[-6500:])
    src=out/'source'
    archive=subprocess.check_output(['git','-C',str(source),'archive',PIN,'AK','Libraries/LibGC','Libraries/LibJS','Libraries/LibCore','Libraries/LibSync','Libraries/LibThreading','LICENSE'])
    with tarfile.open(fileobj=io.BytesIO(archive)) as t:
        expected={m.name:hashlib.sha256(t.extractfile(m).read()).hexdigest() for m in t if m.isfile()}
    if not src.exists():
        src.mkdir()
        with tarfile.open(fileobj=io.BytesIO(archive)) as t:t.extractall(src,filter='data')
    original={str(p.relative_to(src)):digest(p) for p in src.rglob('*') if p.is_file()}
    assert original==expected,'pristine snapshot changed; use a fresh disposable output'
    generated=out/'generated';generated.mkdir(exist_ok=True)
    (generated/'AK').mkdir(exist_ok=True)
    text=(src/'AK/Debug.h.in').read_text()
    text=re.sub(r'#\s*cmakedefine01 (\w+)',r'#define \1 0',text)
    (generated/'AK/Debug.h').write_text(text)
    (generated/'AK/Backtrace.h').write_text('#pragma once\n')
    for lib,macro in [('LibGC','GC_API'),('LibJS','JS_API'),('LibCore','CORE_API'),('LibSync','SYNC_API'),('LibThreading','THREADING_API')]:
        d=generated/lib;d.mkdir(exist_ok=True);(d/'Export.h').write_text(f'#pragma once\n#define {macro}\n')
    # A local overlay is the platform port; pristine upstream source is retained.
    overlay=out/'overlay';shutil.copytree(HERE/'include',overlay,dirs_exist_ok=True)
    headers=out/'deps';headers.mkdir(exist_ok=True)
    installed=source/'Build/release/vcpkg_installed/arm64-osx-dynamic/include'
    for name in ('fmt','fast_float','simdutf'):
        if not (headers/name).exists():shutil.copytree(installed/name,headers/name)
    if not (headers/'simdutf.h').exists():shutil.copyfile(installed/'simdutf.h',headers/'simdutf.h')
    simdsrc=source/'Build/vcpkg/buildtrees/simdutf/src/v7.4.0-1ae2bad996.clean'
    if not (headers/'simdutf-src').exists():
        shutil.copytree(simdsrc,headers/'simdutf-src',ignore=shutil.ignore_patterns('.git','tests','benchmarks','tools'))
    cxx=out/'cxx';cxx.mkdir(exist_ok=True)
    config=(LLVM.parent/'include/c++/v1/__config_site').read_text()
    for name in ('THREADS','LOCALIZATION','FILESYSTEM','RANDOM_DEVICE','VENDOR_AVAILABILITY_ANNOTATIONS'):
        config=re.sub(rf'(#define _LIBCPP_HAS_{name}) \d',r'\1 0',config)
    config=config.replace('#define _LIBCPP_PSTL_BACKEND_LIBDISPATCH','#define _LIBCPP_PSTL_BACKEND_SERIAL')
    (cxx/'__config_site').write_text(config)
    sdk=inputs/'sdk';board=sdk/'board/qemu_virt_aarch64_el1/smp-debug'
    env['MICROKIT_SDK']=str(sdk)
    libc=ROOT/'build/netsurf-native/sysroot'
    flags=['--target=aarch64-none-elf','-mcpu=cortex-a53','-std=c++23','-O2','-g','-ffreestanding','-fno-exceptions','-fno-rtti','-fno-stack-protector','-fno-omit-frame-pointer','-ffunction-sections','-fdata-sections','-nostdinc++','-DAK_OS_NEXATRODE=1','-DNDEBUG','-DFMT_HEADER_ONLY','-DFMT_USE_LOCALE=0','-DSIMDUTF_IMPLEMENTATION_ARM64=0','-DSIMDUTF_IMPLEMENTATION_FALLBACK=1','-D_LIBCPP_HAS_NO_PRAGMA_SYSTEM_HEADER','-D_POSIX_C_SOURCE=200809L','-D_DEFAULT_SOURCE','-D_GNU_SOURCE','-Wno-nullability-completeness','-Wno-user-defined-literals','-Wno-unknown-warning-option']
    for p in (overlay,generated,cxx,LLVM.parent/'include/c++/v1',src,src/'Libraries',headers,libc/'include',board/'include'):flags+=['-I',p]
    def tree_hash(directory):
        return hashlib.sha256(json.dumps([(str(p.relative_to(directory)),digest(p)) for p in sorted(directory.rglob('*')) if p.is_file()]).encode()).hexdigest()
    external_headers={str(p):tree_hash(p) for p in (LLVM.parent/'include/c++/v1',libc/'include',board/'include')}
    header_hash=hashlib.sha256(json.dumps([external_headers,[(str(p),digest(p)) for directory in (src,overlay,generated,headers,cxx) for p in sorted(directory.rglob('*')) if p.is_file() and p.suffix in ('.h','.in','')]]).encode()).hexdigest()
    objdir=out/'obj';objdir.mkdir(exist_ok=True);objects=[]
    names='ByteString ByteStringImpl Error FlyString Format GenericLexer JsonArray JsonObject JsonValue LexicalPath NumberFormat String StringBase StringBuilder StringConversions StringUtils StringView Time Utf16View Utf16String Utf16StringData Utf16FlyString Utf8View Utf32View Stream'.split()
    sources=[src/'AK'/(n+'.cpp') for n in names]
    sources += [p for p in (src/'Libraries/LibGC').glob('*.cpp') if p.name not in ('BlockAllocator.cpp',)]
    sources += [src/'Libraries/LibJS/Heap/Cell.cpp',src/'Libraries/LibCore/ElapsedTimer.cpp',HERE/'platform.cpp',HERE/'probe.cpp',headers/'simdutf-src/src/simdutf.cpp']
    for i,p in enumerate(sources):
        obj=objdir/(str(i)+'-'+p.stem+'.o')
        stamp=obj.with_suffix('.json');fingerprint=dict(source=digest(p),headers=header_hash,flags=list(map(str,flags)))
        if not obj.exists() or not stamp.exists() or json.loads(stamp.read_text())!=fingerprint:
            run([LLVM/'clang++',*flags,'-I',headers/'simdutf-src/src','-c',p,'-o',obj],'compile.log')
            stamp.write_text(json.dumps(fingerprint))
        objects.append(obj);print('Built '+p.name,flush=True)
    for name in ('runtime.c','registers.S'):
        obj=objdir/(name+'.o')
        run([LLVM/'clang','--target=aarch64-none-elf','-mcpu=cortex-a53','-O2','-D_GNU_SOURCE','-ffreestanding','-fno-stack-protector','-I',overlay,'-I',libc/'include','-I',board/'include','-c',HERE/name,'-o',obj],'runtime.log');objects.append(obj)
    run(['ld.lld','--gc-sections','-L',board/'lib','-Tmicrokit.ld','-o',out/'libjs_probe.elf',*objects,'--start-group','-lmicrokit',libc/'lib/libc.a',libc/'lib/libm.a','--end-group'],'link.log')
    system='''<system>
  <memory_region name="heap" size="0x2000000" page_size="0x200000" />
  <memory_region name="gc_pool" size="0x2000000" page_size="0x200000" />
  <protection_domain name="ladybird_probe" priority="100" budget="900000" period="1000000" stack_size="0x100000">
    <program_image path="libjs_probe.elf" />
    <map mr="heap" vaddr="0x40000000" perms="rw" setvar_vaddr="native_heap" />
    <map mr="gc_pool" vaddr="0x44000000" perms="rw" setvar_vaddr="native_gc_pool" />
  </protection_domain>
</system>
'''
    validate(system);(out/'probe.system').write_text(system)
    run([sdk/'bin/microkit',out/'probe.system','--board','qemu_virt_aarch64_el1','--config','smp-debug','--search-path',out,'-o',out/'loader.img','-r',out/'report.txt'],'compose.log')
    licenses=out/'licenses';licenses.mkdir(exist_ok=True)
    notices={'Ladybird-BSD-2-Clause.txt':src/'LICENSE','libcxx-Apache-LLVM-exception.txt':LLVM.parent/'LICENSE.TXT','picolibc.txt':ROOT/'build/netsurf-native/deps/picolibc/COPYING.picolibc'}
    for name in ('fmt','fast-float','simdutf'):notices[name+'.txt']=installed.parent/'share'/name/'copyright'
    for name,p in notices.items():shutil.copyfile(p,licenses/name)
    copyrights=sorted({line.strip(' /*\t') for p in src.rglob('*') if p.is_file() for line in p.read_text(errors='replace')[:6000].splitlines() if 'copyright' in line.lower()})
    (licenses/'Ladybird-copyrights.txt').write_text('\n'.join(copyrights)+'\n')
    manifest=dict(upstream_commit=PIN,upstream_archive_sha256=hashlib.sha256(archive).hexdigest(),saved_data_used=False,network=False,storage=False,scope='Native LibJS Cell and LibGC allocation/collection bring-up; no JavaScript parser or VM',upstream_files=original,external_headers=external_headers,compiler_version=subprocess.check_output([LLVM/'clang++','--version'],text=True).splitlines()[0],runtime_inputs={str(p):digest(p) for p in (libc/'lib/libc.a',libc/'lib/libm.a',board/'lib/libmicrokit.a',board/'lib/microkit.ld',sdk/'bin/microkit')},upstream_gc_algorithms_modified=False,port_sources={str(p.relative_to(ROOT)):digest(p) for p in HERE.rglob('*') if p.is_file() and '__pycache__' not in str(p)},dependency_sources={str(p.relative_to(headers)):digest(p) for p in headers.rglob('*') if p.is_file()},licenses={p.name:digest(p) for p in licenses.iterdir() if p.is_file()},artifacts={p.name:digest(p) for p in (out/'libjs_probe.elf',out/'loader.img',out/'probe.system')})
    (out/'build.json').write_text(json.dumps(manifest,indent=2)+'\n');print('PASS native Ladybird cell/GC image built',flush=True)

if __name__=='__main__': main()
