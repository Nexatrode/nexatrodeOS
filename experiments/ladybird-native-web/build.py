#!/usr/bin/env python3
"""Build the first LibWeb parser/experimental-tree/LibJS integration fixture."""
import argparse,hashlib,json,os,shutil,subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];LLVM=Path('/opt/homebrew/opt/llvm/bin')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--denial-test',action='store_true');ap.add_argument('--prepare',action='store_true');args=ap.parse_args()
    vm=ROOT/'build/ladybird-native-vm';s=ROOT/'build/ladybird-native-web'
    if args.prepare:subprocess.run(['python3',str(HERE/'prepare.py')],check=True)
    assert (s/'.disposable-build').is_file()
    base=json.loads((vm/'build.json').read_text())
    for key in ('port_sources','runtime_inputs','build_inputs'):
        for name,h in base[key].items():assert sha(ROOT/name)==h,name
    env=dict(os.environ,CARGO_TARGET_DIR=str(s/'rust-target'))
    command=['cargo','+nightly-2026-09-25','build','--offline','--locked','--release','-Zjson-target-spec','-Zbuild-std=core,alloc,compiler_builtins','-Zbuild-std-features=compiler-builtins-mem','--manifest-path',str(s/'port/Cargo.toml'),'--target',str(s/'aarch64-nexatrode.json'),'-p','libjs_rust']
    (s/'rust-command.json').write_text(json.dumps(command,indent=2)+'\n')
    with (s/'rust-build.log').open('w') as out:r=subprocess.run(command,env=env,stdout=out,stderr=subprocess.STDOUT)
    if r.returncode:raise RuntimeError((s/'rust-build.log').read_text()[-4000:])
    gen=s/'generated';gen.mkdir(exist_ok=True)
    headers=list((s/'rust-target/aarch64-nexatrode/release/build').glob('libweb_html_tokenizer/*/out/HTMLTokenizerRustFFI.h'));assert len(headers)==1
    shutil.copyfile(headers[0],gen/'HTMLTokenizerRustFFI.h')
    for name,title in [('libjs','LibJS'),('libunicode','LibUnicode'),('libregex','LibRegex')]:
        ffi=list((s/'rust-target/aarch64-nexatrode/release/build').glob(name+'_rust/*/out/RustFFI.h'));assert len(ffi)==1
        assert ffi[0].read_bytes()==(vm/'generated'/title/'RustFFI.h').read_bytes(),'borrowed C++/Rust ABI changed'
    old=json.loads((vm/'support-objects/vm_probe.cpp.command.json').read_text());flags=old[1:old.index('-c')];flags=[f for f in flags if not f.startswith('-DNATIVE_VM_TEST_')]
    flags=['-I',str(gen),*flags]
    if args.denial_test:flags+=['-DNATIVE_WEB_TEST_DENIAL=1']
    compile_command=[str(LLVM/'clang++'),*flags,'-c',str(HERE/'probe.cpp'),'-o',str(s/'probe.o')]
    (s/'compile-command.json').write_text(json.dumps(compile_command,indent=2)+'\n')
    with (s/'compile.log').open('w') as out:r=subprocess.run(compile_command,stdout=out,stderr=subprocess.STDOUT)
    if r.returncode:raise RuntimeError((s/'compile.log').read_text()[-6000:])
    link=json.loads((vm/'link-command.json').read_text());out_index=link.index('-o')+1;link[out_index]=str(s/'libweb_probe.elf')
    replacements={str(vm/'support-objects/vm_probe.cpp.o'):str(s/'probe.o'),str(vm/'rust-target/aarch64-nexatrode/release/liblibjs_rust.a'):str(s/'rust-target/aarch64-nexatrode/release/liblibjs_rust.a')}
    link=[replacements.get(arg,arg) for arg in link]
    (s/'link-command.json').write_text(json.dumps(link,indent=2)+'\n')
    with (s/'link.log').open('w') as out:r=subprocess.run(link,stdout=out,stderr=subprocess.STDOUT)
    if r.returncode:raise RuntimeError((s/'link.log').read_text()[-6000:])
    (s/'profile.json').write_text(json.dumps(dict(denial_test=args.denial_test,base_manifest_sha256=sha(vm/'build.json')),indent=2)+'\n')
    print('PASS native LibWeb HTML tree-builder fixture linked',flush=True)
if __name__=='__main__':main()
