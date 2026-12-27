#!/usr/bin/env python3
"""Cross-compile the pinned LibJS VM objects in a separate experimental stage."""
import argparse,concurrent.futures,hashlib,json,os,re,subprocess
from pathlib import Path
from vm_fingerprint import header_inputs
ROOT=Path(__file__).resolve().parents[2]
HERE=Path(__file__).resolve().parent
LLVM=Path('/opt/homebrew/opt/llvm/bin')

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--all',action='store_true');p.add_argument('--generate-only',action='store_true');a=p.parse_args()
    stage=ROOT/'build/ladybird-native-vm';src=stage/'port';assert (stage/'.disposable-build').is_file()
    base=ROOT/'build/ladybird-native';flags=json.loads((base/'obj/0-ByteString.json').read_text())['flags']
    flags=[f for f in flags if f!='-fno-rtti']+['-frtti']
    gen=stage/'generated';gen.mkdir(exist_ok=True)
    for lib in (src/'Libraries').iterdir():
        if lib.is_dir() and lib.name.startswith('Lib'):
            d=gen/lib.name;d.mkdir(exist_ok=True);(d/'Export.h').write_text('#pragma once\n#define '+lib.name[3:].upper()+'_API\n')
    bytecode=gen/'LibJS/Bytecode';bytecode.mkdir(exist_ok=True)
    subprocess.run(['python3',str(src/'Meta/Generators/generate_libjs_bytecode_def_derived.py'),'-i',str(src/'Libraries/LibJS/Bytecode/Bytecode.def'),'-h',str(bytecode/'Op.h'),'-c',str(bytecode/'Op.cpp'),'-x',str(bytecode/'OpCodes.h')],check=True)
    for name in ('LibJS','LibRegex','LibUnicode'):
        matches=list((stage/'rust-target/aarch64-nexatrode/release/build').glob(name.lower()+'_rust/*/out/RustFFI.h'))
        if matches:(gen/name/'RustFFI.h').write_bytes(matches[0].read_bytes())
    extra=['-I',str(HERE/'vm-include'),'-I',str(base/'overlay'),'-I',str(gen),'-I',str(src),'-I',str(src/'Libraries'),'-I',str(stage/'dependencies/simdjson/singleheader'),'-I',str(Path.home()/'github/ladybird/Build/release/vcpkg_installed/arm64-osx-dynamic/include')]
    flags=extra+flags
    obj=stage/'cpp-objects';obj.mkdir(exist_ok=True)
    locale_config=stage/'locale-cxx';locale_config.mkdir(exist_ok=True)
    config=(base/'cxx/__config_site').read_text().replace('#define _LIBCPP_HAS_LOCALIZATION 0','#define _LIBCPP_HAS_LOCALIZATION 1').replace('#define _LIBCPP_LIBC_NEWLIB 0','#define _LIBCPP_LIBC_NEWLIB 1')
    (locale_config/'__config_site').write_text(config)
    if a.generate_only:return
    headers=header_inputs(stage)
    (stage/'cpp-header-inputs.json').write_text(json.dumps(headers,indent=2)+'\n')
    files=[src/'Libraries/LibJS/Runtime/VM.cpp']
    if a.all:
        cmake=(src/'Libraries/LibJS/CMakeLists.txt').read_text();listing=re.search(r'set\(SOURCES\s+(.*?)\n\)',cmake,re.S).group(1)
        files=[src/'Libraries/LibJS'/name for name in listing.split()]+[bytecode/'Op.cpp']
        files=[f for f in files if f.name!='AgentObject.cpp' and f.name!='AsmInterpreter.cpp']+[HERE/'vm_cpp_interpreter.cpp']
    failures=[];selected=[];jobs=[]
    for f in files:
        target=obj/(str(f.relative_to(src/'Libraries')).replace('/','_')+'.o') if f.is_relative_to(src/'Libraries') else obj/(f.name+'.o')
        compile_flags=(['-I',str(locale_config),'-D_LIBCPP_PROVIDES_DEFAULT_RUNE_TABLE'] if f.name=='JSONObject.cpp' else [])+flags
        selected.append(str(target));command=[str(LLVM/'clang++'),*compile_flags,'-c',str(f),'-o',str(target)]
        target.with_suffix('.command.json').write_text(json.dumps(command)+'\n')
        fingerprint=hashlib.sha256(f.read_bytes()+json.dumps([compile_flags,headers]).encode()).hexdigest();stamp=target.with_suffix('.sha256')
        if target.exists() and stamp.exists() and stamp.read_text()==fingerprint:continue
        jobs.append((f,target,command,stamp,fingerprint))
    def compile_one(job):
        f,target,command,stamp,fingerprint=job
        log=target.with_suffix('.log')
        with log.open('w') as out:r=subprocess.run(command,stdout=out,stderr=subprocess.STDOUT)
        if r.returncode:
            return str(f),log.read_text(errors='replace')[-2500:]
        stamp.write_text(fingerprint);print('Built '+f.name,flush=True);return None,None
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
        for failed,error in pool.map(compile_one,jobs):
            if failed:failures.append(failed);print('FAILED '+failed+'\n'+error,flush=True)
    (stage/'cpp-status.json').write_text(json.dumps(dict(failed=failures,all=a.all,objects=selected),indent=2)+'\n')
    if failures:raise SystemExit(1)
if __name__=='__main__':main()
