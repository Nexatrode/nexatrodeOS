# SPDX-License-Identifier: BSD-2-Clause
"""Host checks for asynchronous native parsing and all immutable prerequisites."""
import json,os,re,subprocess,sys
from pathlib import Path
from prepare import ROOT,HERE,BLOCKING_SOURCE,PARSER_SOURCE,CONTROLS_SOURCE,INLINE_SOURCE,HISTORY_SOURCE,STAGE,SELECTION_SOURCE,sha,validate_base
from fingerprint import validate as compiled

HOST_SUITES=[(CONTROLS_SOURCE/'verify.py',17),(CONTROLS_SOURCE/'profile_test.py',7),(CONTROLS_SOURCE/'harness_test.py',11),(CONTROLS_SOURCE/'acceptance_test.py',8),(CONTROLS_SOURCE/'metrics_test.py',1),(CONTROLS_SOURCE/'raster_test.py',1),(SELECTION_SOURCE/'runtime_test.py',7),(INLINE_SOURCE/'frame_sync_test.py',5),(HISTORY_SOURCE/'fingerprint_test.py',7),(SELECTION_SOURCE/'profile_test.py',9),(SELECTION_SOURCE/'prefix_test.py',1),(SELECTION_SOURCE/'metrics_test.py',1),(SELECTION_SOURCE/'unicode_contract_test.py',1),(SELECTION_SOURCE/'rust_inputs_test.py',3),(SELECTION_SOURCE/'acceptance_test.py',9),(SELECTION_SOURCE/'record_test.py',7),(SELECTION_SOURCE/'history_adapter_test.py',2),(PARSER_SOURCE/'acceptance_test.py',6),(BLOCKING_SOURCE/'acceptance_test.py',8),(BLOCKING_SOURCE/'gates_test.py',4),(HERE/'contract_test.py',5),(HERE/'acceptance_test.py',8)]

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
  manifest=SELECTION_SOURCE/'unicode/Cargo.toml';command=['cargo','+nightly-2026-09-25','test','--offline','--locked','--manifest-path',str(manifest),'--target-dir',str(ROOT/'build/ladybird-native-completion-unicode-host'),'--jobs','1']
  process=subprocess.run(command,env=dict(os.environ,NATIVE_TEST_FONT=str(ROOT/'build/ladybird-native-layout/assets/Roboto-Regular.ttf')),capture_output=True,text=True);output=process.stdout+process.stderr
  (STAGE/'host-unicode-rust.log').write_text(output);assert process.returncode==0 and 'test result: ok. 8 passed; 0 failed' in output,output[-4000:]
  result['suites'].append(dict(path=str(manifest),count=8,source_sha256=sha(SELECTION_SOURCE/'unicode/lib.rs')));result['total']+=8
  result['passed']=True;print('PASS '+str(result['total'])+' host checks, including actual Rust Unicode/shaping and owned runtime boundaries')
 except BaseException as error:result['error']=str(error);raise
 finally:save()
if __name__=='__main__':main()
