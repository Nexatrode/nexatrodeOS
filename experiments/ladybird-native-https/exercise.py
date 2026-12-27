# SPDX-License-Identifier: BSD-2-Clause
"""Real VirtIO input, guest TLS and scanout acceptance, plus inherited regressions."""
import hashlib,importlib.util,json,os,re,subprocess,time
from pathlib import Path
from fixture_server import release_slow_response
ROOT=Path(__file__).resolve().parents[2]
s=importlib.util.spec_from_file_location('image_exercise',ROOT/'experiments/ladybird-native-images/exercise.py');base=importlib.util.module_from_spec(s);s.loader.exec_module(base)
def exercise(q,trace,stage,boot,*args,qmp_only=False):
 development=bool(os.getenv('LADYBIRD_HTTPS_ONLY'))
 result={'checks':[],'scanout_sha256':{}} if development else base.exercise(q,trace,stage,boot,*args,qmp_only=qmp_only)
 cfg=json.loads((stage/'fixture.json').read_text());origin=f'https://10.0.2.2:{cfg["good_port"]}'
 def output():
  text=trace.read_text(errors='replace') if trace.exists() else ''
  assert not any(x in text for x in ('VMFault','MON|ERROR','LADYBIRD|FAIL|','WINDOW|HANDLER-EXCEPTION','WINDOW|JOB-EXCEPTION','SCRIPT|JS-ASSERT-ERROR')),text[-5000:]
  return text
 def wait(pattern,start=0,timeout=65):
  end=time.monotonic()+timeout
  while time.monotonic()<end:
   m=re.search(pattern,output()[start:])
   if m:return m
   time.sleep(.08)
  raise TimeoutError(pattern+': '+output()[-6000:])
 def events(xs):q.send('input-send-event',{'events':xs})
 def requests_for(path):return sum(json.loads(line).get('path')==path for line in (stage/'requests.jsonl').read_text().splitlines())
 def key(n):
  events([{'type':'key','data':{'down':True,'key':{'type':'qcode','data':n}}}]);time.sleep(.025)
  events([{'type':'key','data':{'down':False,'key':{'type':'qcode','data':n}}}]);time.sleep(.025)
 def combo(*names):events([{'type':'key','data':{'down':v,'key':{'type':'qcode','data':n}}} for v,ns in ((True,names),(False,names[::-1])) for n in ns])
 def address(url):
  start=len(output());combo('ctrl','l');wait(r'BROWSER\|ADDRESS-FOCUS',start)
  for c in url:
   if c==':':combo('shift','semicolon')
   else:key({'/':'slash','-':'minus','.':'dot','?':'slash'}.get(c,c))
   time.sleep(.08)
  time.sleep(.3);key('ret');wait(r'BROWSER\|ADDRESS-SUBMIT\|url='+re.escape(url),start);return start
 def ready(start=0):wait(r'NHTTPS\|CHECK\|resources\|ok=1',start);wait(r'IMAGE\|DECODE\|mime=image/jpeg',start);wait(r'IMAGE\|DECODE\|mime=image/png',start)
 def click_control(id):
  matches=re.findall(r'FORMS\|BOX\|id='+id+r'\|x=([\d.-]+)\|y=([\d.-]+)\|w=([\d.-]+)\|h=([\d.-]+)',output());assert matches,id
  x,y,w,h=map(float,matches[-1]);px=2*(52+x+w/2);py=2*(92+y+h/2)
  events([{'type':'abs','data':{'axis':axis,'value':round(value*32767/(size-1))}} for axis,value,size in (('x',px,1600),('y',py,1000))]);time.sleep(.2)
  for down in (True,False):events([{'type':'btn','data':{'down':down,'button':'left'}}]);time.sleep(.12)
 def click_link():
  hits=re.findall(r'BROWSER\|LINK-BOX\|x=([\d.-]+)\|y=([\d.-]+)\|w=([\d.-]+)\|h=([\d.-]+)',output());assert hits
  x,y,w,h=map(float,hits[-1]);px=2*(52+x+w/2);py=2*(92+y+h/2)
  events([{'type':'abs','data':{'axis':axis,'value':round(value*32767/(size-1))}} for axis,value,size in (('x',px,1600),('y',py,1000))]);time.sleep(.15)
  for down in (True,False):events([{'type':'btn','data':{'down':down,'button':'left'}}]);time.sleep(.12)
 wait(r'BROWSER\|READY\|interactive-local-forms')
 wait(r'RES\|READY')
 wait(r'SCRIPT\|DOCUMENT-COMPLETE')
 start=len(output());key('f12');ready(start)
 result['checks'].append('Verified native guest TLS loads HTML, actual stylesheet/classic script, PNG and JPEG; genuine Window load checks dimensions and stylesheet ownership')
 start=len(output());click_control('tap');wait(r'NHTTPS\|CHECK\|click\|ok=1',start)
 click_control('name');key('a');wait(r'NHTTPS\|VALUE\|Adaa',start);key('backspace');key('z');wait(r'NHTTPS\|VALUE\|Adaz',start)
 result['checks'].append('Native tablet click invokes DOM JavaScript handler and input field remains editable')
 # Capture actual guest display, require CSS text color and both image colors.
 objects=q.send('qom-list',{'path':'/machine/peripheral'})['return'];devices=[o['name'] for o in objects if 'virtio-gpu' in o.get('type','') or 'virtio-ramfb' in o.get('type','')];device={'device':devices[0]} if len(devices)==1 else {}
 time.sleep(.5);p=stage/f'boot-{boot}-https.ppm';tmp=trace.parent/'https.ppm';q.send('screendump',{'filename':str(tmp),**device});raw=tmp.read_bytes();p.write_bytes(raw);head=re.match(rb'P6\s+(\d+)\s+(\d+)\s+255\s',raw);assert head and tuple(map(int,head.groups()))==(1600,1000)
 pixels=raw[head.end():];counts={str(rgb):sum(pixels[i:i+3]==bytes(rgb) for i in range(0,len(pixels),3)) for rgb in ((170,51,119),(224,51,72),(224,51,71))};assert min(counts.values())>100,counts
 subprocess.run(['magick',p,p.with_suffix('.png')],check=True);result['https_pixels']=counts;result['scanout_sha256']['https']=hashlib.sha256(raw).hexdigest()
 stop_pixels=sum(pixels[(y*1600+x)*3:(y*1600+x)*3+3]==bytes((48,91,119)) for y in range(138,168) for x in range(1430,1528));assert stop_pixels>5,stop_pixels
 result['stop_label_pixels']=stop_pixels
 start=len(output());combo('ctrl','l');wait(r'BROWSER\|ADDRESS-FOCUS',start);key('esc');wait(r'BROWSER\|ADDRESS-RESTORED\|committed=1',start)
 time.sleep(.4);q.send('screendump',{'filename':str(tmp),**device});restored=tmp.read_bytes();restored=restored[re.match(rb'P6\s+(\d+)\s+(\d+)\s+255\s',restored).end():];restored_pixels=restored
 assert len(restored_pixels)==len(pixels) and sum(restored_pixels[(y*1600+x)*3:(y*1600+x)*3+3]==bytes((48,91,119)) for y in range(138,168) for x in range(1430,1528))>5
 result['checks'].append('Stop is visible in real scanout; Escape restores the committed HTTPS address, confirmed from native address state after redraw')
 boundaries={'visible_stop':True,'escape_url':True}
 start=address(origin+'/wrong-type');wait(r'NHTTPS\|NAVIGATION-FAILED',start);assert 'NHTTPS|PAGE|' not in output()[start:]
 start=address(origin+'/case-type');ready(start);boundaries['mime_essence']=True
 result['checks'].append('HTML requires exact MIME essence; mixed-case text/html with parameters succeeds and text/html-bogus stays unparsed')
 start=address(origin+'/policy.html');ready(start);wait(r'NHTTPS\|CHECK\|packaged-denied\|ok=1',start);assert 'packaged-allowed' not in output()[start:];boundaries['packaged_origin']=True
 result['checks'].append('HTTPS source cannot reach embedded resource-scheme assets through another ResourceLoader backend')
 previous_replace_requests=requests_for('/replace-slow.html');start=address(origin+'/replace-slow.html');end=time.monotonic()+10
 while time.monotonic()<end:
  if requests_for('/replace-slow.html')>previous_replace_requests:break
  time.sleep(.05)
 else:raise TimeoutError('supersession request did not reach controlled server')
 key('f12');wait(r'NHTTPS\|PAGE\|url='+re.escape(origin+'/index.html'),start,3);ready(start);boundaries['superseded_navigation']=True
 result['checks'].append('New navigation cancels the active superseded top-level job without waiting for its blocked server response')
 start=address(origin+'/long-link.html');ready(start);click_link();wait(r'NHTTPS\|LINK-REJECTED\|too-long',start);boundaries['oversized_link']=True
 result['checks'].append('Clicking an oversized URL reports a bounded navigation error without killing the guest')
 start=address(origin+'/pending.html');wait(r'NHTTPS\|CHECK\|cancel-armed\|ok=1',start);key('esc');wait(r'NHTTPS\|STOPPED',start);wait(r'NHTTPS\|CHECK\|pending-link-error\|ok=1',start)
 boundaries['active_stop']=True;result['checks'].append('Stop may deliver legitimate active-document error/load events without fatal fixture assertions')
 start=len(output());key('f12');ready(start)

 start=address(origin+'/pending.html');wait(r'NHTTPS\|CHECK\|cancel-armed',start);combo('alt','left');wait(r'BROWSER\|PAGE',start);wait(r'RES\|READY',start)
 assert 'NHTTPS|CHECK|pending-link-error' not in output()[start:]
 result['checks'].append('Navigation during pending HTTPS stylesheet suppresses retired error handlers and balances outstanding work')
 start=len(output());key('f12');wait(r'NHTTPS\|PAGE\|url='+re.escape(origin+'/index.html'),start);ready(start)
 for path,marker in (('/redirect',r'NHTTPS\|CHECK\|resources\|ok=1'),('/cross',r'NHTTPS\|REDIRECT-DENIED'),('/downgrade',r'NHTTPS\|REDIRECT-DENIED'),('/loop',r'NHTTPS\|REDIRECT-DENIED'),('/missing',r'NHTTPS\|HTTP-ERROR\|status=404'),('/oversize',r'NHTTPS\|ERROR\|code=0\|status=200\|length=65537')):
  start=address(origin+path);wait(marker,start)
  if path!='/redirect':wait(r'NHTTPS\|NAVIGATION-FAILED',start)
  result['checks'].append('HTTPS '+path+' response and recovery')
 start=address(f'https://10.0.2.2:{cfg["bad_port"]}/index.html');wait(r'NHTTPS\|ERROR\|code=9',start);wait(r'NHTTPS\|NAVIGATION-FAILED',start)
 result['checks'].append('Guest TLS rejects untrusted certificate; old page remains usable')
 prior_slow_requests=requests_for('/slow.html');start=address(origin+'/slow.html');worker_start=wait(r'HTTPS\|START\|id=(\d+)',start);slow_request_deadline=time.monotonic()+8
 while time.monotonic()<slow_request_deadline:
  if requests_for('/slow.html')>prior_slow_requests:break
  time.sleep(.05)
 else:raise TimeoutError('controlled slow response did not reach fixture server')
 combo('ctrl','l');wait(r'BROWSER\|ADDRESS-FOCUS',start);key('esc');events([{'type':'abs','data':{'axis':'x','value':round(1470*32767/1599)}},{'type':'abs','data':{'axis':'y','value':round(152*32767/999)}}]);time.sleep(.15)
 for down in (True,False):events([{'type':'btn','data':{'down':down,'button':'left'}}]);time.sleep(.12)
 wait(r'NHTTPS\|STOPPED',start)
 release_slow_response();wait(r'HTTPS\|CANCEL\|command_seq=\d+\|job_seq='+worker_start.group(1),start,10);time.sleep(.3);assert 'NHTTPS|PAGE|' not in output()[start:]
 result['checks'].append('Stop cancels delayed TLS request; native address input responds before completion and no late page commits')
 start=address(origin+'/index.html');ready(start)
 start=address(origin+'/errors.html');ready(start);wait(r'NHTTPS\|CHECK\|negative-resources',start)
 result['checks'].append('Actual HTTPS missing CSS, wrong MIME script, oversized script and corrupt PNG fail through engine error events; valid resources stay usable')
 # Return to local page and exercise old-realm collection after real network resources.
 start=len(output());combo('alt','left');wait(r'BROWSER\|PAGE',start);wait(r'RES\|READY',start);wait(r'SCRIPT\|DOCUMENT-COMPLETE',start);key('f8');wait(r'WINDOW\|CHECK\|retired-realms-collected',start)
 result['checks'].append('Network-loaded DOM, images, scripts and realms retire/collect and local browser recovers')
 result.update(passed=True,network=True,https=True,https_boundaries=boundaries,development=development)
 (stage/f'boot-{boot}-interaction.json').write_text(json.dumps(result,indent=2)+'\n');return result
