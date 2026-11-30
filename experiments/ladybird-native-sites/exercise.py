# SPDX-License-Identifier: BSD-2-Clause
"""Real VirtIO input, guest TLS and scanout acceptance, plus inherited regressions."""
import hashlib,importlib.util,json,os,re,subprocess,time
from pathlib import Path
from input_keys import keys_for_character
ROOT=Path(__file__).resolve().parents[2]
s=importlib.util.spec_from_file_location('image_exercise',ROOT/'experiments/ladybird-native-images/exercise.py');base=importlib.util.module_from_spec(s);s.loader.exec_module(base)
def exercise(q,trace,stage,boot,*args):
 development=bool(os.getenv('LADYBIRD_HTTPS_ONLY'))
 result={'checks':[],'scanout_sha256':{}} if development else base.exercise(q,trace,stage,boot,*args)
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
 def key(n):events([{'type':'key','data':{'down':v,'key':{'type':'qcode','data':n}}} for v in (True,False)])
 def combo(*names):events([{'type':'key','data':{'down':v,'key':{'type':'qcode','data':n}}} for v,ns in ((True,names),(False,names[::-1])) for n in ns])
 def address(url):
  start=len(output());combo('ctrl','l');wait(r'BROWSER\|ADDRESS-FOCUS',start)
  for c in url:
   names=keys_for_character(c)
   if len(names)>1:combo(*names)
   else:key(names[0])
   time.sleep(.025)
  key('ret');return start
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
 def input_targets():
  start=address(origin+'/input-targets.html');wait(r'NHTTPS\|CHECK\|input-targets-ready\|ok=1',start);wait(r'SITE\|IDLE\|pending=0',start)
  key('tab');key('x');wait(r'NHTTPS\|VALUE\|Adax',start,10)
  click_control('');wait(r'NHTTPS\|CHECK\|idless-click\|ok=1',start,10)
  click_control('duplicate');wait(r'NHTTPS\|CHECK\|duplicate-click\|ok=1',start,10)
  result['checks'].append('Native click/typing target actual id-less and duplicate-id elements')
 wait(r'BROWSER\|READY\|interactive-local-forms')
 wait(r'RES\|READY')
 wait(r'SCRIPT\|DOCUMENT-COMPLETE')
 if os.getenv('LADYBIRD_SITE_INPUT_ONLY'):
  start=address(origin+'/async-error.html');wait(r'NHTTPS\|CHECK\|async-errors\|ok=1',start);wait(r'NHTTPS\|CHECK\|promise-error-handled\|ok=1',start)
  input_targets();result.update(passed=True,development=True);return result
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
 original=b''.join(pixels[(y*1600+300)*3:(y*1600+1350)*3] for y in range(140,173));combo('ctrl','l');key('esc');time.sleep(.3);q.send('screendump',{'filename':str(tmp),**device});restored=tmp.read_bytes();restored=restored[re.match(rb'P6\s+(\d+)\s+(\d+)\s+255\s',restored).end():];assert original==b''.join(restored[(y*1600+300)*3:(y*1600+1350)*3] for y in range(140,173))
 result['checks'].append('Stop is visible in real scanout; Escape restores the committed HTTPS address exactly')
 boundaries={'visible_stop':True,'escape_url':True}
 start=address(origin+'/wrong-type');wait(r'NHTTPS\|NAVIGATION-FAILED',start);assert 'NHTTPS|PAGE|' not in output()[start:]
 start=address(origin+'/case-type');ready(start);boundaries['mime_essence']=True
 result['checks'].append('HTML requires exact MIME essence; mixed-case text/html with parameters succeeds and text/html-bogus stays unparsed')
 start=address(origin+'/policy.html');ready(start);wait(r'NHTTPS\|CHECK\|packaged-denied\|ok=1',start);assert 'packaged-allowed' not in output()[start:];boundaries['packaged_origin']=True
 result['checks'].append('HTTPS source cannot reach embedded resource-scheme assets through another ResourceLoader backend')
 offset=(stage/'requests.jsonl').stat().st_size;start=address(origin+'/replace-slow.html');end=time.monotonic()+10
 while time.monotonic()<end:
  if '"path": "/replace-slow.html"' in (stage/'requests.jsonl').read_text()[offset:]:break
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
 start=address(origin+'/index.html');ready(start)
 for path,marker in (('/redirect',r'NHTTPS\|CHECK\|resources\|ok=1'),('/cross',r'NHTTPS\|REDIRECT-DENIED'),('/downgrade',r'NHTTPS\|REDIRECT-DENIED'),('/loop',r'NHTTPS\|REDIRECT-DENIED'),('/missing',r'NHTTPS\|HTTP-ERROR\|status=404'),('/oversize',r'NHTTPS\|ERROR\|code=0\|status=200\|length=65537')):
  start=address(origin+path);wait(marker,start)
  if path!='/redirect':wait(r'NHTTPS\|NAVIGATION-FAILED',start)
  result['checks'].append('HTTPS '+path+' response and recovery')
 start=address(f'https://10.0.2.2:{cfg["bad_port"]}/index.html');wait(r'NHTTPS\|ERROR\|code=9',start);wait(r'NHTTPS\|NAVIGATION-FAILED',start)
 result['checks'].append('Guest TLS rejects untrusted certificate; old page remains usable')
 start=address(origin+'/slow.html');wait(r'HTTPS\|START',start);combo('ctrl','l');wait(r'BROWSER\|ADDRESS-FOCUS',start);key('esc');events([{'type':'abs','data':{'axis':'x','value':round(1470*32767/1599)}},{'type':'abs','data':{'axis':'y','value':round(152*32767/999)}}]);time.sleep(.15)
 for down in (True,False):events([{'type':'btn','data':{'down':down,'button':'left'}}]);time.sleep(.12)
 wait(r'NHTTPS\|STOPPED',start)
 time.sleep(3.5);assert 'NHTTPS|PAGE|' not in output()[start:]
 result['checks'].append('Stop cancels delayed TLS request; native address input responds before completion and no late page commits')
 start=address(origin+'/index.html');ready(start)
 start=address(origin+'/errors.html');ready(start);wait(r'NHTTPS\|CHECK\|negative-resources',start)
 result['checks'].append('Actual HTTPS missing CSS, wrong MIME script, oversized script and corrupt PNG fail through engine error events; valid resources stay usable')
 # Return to local page and exercise old-realm collection after real network resources.
 start=len(output());combo('alt','left');wait(r'BROWSER\|PAGE',start);wait(r'RES\|READY',start);wait(r'SCRIPT\|DOCUMENT-COMPLETE',start);key('f8');wait(r'WINDOW\|CHECK\|retired-realms-collected',start)
 result['checks'].append('Network-loaded DOM, images, scripts and realms retire/collect and local browser recovers')
 # New recoverable-page tests use deterministic loopback content only.
 errors=[]
 for path in ('style-attribute','unsupported-svg','unsupported-template','unsupported-custom','text-limit','node-limit','deep-limit','attribute-limit','paint-limit','control-limit','css-limit','rule-limit'):
  start=address(origin+'/'+path+'.html');wait(r'SITE\|PAGE-ERROR',start)
  before=len(output());combo('ctrl','r');wait(r'SITE\|PAGE-ERROR',before)
  before=len(output());combo('alt','left');wait(r'BROWSER\|PAGE',before);wait(r'RES\|READY',before)
  start=address(origin+'/index.html');ready(start);click_control('name');key('x');wait(r'NHTTPS\|VALUE\|Adax',start)
  errors.append(path)
 result['page_error_cases']=errors;result['checks'].append('Twelve unsupported/quota/render errors recover; Reload retries, Back returns, native form input works after every error')
 for path in ('formatting','inline-style','script-error'):
  start=address(origin+'/'+path+'.html');wait(r'NHTTPS\|PAGE\|url='+re.escape(origin+'/'+path+'.html'),start);time.sleep(.5)
  assert 'SITE|PAGE-ERROR' not in output()[start:],output()[start:][-2000:]
 start=address(origin+'/async-error.html');wait(r'NHTTPS\|CHECK\|async-errors\|ok=1',start);wait(r'NHTTPS\|CHECK\|promise-error-handled\|ok=1',start)
 result['checks'].append('Malformed formatting, inline CSS, script syntax/runtime errors, timer/microtask errors and handled Promise rejection remain nonfatal')
 input_targets()
 start=address(origin+'/retry.html');wait(r'NHTTPS\|NAVIGATION-FAILED',start);before=len(output());combo('ctrl','r');wait(r'NHTTPS\|PAGE\|url='+re.escape(origin+'/retry.html'),before)
 result['checks'].append('Reload retries failed HTTP URL and succeeds without replacing it with the prior page')
 start=address(origin+'/status-304');wait(r'NHTTPS\|HTTP-ERROR\|status=304',start);wait(r'NHTTPS\|NAVIGATION-FAILED',start)
 result['checks'].append('304 with Location is not followed as a navigation redirect')
 sites=[]
 for url in ('https://example.com/','https://www.iana.org/help/example-domains','https://www.w3.org/History/19921103-hypertext/hypertext/WWW/TheProject.html'):
  start=address(url);wait(r'NHTTPS\|PAGE\|url='+re.escape(url),start,80);wait(r'SITE\|IDLE\|pending=0',start,80)
  assert 'SITE|PAGE-ERROR' not in output()[start:],output()[start:][-4000:]
  host=url.split('/')[2];assert re.search(r'HTTPS\|DONE\|id=\d+\|host='+re.escape(host)+r'\|status=200',output()[start:]),output()[start:][-4000:]
  key('pgdn');wait(r'BROWSER\|SCROLL',start);key('home');combo('ctrl','l');wait(r'BROWSER\|ADDRESS-FOCUS',start);key('esc')
  tmp=trace.parent/'site.ppm';q.send('screendump',{'filename':str(tmp),**device});raw=tmp.read_bytes();p=stage/f'boot-{boot}-site-{len(sites)+1}.ppm';p.write_bytes(raw);subprocess.run(['magick',p,p.with_suffix('.png')],check=True)
  sites.append(dict(url=url,status=200,native_dns_tls=True,scanout_sha256=hashlib.sha256(raw).hexdigest()))
  before=len(output());combo('alt','left');wait(r'BROWSER\|PAGE',before);wait(r'RES\|READY',before);key('f8');wait(r'WINDOW\|CHECK\|retired-realms-collected',before)
 result['public_sites']=sites;result['checks'].append('Three real websites use guest DNS, public certificate verification and native rendering; keyboard/scroll/address input and retired realm GC pass')
 start=address(origin+'/index.html');ready(start);click_control('tap');wait(r'NHTTPS\|CHECK\|click\|ok=1',start)
 result['checks'].append('Controlled CSS/JavaScript/images and native button work after public-site navigation')
 result.update(passed=True,network=True,https=True,https_boundaries=boundaries,development=development)
 (stage/f'boot-{boot}-interaction.json').write_text(json.dumps(result,indent=2)+'\n');return result
