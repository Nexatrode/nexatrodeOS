#!/usr/bin/env python3
"""Build native runtime and numeric support for the isolated VM experiment."""
import argparse,hashlib,json,os,subprocess
from pathlib import Path
from vm_fingerprint import header_inputs
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).resolve().parent;LLVM=Path('/opt/homebrew/opt/llvm/bin')

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--denial-test',action='store_true');parser.add_argument('--generate-only',action='store_true');args=parser.parse_args()
    stage=ROOT/'build/ladybird-native-vm';src=stage/'port';base=ROOT/'build/ladybird-native'
    flags=json.loads((base/'obj/0-ByteString.json').read_text())['flags'];flags=[f for f in flags if f!='-fno-rtti']+['-frtti','-ftls-model=local-exec']
    extra=['-DU_STATIC_IMPLEMENTATION','-I',str(stage/'dependencies/icu/port'),'-I',str(stage/'dependencies/tommath'),'-I',str(stage/'dependencies/simdjson/singleheader'),'-I',str(HERE/'vm-include'),'-I',str(base/'overlay'),'-I',str(stage/'generated'),'-I',str(src),'-I',str(src/'Libraries'),'-I',str(stage/'llvm-abi'),'-I',str(Path.home()/'github/ladybird/Build/release/vcpkg_installed/arm64-osx-dynamic/include')];flags=extra+flags
    output=stage/'support-objects';output.mkdir(exist_ok=True)
    textcodec=stage/'generated/LibTextCodec';textcodec.mkdir(exist_ok=True)
    subprocess.run(['python3',str(src/'Meta/Generators/generate_encoding_indexes.py'),'-j',str(src/'Libraries/LibTextCodec/indexes.json'),'-h',str(textcodec/'LookupTables.h'),'-c',str(textcodec/'LookupTables.cpp')],check=True)
    sources=[p for p in (src/'Libraries/LibGC').glob('*.cpp') if p.name!='BlockAllocator.cpp']
    # LibGC has many independent cell allocators and keeps a chunk dedicated
    # to its original type. Reserve one block at a time in the bounded VM.
    platform=stage/'platform-vm.cpp';platform.write_text((HERE/'platform.cpp').read_text().replace('2*1024*1024','HeapBlock::BLOCK_SIZE'))
    random=stage/'random-native.cpp';text=(src/'AK/Random.cpp').read_text();text=text.replace('#if defined(AK_OS_SERENITY) || defined(AK_OS_ANDROID)', '#if defined(AK_OS_NEXATRODE)\n    (void)buf; (void)size; return Error::from_errno(ENOTSUP);\n#elif defined(AK_OS_SERENITY) || defined(AK_OS_ANDROID)');random.write_text(text)
    sources += [src/'Libraries/LibCore/ElapsedTimer.cpp',platform,random,HERE/'vm_support.cpp',HERE/'vm_file_policy.cpp',HERE/'vm_probe.cpp',src/'AK/Base64.cpp',src/'AK/MemoryStream.cpp',src/'Libraries/LibCore/ImmutableBytes.cpp']
    sources += [src/'Libraries/LibUnicode'/name for name in ('String.cpp','Normalize.cpp','CharacterTypes.cpp')]
    sources += [HERE/'icu_helpers.cpp',stage/'unicode-normalization-tests.cpp']
    sources += [stage/'llvm-abi'/n for n in ('private_typeinfo.cpp','stdlib_typeinfo.cpp')]
    sources += [src/'Libraries/LibCrypto'/n for n in ('BigInt/SignedBigInteger.cpp','BigInt/UnsignedBigInteger.cpp','BigFraction/BigFraction.cpp')]
    sources += [src/'Libraries/LibRegex'/n for n in ('ECMAScriptRegex.cpp','RustRegex.cpp')]
    sources += [src/'Libraries/LibTextCodec'/n for n in ('Decoder.cpp','Encoder.cpp')]
    sources += [textcodec/'LookupTables.cpp']
    # AK's polymorphic bases need type information in this VM profile.
    base_names=[p.name.split('-',1)[1][:-2] for p in (base/'obj').glob('*-*.o') if (base/'source/AK'/(p.name.split('-',1)[1][:-2]+'.cpp')).is_file()]
    sources += [src/'AK'/(name+'.cpp') for name in base_names]
    if args.generate_only:return
    headers=header_inputs(stage);(stage/'support-header-inputs.json').write_text(json.dumps(headers,indent=2)+'\n')
    failures=[];selected=[]
    for f in sources:
        name=str(f.relative_to(src)).replace('/','_') if f.is_relative_to(src) else f.name
        compile_flags=(['-I',str(stage/'generated/LibRegex')] if f.parent.name=='LibRegex' else [])+flags
        if f.name=='vm_probe.cpp' and args.denial_test:compile_flags+=['-DNATIVE_VM_TEST_UNSUPPORTED=1']
        obj=output/(name+'.o');selected.append(str(obj))
        command=[str(LLVM/'clang++'),*compile_flags,'-c',str(f),'-o',str(obj)]
        obj.with_suffix('.command.json').write_text(json.dumps(command)+'\n')
        stamp=obj.with_suffix('.sha256');fp=hashlib.sha256(f.read_bytes()+json.dumps([compile_flags,headers]).encode()).hexdigest()
        if obj.exists() and stamp.exists() and stamp.read_text()==fp:continue
        log=obj.with_suffix('.log')
        with log.open('w') as out:r=subprocess.run(command,stdout=out,stderr=subprocess.STDOUT)
        if r.returncode:failures.append(name);print('FAILED '+name+'\n'+log.read_text()[-2200:],flush=True)
        else:stamp.write_text(fp);print('Built '+name,flush=True)
    (stage/'support-status.json').write_text(json.dumps(dict(failed=failures,denial_test=args.denial_test,objects=selected),indent=2)+'\n')
    if failures:raise SystemExit(1)
if __name__=='__main__':main()
