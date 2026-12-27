# SPDX-License-Identifier: BSD-2-Clause
"""Host checks for asynchronous native parsing and all immutable prerequisites."""
import json,os,re,subprocess,sys
from pathlib import Path
from prepare import ROOT,HERE,BLOCKING_SOURCE,PARSER_SOURCE,CONTROLS_SOURCE,INLINE_SOURCE,HISTORY_SOURCE,STAGE,SELECTION_SOURCE,sha,validate_base
from fingerprint import validate as compiled

import importlib.util
from prepare import COMPLETION_SOURCE
spec=importlib.util.spec_from_file_location('fragment_parent_verify',COMPLETION_SOURCE/'verify.py');parent=importlib.util.module_from_spec(spec);spec.loader.exec_module(parent)
HOST_SUITES=[(COMPLETION_SOURCE/p.name if p.parent==HERE else p,n) for p,n in parent.HOST_SUITES]+[(HERE/'history_test.py',1),(HERE/'history_upstream_profile_test.py',1),(HERE/'traversable_history_profile_test.py',1),(HERE/'prepare_syntax_test.py',1),(HERE/'acceptance_test.py',6),(HERE/'gated_import_test.py',1),(HERE/'input_ack_test.py',7)]

def main():
 result=dict(passed=False,suites=[],total=0)
 destination=STAGE/'host-verification.json'
 def save():destination.write_text(json.dumps(result,indent=2)+'\n')
 save()
 try:
  validate_base();compiled(HERE,STAGE)
  for index,(path,count) in enumerate(HOST_SUITES):
   process=subprocess.run([sys.executable,str(path)],capture_output=True,text=True);output=process.stdout+process.stderr
   (STAGE/f'host-{index+1}-{path.stem}.log').write_text(output)
   assert process.returncode==0 and re.search(r'Ran '+str(count)+r' tests?\b',output),str(path)+': '+output[-4000:]
   result['suites'].append(dict(path=str(path),count=count,source_sha256=sha(path)));result['total']+=count;save()
  manifest=SELECTION_SOURCE/'unicode/Cargo.toml';command=['cargo','+nightly-2026-09-25','test','--offline','--locked','--manifest-path',str(manifest),'--target-dir',str(ROOT/'build/ladybird-native-fragments-unicode-host'),'--jobs','1']
  process=subprocess.run(command,env=dict(os.environ,NATIVE_TEST_FONT=str(ROOT/'build/ladybird-native-layout/assets/Roboto-Regular.ttf')),capture_output=True,text=True);output=process.stdout+process.stderr
  (STAGE/'host-unicode-rust.log').write_text(output);assert process.returncode==0 and 'test result: ok. 8 passed; 0 failed' in output,output[-4000:]
  result['suites'].append(dict(path=str(manifest),count=8,source_sha256=sha(SELECTION_SOURCE/'unicode/lib.rs')));result['total']+=8
  result['passed']=True;print('PASS '+str(result['total'])+' host checks, including actual Rust Unicode/shaping and owned runtime boundaries')
 except BaseException as error:result['error']=str(error);raise
 finally:save()
if __name__=='__main__':main()
