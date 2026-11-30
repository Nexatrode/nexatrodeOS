# SPDX-License-Identifier: BSD-2-Clause
"""Expected development RED over the immutable Task1 loader, not acceptance."""
import json,os,shutil,subprocess,uuid
from prepare import STAGE,sha
import runtime_utm as runtime
from fixture_server import serving
from exercise import exercise

def main():
 baseline=STAGE/'task1-native-green';manifest=json.loads((baseline/'build.json').read_text());assert sha(baseline/'loader.img')==manifest['artifacts']['loader.img']
 run=STAGE/('editing-baseline-red-'+str(uuid.uuid4())[:8]);run.mkdir(exist_ok=False);shutil.copy2(STAGE/'normal-report.txt',run/'normal-report.txt')
 tag=str(uuid.uuid4()).upper();assert not runtime.registry_has(tag);bundle=run/('Runtime-'+tag);bundle.mkdir();data=bundle/'boot-1';data.mkdir();shutil.copy2(baseline/'loader.img',bundle/'loader.img')
 for suffix in ('.in','.out'):os.mkfifo(str(data/'monitor')+suffix,0o600)
 launcher=STAGE/'runtime-tools/QEMULauncher';args=runtime.command(launcher,runtime.ENGINE,bundle,tag,1);runtime.validate_command(args,launcher,runtime.ENGINE,bundle,tag,1);(run/'command.json').write_text(json.dumps(args,indent=2)+'\n')
 result=dict(development=True,expected_red=False,uuid=tag,baseline_loader_sha256=sha(baseline/'loader.img'),saved_data_used=False,regular_vm_touched=False,pixel_wifi_touched=False);q=None;p=None
 try:
  with serving(STAGE),(run/'runtime.log').open('w') as log:
   p=subprocess.Popen(args,env=dict(os.environ,DYLD_FRAMEWORK_PATH=str(runtime.FRAMEWORKS)),stdout=log,stderr=subprocess.STDOUT)
   try:
    q=runtime.QmpPipe(data/'monitor');q.connect();os.environ['LADYBIRD_SELECTION_PHASE']='editing'
    try:exercise(q,data/'trace.log',STAGE,1)
    except AssertionError as error:
     text=(data/'trace.log').read_text();assert 'NHTTPS|CHECK|selection-edit-left|ok=0' in text and 'LADYBIRD|FAIL|' not in text,str(error);result['expected_red']=True;runtime.capture_failure(q,run,1)
    assert result['expected_red'],'range defaults unexpectedly passed without implementation'
   finally:
    if p.poll() is None:
     if q:
      try:q.send('quit')
      except Exception:pass
     try:p.wait(timeout=15)
     except subprocess.TimeoutExpired:p.terminate();p.wait(timeout=10)
    if q:q.close()
    shutil.copy2(data/'trace.log',run/'guest.log');result.update(pid=p.pid,exit_code=p.returncode);runtime.clean_bundle(run,bundle,tag,[p]);result['fixture_deleted']=not bundle.exists()
  assert p.returncode==0
 finally:(run/'validation.json').write_text(json.dumps(result,indent=2)+'\n')
 print('Observed native range keyboard RED: ArrowLeft leaves actual DOM caret unchanged; exact guest exited0 and fixture deleted')
if __name__=='__main__':main()
