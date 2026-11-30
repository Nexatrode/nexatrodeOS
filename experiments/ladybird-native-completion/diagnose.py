# SPDX-License-Identifier: BSD-2-Clause
"""Observe missing upstream pageshow on the immutable blocking-scripts loader."""
import json, os, re, shutil, subprocess, sys, time, uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
STAGE = ROOT / 'build/ladybird-native-completion'
sys.path.insert(0, str(ROOT / 'experiments/ladybird-native-blocking-scripts'))
import runtime_utm as runtime
import fixture_server as server
serving=server.serving
route_globals=server.parent.serving.__wrapped__.__globals__
from input_keys import keys_for_character
from frame_sync import frame_pattern

import importlib.util
spec=importlib.util.spec_from_file_location('parser_fixture',Path(__file__).with_name('fixtures.py'))
fixture=importlib.util.module_from_spec(spec);spec.loader.exec_module(fixture)
LINE_PAGE=fixture.CORE_PAGE

def main():
 STAGE.mkdir(exist_ok=True)
 base=ROOT/'build/ladybird-native-blocking-scripts';manifest=json.loads((base/'build.json').read_text())
 assert runtime.sha(base/'loader.img')==manifest['artifacts']['loader.img']
 run=STAGE/('diagnostic-'+str(uuid.uuid4())[:8]);run.mkdir()
 for name in ('fixture.json','fixture_config.h'):shutil.copy2(base/name,run/name)
 for name in ('test-fixture-tls','bad-cert'):shutil.copytree(base/name,run/name)
 (run/'fixture.html').write_bytes(LINE_PAGE)
 old_routes=route_globals['routes']
 def routes(port=443):
  content=old_routes(port)
  content['/completion-core.html']=('text/html',LINE_PAGE)
  return content
 route_globals['routes']=routes
 tag=str(uuid.uuid4()).upper();assert not runtime.registry_has(tag)
 bundle=run/('Runtime-'+tag);bundle.mkdir();data=bundle/'boot-1';data.mkdir();shutil.copy2(base/'loader.img',bundle/'loader.img')
 for suffix in ('.in','.out'):os.mkfifo(str(data/'monitor')+suffix,0o600)
 launcher=runtime.prepare_launcher(run);args=runtime.command(launcher,runtime.ENGINE,bundle,tag,1);runtime.validate_command(args,launcher,runtime.ENGINE,bundle,tag,1)
 (run/'command.json').write_text(json.dumps(args,indent=2)+'\n')
 result=dict(development=True,uuid=tag,loader_sha256=runtime.sha(base/'loader.img'),fixture_sha256=runtime.sha(run/'fixture.html'),saved_data_used=False,storage=False,regular_vm_touched=False,pixel_wifi_touched=False)
 q=None;p=None
 def output():
  text=(data/'trace.log').read_text(errors='replace') if (data/'trace.log').exists() else ''
  assert not any(x in text for x in ('LADYBIRD|FAIL|','VMFault','MON|ERROR')),text[-2000:]
  return text
 def wait(pattern,start=0):
  end=time.monotonic()+55
  while time.monotonic()<end:
   m=re.search(pattern,output()[start:])
   if m:return start+m.end()
   time.sleep(.04)
  raise TimeoutError(pattern+': '+output()[-2000:])
 def keys(names):q.send('input-send-event',{'events':[{'type':'key','data':{'down':down,'key':{'type':'qcode','data':name}}} for down,items in ((True,names),(False,names[::-1])) for name in items]})
 try:
  with serving(run),(run/'runtime.log').open('w') as log:
   p=subprocess.Popen(args,env=dict(os.environ,DYLD_FRAMEWORK_PATH=str(runtime.FRAMEWORKS)),stdout=log,stderr=subprocess.STDOUT)
   try:
    q=runtime.QmpPipe(data/'monitor');q.connect();wait(r'BROWSER\|READY\|interactive-local-forms');wait(r'HISTORY\|SETTLED[^\r\n]*\n')
    start=len(output());keys(['ctrl','l']);cursor=wait(frame_pattern(),wait(r'BROWSER\|ADDRESS-FOCUS',start))
    url='https://10.0.2.2:'+str(json.loads((run/'fixture.json').read_text())['good_port'])+'/completion-core.html'
    for char in url:
     names=keys_for_character(char);keys(names)
     for _ in names:cursor=wait(frame_pattern().replace(r'PAINT\|FRAME\|',r'PAINT\|FRAME\|phase=100\|'),cursor)
    keys(['ret']);cursor=wait(r'NHTTPS\|CHECK\|completion-probe-done\|ok=1',start)
    wait(r'HISTORY\|SETTLED[^\r\n]*\n',start);wait(frame_pattern(),cursor)
    q.send('screendump',{'filename':str(run/'scanout.ppm')})
    result['checks']=re.findall(r'NHTTPS\|CHECK\|completion-[^\r\n]*',output()[start:]);result['values']=re.findall(r'NHTTPS\|VALUE\|[^\r\n]*',output()[start:]);result['observed']=True
    result['missing_pageshow']='NHTTPS|CHECK|completion-pageshow-observed|ok=0' in output()[start:];assert result['missing_pageshow']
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
 print(json.dumps(dict(run=str(run),**result),indent=2))

if __name__=='__main__':main()
