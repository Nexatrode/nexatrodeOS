# SPDX-License-Identifier: BSD-2-Clause
import json,os,subprocess
from pathlib import Path
from prepare import SITES

def verified_ffi_identity(generated, candidates):
 assert len(generated)==1,'generated RustFFI header must be unique'
 fingerprint=generated[0].parent.parent.name
 matches=[candidate for candidate in candidates if candidate.parent.parent.name==fingerprint]
 assert len(matches)==1,'matching inherited RustFFI header must be unique for '+fingerprint
 assert generated[0].read_bytes()==matches[0].read_bytes(),'generated RustFFI ABI changed'
 return matches[0]

def build(stage):
 command=['cargo','+nightly-2026-09-25','build','--offline','--locked','--release','--jobs','1','-Zjson-target-spec','-Zbuild-std=core,alloc,compiler_builtins','-Zbuild-std-features=compiler-builtins-mem','--manifest-path',str(stage/'port/Cargo.toml'),'--target',str(stage/'aarch64-nexatrode.json'),'-p','libjs_rust']
 (stage/'rust-command.json').write_text(json.dumps(command,indent=2)+'\n')
 with (stage/'rust-build.log').open('w') as log:
  subprocess.run(command,env=dict(os.environ,CARGO_TARGET_DIR=str(stage/'rust-target')),stdout=log,stderr=subprocess.STDOUT,check=True)
 headers={}
 for name in ('libjs','libregex','libunicode','liburl'):
  generated=list((stage/'rust-target/aarch64-nexatrode/release/build').glob(name+'_rust/*/out/RustFFI.h'))
  original=list((SITES/'rust-target/aarch64-nexatrode/release/build').glob(name+'_rust/*/out/RustFFI.h'))
  headers[str(generated[0])]=str(verified_ffi_identity(generated,original))
 (stage/'rust-ffi-identity.json').write_text(json.dumps(headers,indent=2)+'\n')
