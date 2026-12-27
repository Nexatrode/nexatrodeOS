#!/usr/bin/env python3
"""Build the restricted native LibJS experiment; all output stays disposable."""
import argparse,json,os,subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--denial-test',action='store_true');p.add_argument('--source',type=Path,default=Path.home()/'github/ladybird',help='pinned upstream Ladybird Git checkout');args=p.parse_args()
    s=ROOT/'build/ladybird-native-vm';assert not s.exists() or (s/'.disposable-build').is_file()
    s.mkdir(exist_ok=True);(s/'.disposable-build').touch()
    def run(command,name,env=None):
        print('Building '+name,flush=True)
        with (s/(name+'.log')).open('w') as out:
            r=subprocess.run(command,cwd=ROOT,env=env,stdout=out,stderr=subprocess.STDOUT)
        if r.returncode:raise RuntimeError((s/(name+'.log')).read_text(errors='replace')[-5000:])
    def py(name,*a):run(['python3',str(HERE/(name+'.py')),*a],name)
    py('vm_prepare','--source',str(args.source.resolve()));py('vm_abi');py('vm_unicode');py('vm_normalization')
    env=dict(os.environ,CARGO_TARGET_DIR=str(s/'rust-target'))
    command=['cargo','+nightly-2026-09-25','build','--offline','--locked','--release','-Zjson-target-spec','-Zbuild-std=core,alloc,compiler_builtins','-Zbuild-std-features=compiler-builtins-mem','--manifest-path',str(s/'port/Cargo.toml'),'--target',str(s/'aarch64-nexatrode.json'),'-p','libjs_rust']
    (s/'rust-command.json').write_text(json.dumps(command,indent=2)+'\n');run(command,'rust-build',env)
    py('vm_cpp','--generate-only');py('vm_cases');py('vm_support','--generate-only')
    py('vm_icu');py('vm_unicode_reference');py('vm_dependencies');py('vm_cpp','--all')
    py('vm_support',*(['--denial-test'] if args.denial_test else []));py('vm_link');py('vm_compose')
    print('PASS native LibJS VM build ('+('denial' if args.denial_test else 'positive')+')',flush=True)
if __name__=='__main__':main()
