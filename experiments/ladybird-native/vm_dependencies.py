#!/usr/bin/env python3
"""Build real numeric and JSON dependencies for the native VM profile."""
import hashlib,json,shutil,subprocess
from pathlib import Path
from vm_fingerprint import header_inputs
ROOT=Path(__file__).resolve().parents[2];LLVM=Path('/opt/homebrew/opt/llvm/bin')
def main():
    s=ROOT/'build/ladybird-native-vm';base=ROOT/'build/ladybird-native';deps=s/'dependencies';deps.mkdir(exist_ok=True)
    cache=Path.home()/'github/ladybird/Build/vcpkg/buildtrees'
    for name,rel in [('tommath','libtommath/src/v1.3.0-6c242e85c3.clean'),('simdjson','simdjson/src/v4.2.4-24a69417db.clean')]:
        if not (deps/name).exists():shutil.copytree(cache/rel,deps/name)
    obj=s/'dependency-objects';obj.mkdir(exist_ok=True);objects=[]
    # This AArch64 target uses IEEE-754 binary64, but Clang's bare-metal
    # target omits the hosted IEC 60559 feature macro. LibTomMath uses that
    # macro to include mp_set_double, which Ladybird's BigInt code requires.
    cflags=['--target=aarch64-none-elf','-mcpu=cortex-a53','-O2','-ffreestanding','-ffunction-sections','-fdata-sections','-fno-stack-protector','-D_GNU_SOURCE','-D__STDC_IEC_559__=1','-I',str(ROOT/'build/netsurf-native/sysroot/include'),'-I',str(deps/'tommath')]
    headers=header_inputs(s);commands=[]
    for p in (deps/'tommath').glob('bn_*.c'):
        o=obj/(p.stem+'.o')
        command=[str(LLVM/'clang'),*cflags,'-c',str(p),'-o',str(o)];commands.append(command)
        fp=hashlib.sha256(p.read_bytes()+json.dumps([headers,cflags]).encode()).hexdigest();stamp=o.with_suffix('.sha256')
        if not o.exists() or not stamp.exists() or stamp.read_text()!=fp:
            r=subprocess.run(command,capture_output=True,text=True)
            if r.returncode:raise RuntimeError(r.stderr)
            stamp.write_text(fp)
        objects.append(o)
    (s/'libtommath-native.a').unlink(missing_ok=True)
    subprocess.run([str(LLVM/'llvm-ar'),'rcs',str(s/'libtommath-native.a'),*map(str,objects)],check=True)
    flags=json.loads((base/'obj/0-ByteString.json').read_text())['flags'];flags=[f for f in flags if f!='-fno-rtti']+['-frtti']
    flags=['-I',str(s/'locale-cxx'),'-D_LIBCPP_PROVIDES_DEFAULT_RUNE_TABLE','-DSIMDJSON_THREADS_ENABLED=0','-I',str(deps/'simdjson/singleheader')]+flags
    command=[str(LLVM/'clang++'),*flags,'-c',str(deps/'simdjson/singleheader/simdjson.cpp'),'-o',str(s/'simdjson-native.o')];commands.append(command)
    with (s/'simdjson-compile.log').open('w') as out:r=subprocess.run(command,stdout=out,stderr=subprocess.STDOUT)
    if r.returncode:raise RuntimeError((s/'simdjson-compile.log').read_text()[-3000:])
    (s/'dependency-commands.json').write_text(json.dumps(commands,indent=2)+'\n')
    print('PASS numeric/JSON native dependencies built')
if __name__=='__main__':main()
