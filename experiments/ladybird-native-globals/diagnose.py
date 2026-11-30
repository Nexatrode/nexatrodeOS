# SPDX-License-Identifier: BSD-2-Clause
"""Observe global lookup on an immutable loader in a diskless UTM runtime."""
import json, os, re, shutil, subprocess, sys, time, uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
STAGE = ROOT / 'build/ladybird-native-globals'
sys.path.insert(0, str(ROOT / 'experiments/ladybird-native-selection'))
import runtime_utm as runtime
from fixture_server import serving
from input_keys import keys_for_character
from frame_sync import frame_pattern

SCRIPT = r'''
var gv=13; let gl=17; const gc=19;
function gf(){return gv+gl+gc}
function realmGlobal(){return globalThis}
function readVar(){return gv}
function readLet(){return gl}
function readConst(){return gc}
var ga=()=>gv+gl+gc;
function nested(){return ()=>gv+gl+gc}
(function(){
 let check=(label,fn)=>{try{__httpsCheck('globals-'+label,fn()===49)}catch(e){__httpsCheck('globals-'+label,false,e.message)}};
 check('direct',()=>gv+gl+gc);check('named-now',()=>gf());check('arrow-now',()=>ga());check('nested-now',()=>nested()());
 __httpsCheck('globals-named-realm',realmGlobal()===globalThis);
 for(let [label,fn,expected] of [['var',readVar,13],['let',readLet,17],['const',readConst,19]]){try{__httpsCheck('globals-named-'+label,fn()===expected)}catch(e){__httpsCheck('globals-named-'+label,false,e.message)}}
 __httpsCheck('globals-window-var',window.gv===13);
 __httpsCheck('globals-window-lexical',typeof window.gl==='undefined'&&typeof window.gc==='undefined');
 setTimeout(()=>{check('named-timer',()=>gf());check('arrow-timer',()=>ga());__httpsCheck('globals-timer-done',true)},20);
 Promise.resolve().then(()=>{check('named-promise',()=>gf());check('arrow-promise',()=>ga());__httpsCheck('globals-promise-done',true)});
 document.getElementById('probe').addEventListener('click',()=>{check('named-click',()=>gf());check('arrow-click',()=>ga());check('nested-click',()=>nested()());document.getElementById('status').textContent='Global lookup tested';__httpsCheck('globals-click-done',true)});
 __httpsCheck('globals-ready',true);
})();
'''

def main():
 STAGE.mkdir(exist_ok=True)
 base=ROOT/'build/ladybird-native-selection';manifest=json.loads((base/'build.json').read_text())
 assert runtime.sha(base/'loader.img')==manifest['artifacts']['loader.img']
 run=STAGE/('diagnostic-'+str(uuid.uuid4())[:8]);run.mkdir()
 for name in ('fixture.json','fixture_config.h'):shutil.copy2(base/name,run/name)
 for name in ('test-fixture-tls','bad-cert'):shutil.copytree(base/name,run/name)
 (run/'probe.js').write_text(SCRIPT)
 old_routes=serving.__wrapped__.__globals__['routes']
 def routes(port=443):
  content=old_routes(port)
  content['/globals.html']=('text/html',('<html><head><title>Global lookup diagnostic</title></head><body><button id="probe" type="button">Test globals</button><p id="status">Waiting</p><script>'+SCRIPT+'</script></body></html>').encode())
  return content
 serving.__wrapped__.__globals__['routes']=routes
 tag=str(uuid.uuid4()).upper();assert not runtime.registry_has(tag)
 bundle=run/('Runtime-'+tag);bundle.mkdir();data=bundle/'boot-1';data.mkdir();shutil.copy2(base/'loader.img',bundle/'loader.img')
 for suffix in ('.in','.out'):os.mkfifo(str(data/'monitor')+suffix,0o600)
 launcher=runtime.prepare_launcher(run);args=runtime.command(launcher,runtime.ENGINE,bundle,tag,1);runtime.validate_command(args,launcher,runtime.ENGINE,bundle,tag,1)
 (run/'command.json').write_text(json.dumps(args,indent=2)+'\n')
 result=dict(development=True,uuid=tag,loader_sha256=runtime.sha(base/'loader.img'),script_sha256=runtime.sha(run/'probe.js'),saved_data_used=False,storage=False,regular_vm_touched=False,pixel_wifi_touched=False)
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
    url='https://10.0.2.2:'+str(json.loads((run/'fixture.json').read_text())['good_port'])+'/globals.html'
    for char in url:
     names=keys_for_character(char);keys(names)
     for _ in names:cursor=wait(frame_pattern().replace(r'PAINT\|FRAME\|',r'PAINT\|FRAME\|phase=100\|'),cursor)
    keys(['ret']);wait(r'NHTTPS\|CHECK\|globals-ready\|ok=1',start);wait(r'NHTTPS\|CHECK\|globals-timer-done\|ok=1',start);wait(r'NHTTPS\|CHECK\|globals-promise-done\|ok=1',start)
    cursor=wait(r'HISTORY\|SETTLED[^\r\n]*\n',start);wait(frame_pattern(),cursor)
    boxes=re.findall(r'FORMS\|BOX\|id=probe\|x=([\d.-]+)\|y=([\d.-]+)\|w=([\d.-]+)\|h=([\d.-]+)',output()[start:]);assert boxes
    x,y,w,h=map(float,boxes[-1]);cursor=len(output())
    q.send('input-send-event',{'events':[{'type':'abs','data':{'axis':'x','value':round((52+x+w/2)*32767/800)}},{'type':'abs','data':{'axis':'y','value':round((92+y+h/2)*32767/500)}}]});wait(frame_pattern(),cursor)
    q.send('input-send-event',{'events':[{'type':'btn','data':{'down':down,'button':'left'}} for down in (True,False)]});cursor=wait(r'NHTTPS\|CHECK\|globals-click-done\|ok=1',cursor);wait(frame_pattern(),cursor)
    q.send('screendump',{'filename':str(run/'scanout.ppm')})
    result['checks']=re.findall(r'NHTTPS\|CHECK\|globals-[^\r\n]*',output()[start:]);result['values']=re.findall(r'NHTTPS\|VALUE\|[^\r\n]*',output()[start:]);result['observed']=True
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
