#!/usr/bin/env python3
"""Cross-build ICU's Unicode core with in-image data and no file/network service."""
import concurrent.futures,hashlib,json,shutil,subprocess
from pathlib import Path
from vm_fingerprint import header_inputs
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];LLVM=Path('/opt/homebrew/opt/llvm/bin')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    s=ROOT/'build/ladybird-native-vm';assert (s/'.disposable-build').is_file()
    origin=Path.home()/'github/ladybird/Build/vcpkg/buildtrees/icu/src/icu4c-78-d126083f3e.clean'
    deps=s/'dependencies/icu';source=deps/'pristine';port=deps/'port'
    if not source.exists():shutil.copytree(origin/'source/common',source)
    if not port.exists():shutil.copytree(source,port)
    pin=json.loads((HERE/'icu_inputs.json').read_text())
    original={str(p.relative_to(source)):sha(p) for p in sorted(source.rglob('*')) if p.is_file()}
    assert hashlib.sha256(json.dumps(original,sort_keys=True).encode()).hexdigest()==pin['common_tree_sha256'],'ICU source snapshot changed'
    assert '#define U_ICU_VERSION "'+pin['icu_version']+'"' in (source/'unicode/uvernum.h').read_text(),'ICU source version mismatch'
    assert {str(p.relative_to(port)):sha(p) for p in port.rglob('*') if p.is_file() and p.name!='umutex.h'}=={n:h for n,h in original.items() if n!='umutex.h'},'unexpected ICU algorithm edits'
    # Record the platform-only header adaptation; algorithms remain pristine.
    text=(source/'umutex.h').read_text().replace('#include <condition_variable>','#include <stdlib.h>').replace('#include <mutex>','')
    text=text.replace('U_NAMESPACE_BEGIN','''U_NAMESPACE_BEGIN
class NexaICUMutex {
    bool locked=false;
public:
    ~NexaICUMutex(){if(locked)abort();}
    void lock(){if(locked)abort();locked=true;}
    void unlock(){if(!locked)abort();locked=false;}
};''',1).replace('std::mutex','NexaICUMutex')
    (port/'umutex.h').write_text(text)
    if not (deps/'LICENSE').exists():shutil.copyfile(origin/'LICENSE',deps/'LICENSE')
    data=deps/'icudt78l.dat'
    if not data.exists():shutil.copyfile(origin/'source/data/in/icudt78l.dat',data)
    assert sha(data)==pin['data_sha256'],'ICU data snapshot changed'
    asm=s/'icu-data.S';asm.write_text('.section .rodata.icu,"a"\n.balign 16\n.global icudt78_dat\nicudt78_dat:\n.incbin '+json.dumps(str(data))+'\n')
    subprocess.run([str(LLVM/'clang'),'--target=aarch64-none-elf','-c',str(asm),'-o',str(s/'icu-data.o')],check=True)
    base=ROOT/'build/ladybird-native';flags=json.loads((base/'obj/0-ByteString.json').read_text())['flags']
    flags=[f for f in flags if f!='-fno-rtti']+['-frtti','-DU_STATIC_IMPLEMENTATION','-DU_COMMON_IMPLEMENTATION','-DUCONFIG_NO_FILE_IO=1','-DU_ENABLE_DYLOAD=0','-DUCONFIG_NO_BREAK_ITERATION=1','-DUCONFIG_NO_SERVICE=1','-DUCONFIG_NO_LEGACY_CONVERSION=1','-DUCONFIG_NO_FORMATTING=1','-DUCONFIG_NO_COLLATION=1','-DUCONFIG_NO_TRANSLITERATION=1','-DUCONFIG_NO_REGULAR_EXPRESSIONS=1','-DU_HAVE_NL_LANGINFO_CODESET=0','-DU_HAVE_NL_LANGINFO=0','-DU_TIMEZONE=timezone','-DU_TZNAME=tzname','-DU_TZSET=tzset','-DU_CHARSET_IS_UTF8=1','-DU_PLATFORM=0','-DU_PLATFORM_IMPLEMENTS_POSIX=0']
    flags=['-I',str(port),'-I',str(s/'locale-cxx'),'-D_LIBCPP_PROVIDES_DEFAULT_RUNE_TABLE',*flags]
    headers=header_inputs(s);(s/'icu-header-inputs.json').write_text(json.dumps(headers,indent=2)+'\n')
    obj=s/'icu-objects';obj.mkdir(exist_ok=True)
    exclude={'umutex.cpp','unifiedcache.cpp','wintz.cpp'}
    files=[port/name.strip() for name in (source/'sources.txt').read_text().splitlines() if name.strip() and name.strip() not in exclude]
    files+=[HERE/'icu_mutex.cpp'];commands=[];objects=[]
    def compile_one(p):
        out=obj/(p.stem+'.o');command=[str(LLVM/'clang++'),*flags,'-c',str(p),'-o',str(out)];fp=hashlib.sha256(p.read_bytes()+json.dumps([flags,headers]).encode()).hexdigest();stamp=out.with_suffix('.sha256')
        if not out.exists() or not stamp.exists() or stamp.read_text()!=fp:
            with out.with_suffix('.log').open('w') as log:r=subprocess.run(command,stdout=log,stderr=subprocess.STDOUT)
            if r.returncode:return (str(p),out.with_suffix('.log').read_text()[-2000:],command,out)
            stamp.write_text(fp)
        return (None,None,command,out)
    failures=[]
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
        for failed,error,command,out in pool.map(compile_one,files):
            commands.append(command);objects.append(out)
            if failed:failures.append(failed);print('FAILED '+failed+'\n'+error,flush=True)
    (s/'icu-commands.json').write_text(json.dumps(commands,indent=2)+'\n')
    (deps/'sources.json').write_text(json.dumps(dict(pristine={str(p.relative_to(source)):sha(p) for p in source.rglob('*') if p.is_file()},port={str(p.relative_to(port)):sha(p) for p in port.rglob('*') if p.is_file()},data_sha256=sha(data),single_mutator=True,file_io=False),indent=2)+'\n')
    if failures:raise SystemExit(1)
    archive=s/'libicuuc-native.a';archive.unlink(missing_ok=True)
    subprocess.run([str(LLVM/'llvm-ar'),'rcs',str(archive),*map(str,objects)],check=True)
    print('PASS native ICU Unicode core built',flush=True)
if __name__=='__main__':main()
