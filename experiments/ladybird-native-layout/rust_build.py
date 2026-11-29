#!/usr/bin/env python3
import argparse,json,os,subprocess
from prepare import ROOT,STAGE
def main():
    p=argparse.ArgumentParser();p.add_argument('--resolve',action='store_true');a=p.parse_args()
    command=['cargo','+nightly-2026-09-25','build','--offline','--locked','--release','-Zjson-target-spec','-Zbuild-std=core,alloc,compiler_builtins','-Zbuild-std-features=compiler-builtins-mem','--manifest-path',str(STAGE/'port/Cargo.toml'),'--target',str(STAGE/'aarch64-nexatrode.json'),'-p','libjs_rust']
    if a.resolve:command.remove('--locked')
    with (STAGE/'rust-build.log').open('w') as out:r=subprocess.run(command,env=dict(os.environ,CARGO_TARGET_DIR=str(STAGE/'rust-target')),stdout=out,stderr=subprocess.STDOUT)
    if r.returncode:raise RuntimeError((STAGE/'rust-build.log').read_text()[-4000:])
    for lib in ('libjs','libregex','libunicode','liburl'):
        files=list((STAGE/'rust-target/aarch64-nexatrode/release/build').glob(lib+'_rust/*/out/RustFFI.h'));assert len(files)==1
        old=list((ROOT/'build/ladybird-native-document/rust-target/aarch64-nexatrode/release/build').glob(lib+'_rust/*/out/RustFFI.h'));assert len(old)==1
        assert files[0].read_bytes()==old[0].read_bytes(),lib
    print('PASS native shaping Rust archive; preceding VM/Unicode/URL FFI unchanged')
if __name__=='__main__':main()
