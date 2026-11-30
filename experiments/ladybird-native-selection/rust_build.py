# SPDX-License-Identifier: BSD-2-Clause
import json,os,subprocess
from pathlib import Path
from prepare import SITES

def build(stage):
 command=['cargo','+nightly-2026-09-25','build','--offline','--locked','--release','--jobs','1','-Zjson-target-spec','-Zbuild-std=core,alloc,compiler_builtins','-Zbuild-std-features=compiler-builtins-mem','--manifest-path',str(stage/'port/Cargo.toml'),'--target',str(stage/'aarch64-nexatrode.json'),'-p','libjs_rust']
 (stage/'rust-command.json').write_text(json.dumps(command,indent=2)+'\n')
 with (stage/'rust-build.log').open('w') as log:
  subprocess.run(command,env=dict(os.environ,CARGO_TARGET_DIR=str(stage/'rust-target')),stdout=log,stderr=subprocess.STDOUT,check=True)
 headers={}
 for name in ('libjs','libregex','libunicode','liburl'):
  generated=list((stage/'rust-target/aarch64-nexatrode/release/build').glob(name+'_rust/*/out/RustFFI.h'))
  original=list((SITES/'rust-target/aarch64-nexatrode/release/build').glob(name+'_rust/*/out/RustFFI.h'))
  assert len(generated)==len(original)==1,name
  assert generated[0].read_bytes()==original[0].read_bytes(),name+' changed an inherited FFI'
  headers[str(generated[0])]=str(original[0])
 (stage/'rust-ffi-identity.json').write_text(json.dumps(headers,indent=2)+'\n')
