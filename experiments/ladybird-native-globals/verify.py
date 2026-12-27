# SPDX-License-Identifier: BSD-2-Clause
"""Verify the owned upstream inline-script realm adapter and its sealed build."""
import json,os,re,subprocess,sys
from pathlib import Path
from prepare import ROOT,HERE,STAGE,SELECTION_SOURCE,sha,validate_base
from fingerprint import validate as compiled

HOST_SUITES=[(HERE/'profile_test.py',2),(HERE/'runtime_errors_test.py',7)]

def main():
 result=dict(passed=False,suites=[],total=0)
 destination=STAGE/'host-verification.json'
 def save():destination.write_text(json.dumps(result,indent=2)+'\n')
 save()
 try:
  validate_base();compiled(HERE,STAGE)
  link=json.loads((STAGE/'link-command.json').read_text())
  expected=str(STAGE/'ParserBoundary.o')
  assert link.count(expected)==1 and not any(p.endswith('/ParserBridge.o') for p in link)
  source=(STAGE/'ParserBoundary.cpp').read_text()
  assert source.count('Optional<Web::HTML::TemporaryExecutionContext> context;')==1
  assert source.index('TemporaryExecutionContext> context;')<source.index('JS::Script::parse(source, document.realm()')
  for index,(path,count) in enumerate(HOST_SUITES):
   run=subprocess.run([sys.executable,str(path)],capture_output=True,text=True);output=run.stdout+run.stderr
   (STAGE/f'host-{index+1}-{path.stem}.log').write_text(output)
   assert run.returncode==0 and re.search(r'Ran '+str(count)+r' tests?\b',output),str(path)+': '+output[-3000:]
   result['suites'].append(dict(path=str(path),count=count,source_sha256=sha(path)));result['total']+=count;save()
  manifest=SELECTION_SOURCE/'unicode/Cargo.toml'
  command=['cargo','+nightly-2026-09-25','test','--offline','--locked','--manifest-path',str(manifest),'--target-dir',str(ROOT/'build/ladybird-native-globals-unicode-host'),'--jobs','1']
  env=dict(os.environ,NATIVE_TEST_FONT=str(ROOT/'build/ladybird-native-layout/assets/Roboto-Regular.ttf'))
  run=subprocess.run(command,env=env,capture_output=True,text=True);output=run.stdout+run.stderr
  (STAGE/'host-unicode-rust.log').write_text(output)
  assert run.returncode==0 and 'test result: ok. 8 passed; 0 failed' in output,output[-3000:]
  result['suites'].append(dict(path=str(manifest),count=8,source_sha256=sha(SELECTION_SOURCE/'unicode/lib.rs')));result['total']+=8
  result['passed']=True;print('PASS '+str(result['total'])+' inline-realm and script-error host checks; ParserBoundary is uniquely linked')
 except BaseException as error:result['error']=str(error);raise
 finally:save()
if __name__=='__main__':main()
