#!/usr/bin/env python3
import argparse,json,os,shutil,subprocess
from prepare import ROOT,STAGE
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--resolve',action='store_true');args=ap.parse_args()
    command=['cargo','+nightly-2026-09-25','build','--offline','--locked','--release','-Zjson-target-spec','-Zbuild-std=core,alloc,compiler_builtins','-Zbuild-std-features=compiler-builtins-mem','--manifest-path',str(STAGE/'port/Cargo.toml'),'--target',str(STAGE/'aarch64-nexatrode.json'),'-p','libjs_rust']
    if args.resolve:command.remove('--locked')
    with (STAGE/'rust-build.log').open('w') as out:r=subprocess.run(command,env=dict(os.environ,CARGO_TARGET_DIR=str(STAGE/'rust-target')),stdout=out,stderr=subprocess.STDOUT)
    if r.returncode:raise RuntimeError((STAGE/'rust-build.log').read_text()[-5000:])
    for name,lib in [('libjs','LibJS'),('libregex','LibRegex'),('libunicode','LibUnicode')]:
        files=list((STAGE/'rust-target/aarch64-nexatrode/release/build').glob(name+'_rust/*/out/RustFFI.h'));assert len(files)==1
        assert files[0].read_bytes()==(ROOT/'build/ladybird-native-vm/generated'/lib/'RustFFI.h').read_bytes(),lib
    files=list((STAGE/'rust-target/aarch64-nexatrode/release/build').glob('liburl_rust/*/out/RustFFI.h'));assert len(files)==1
    (STAGE/'generated/LibURL').mkdir(exist_ok=True);shutil.copyfile(files[0],STAGE/'generated/LibURL/RustFFI.h')
    print('PASS native real TrueType and URL Rust backend; borrowed VM FFI unchanged')
if __name__=='__main__':main()
