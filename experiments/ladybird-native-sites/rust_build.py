# SPDX-License-Identifier: BSD-2-Clause
import json,os,subprocess

def build(stage):
 cmd=['cargo','+nightly-2026-09-25','build','--offline','--locked','--release','-Zjson-target-spec','-Zbuild-std=core,alloc,compiler_builtins','-Zbuild-std-features=compiler-builtins-mem','--manifest-path',str(stage/'port/Cargo.toml'),'--target',str(stage/'aarch64-nexatrode.json'),'-p','libjs_rust']
 (stage/'rust-command.json').write_text(json.dumps(cmd,indent=2)+'\n')
 with (stage/'rust-build.log').open('w') as out:
  result=subprocess.run(cmd,env=dict(os.environ,CARGO_TARGET_DIR=str(stage/'rust-target')),stdout=out,stderr=subprocess.STDOUT)
 if result.returncode:raise RuntimeError((stage/'rust-build.log').read_text()[-5000:])
