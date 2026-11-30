"""Reuse genuine-input forms/Window checks, then inspect real resource scanout."""
import importlib.util,json,re,time,subprocess,hashlib
from pathlib import Path
from mac_console import locked
ROOT=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location('window_exercise',ROOT/'experiments/ladybird-native-images/baseline_exercise.py');base=importlib.util.module_from_spec(spec);spec.loader.exec_module(base)
def exercise(q,trace,stage,boot,scripts_only=False,script_start=1,images_only=False,image_start=1):
 def output():
  assert not locked(),'Mac locked during resource tests'
  t=trace.read_text(errors='replace')
  assert not any(s in t for s in ('IMAGE|FAIL|','SCRIPT|OLD-DOCUMENT-EVAL','SCRIPT|FAIL|','RES|FAIL|','RES|DENY|','LINK|DENY|','LINK|REGRESSION-FAIL','LIBWEB|DENY|','WINDOW|JOB-EXCEPTION','WINDOW|HANDLER-EXCEPTION','FORMS|HANDLER-EXCEPTION','LADYBIRD|FAIL|','VMFault','MON|ERROR','WINDOW|STALE-CALLBACK|FAIL')),t[-5000:]
  return t
 def wait(pattern,start=0):
  end=time.monotonic()+60
  while time.monotonic()<end:
   m=re.search(pattern,output()[start:])
   if m:return m
   time.sleep(.08)
  raise TimeoutError(pattern+': '+output()[-3000:])
 def key(code):q.send('input-send-event',{'events':[{'type':'key','data':{'down':v,'key':{'type':'qcode','data':code}}} for v in (True,False)]})
 def combo(*names):q.send('input-send-event',{'events':[{'type':'key','data':{'down':v,'key':{'type':'qcode','data':n}}} for v,seq in ((True,names),(False,names[::-1])) for n in seq]})
 wait(r'BROWSER\|READY\|interactive-local-forms')
 if scripts_only:result={'checks':[]}
 else:
  wait(r'WINDOW\|CHECK\|timers-Promise-microtask-order-and-cancellation')
  wait(r'RES\|READY\|styles=2\|scripts=2\|images=2\|policy-denials=3')
  start=len(output());q.send('input-send-event',{'events':[{'type':'abs','data':{'axis':'x','value':28689}},{'type':'abs','data':{'axis':'y','value':29520}}]})
  wait(r'BROWSER\|POINTER-ACK',start)
  result=base.exercise(q,trace,stage,boot)
  objects=q.send('qom-list',{'path':'/machine/peripheral'})['return'];devices=[o['name'] for o in objects if 'virtio-gpu' in o.get('type','') or 'virtio-ramfb' in o.get('type','')];screen_device={'device':devices[0]} if len(devices)==1 else {}
  def screen(name,expected='Packaged CSS, scripts and images ready'):
   end=time.monotonic()+40
   while time.monotonic()<end:
    time.sleep(.25);tmp=trace.parent/'resources-screen.ppm';q.send('screendump',{'filename':str(tmp),**screen_device});raw=tmp.read_bytes();head=re.match(rb'P6\s+(\d+)\s+(\d+)\s+255\s',raw);assert head and tuple(map(int,head.groups()))==(1600,1000)
    p=stage/f'boot-{boot}-{name}.ppm';p.write_bytes(raw);png=p.with_suffix('.png');subprocess.run(['magick',str(p),str(png)],check=True,timeout=20)
    ocr=subprocess.check_output(['tesseract',str(p),'stdout','--psm','11'],stderr=subprocess.DEVNULL,text=True,timeout=30)
    norm=lambda s:re.sub('[^a-z0-9]','',s.lower())
    pixels=raw[head.end():]
    palette=[(224,51,72),(35,180,114),(43,97,220),(29,171,192),tuple((b*127+c*128+127)//255 for b,c in zip((230,240,248),(220,53,155)))]
    if name=='native-images':palette=[(224,51,71)]
    counts=[sum(pixels[i:i+3]==bytes(rgb) for i in range(0,len(pixels),3)) for rgb in palette]
    # The inherited baseline timer and JPEG test both legitimately update this label.
    ready=norm(expected) in norm(ocr) or (name=='native-images' and norm('Packaged CSS, scripts and images ready') in norm(ocr))
    if ready and min(counts)>500:
     (stage/f'boot-{boot}-{name}.ocr.txt').write_text(ocr);result['scanout_sha256'][name]=hashlib.sha256(pixels).hexdigest();result.setdefault('image_pixel_counts',[]).append(counts);return
    output()
   raise AssertionError('resource pixel/OCR mismatch '+name+': '+str(counts)+' '+ocr)
  start=len(output());key('end');m=wait(r'BROWSER\|SCROLL\|y=[\d.]+',start);wait(r'PAINT\|FRAME\|[^\n]*scroll=[\d.]+',start+m.end())
  start=len(output());key('up');m=wait(r'BROWSER\|SCROLL\|y=[\d.]+',start);wait(r'PAINT\|FRAME\|[^\n]*scroll=[\d.]+',start+m.end());screen('packaged-images')
  result['checks'].append('Packaged stylesheet, ordered deferred classic scripts and two decoded PNGs update genuine DOM/style/layout and real scanout; alpha blending verified by pixel colors')
  assert 'SCRIPT|RESOURCE-ERROR' in output() and 'SCRIPT|CHECK|cancelable-Window-ErrorEvent' in output() and output().count('IMAGE|ERROR|decode-or-dimensions')>=2
  result['checks'].append('Missing CSS, invalid script, wrong MIME, corrupt/oversized PNG and forbidden file/network/traversal requests fail without preventing the valid page from loading')
  start=len(output());key('f9');wait(r'RES\|RETIREMENT-ARMED',start);wait(r'RES\|RETIRED-COMPLETION-SUPPRESSED',start);wait(r'RES\|READY\|',start);wait(r'WINDOW\|CHECK\|timers-Promise-microtask-order-and-cancellation',start)
  key('f8');wait(r'RES\|CHECK\|retired-sessions-collected\|count=[1-9]\d*\|pending=0',start)
  wait(r'WINDOW\|CHECK\|retired-realms-collected',start)
  assert 'IMAGE|RETIRED|decoded-bytes=0' in output()[start:]
  result['checks'].append('Navigation before package completion suppresses the stale external script, releases old decoded images and garbage-collects retired sessions/Window realms with no pending loads')
  start=len(output());key('f6');wait(r'LINK\|CHECK\|all-16-lifecycle-stages-passed',start)
  stages=re.findall(r'LINK\|STYLE\|step=(\d+)\|sheets=(\d+)\|color=([^\n]+)',output()[start:]);assert [int(v[0]) for v in stages]==list(range(16)),stages
  assert output()[start:].count('LINK|STALE-COMPLETION-SUPPRESSED')>=2
  result['stylesheet_stages']=stages
  result['checks'].append('Real HTMLLinkElement and document.styleSheets: DOM-order cascade, disable/enable, href/rel changes, insertion/reordering/removal, media changes, errors and stale-load suppression; 16 computed-style stages')
  start=len(output());key('f4');wait(r'LINK\|CHECK\|rel-and-reentrant-load-error-regressions-passed',start)
  regressions=re.findall(r'LINK\|REGRESSION\|stage=(\d+)\|delayed=(\d+)\|pending=(\d+)\|sheets=(\d+)\|color=([^\n]+)',output()[start:]);assert [int(v[0]) for v in regressions]==list(range(6)),regressions
  result['stylesheet_regressions']=regressions
  result['checks'].append('Benign rel edits retain loaded and pending stylesheets; synchronous load/error handlers preserve the replacement request load guard and styles')
  key('home');wait(r'BROWSER\|SCROLL\|y=0',start)
  time.sleep(.5)
  tmp=trace.parent/'styles-screen.ppm';q.send('screendump',{'filename':str(tmp),**screen_device});p=stage/f'boot-{boot}-stylesheets.ppm';p.write_bytes(tmp.read_bytes());subprocess.run(['magick',str(p),str(p.with_suffix('.png'))],check=True,timeout=20)
  ocr=subprocess.check_output(['tesseract',str(p),'stdout','--psm','11'],stderr=subprocess.DEVNULL,text=True,timeout=30);assert 'upstreamstylesheetsandjavascriptupdatespassed' in re.sub('[^a-z]','',ocr.lower()),ocr
  raw=p.read_bytes();head=re.match(rb'P6\s+(\d+)\s+(\d+)\s+255\s',raw);assert head and tuple(map(int,head.groups()))==(1600,1000)
  pixels=raw[head.end():];count=sum(pixels[i:i+3]==bytes((170,51,119)) for i in range(0,len(pixels),3));assert count>100,('Updated stylesheet text pixels missing',count)
  result['updated_stylesheet_color_pixels']=count
  result['stylesheet_scanout_sha256']=hashlib.sha256(raw).hexdigest()
  # Queue a real link load and navigate in the same input turn, then audit GC.
  start=len(output());key('f5');wait(r'LINK\|NAVIGATION-ARMED',start);wait(r'LINK\|STALE-COMPLETION-SUPPRESSED',start);wait(r'RES\|READY\|',start);wait(r'WINDOW\|CHECK\|timers-Promise-microtask-order-and-cancellation',start)
  key('f8');wait(r'WINDOW\|CHECK\|retired-realms-collected',start)
  result['checks'].append('In-flight upstream link completion is suppressed across navigation; old stylesheet lists, link cells and Window realm are collected')
 # Each F3 step builds a fresh realm/document so per-document quotas are real.
 script_cases=[['dynamic-default-and-ordered'],['resource-errors-separated','execution-errors-still-load'],['started-src-detach-reinsert','unsupported-module-error','exact-response-limit'],['admission-quota-and-usability'],['load-navigation-handler-finished'],['error-navigation-handler-finished'],['throwing-error-listener-bounded'],['parser-defer-order-and-async-precedence'],['async-does-not-delay-DOMContentLoaded','async-delays-Window-load'],['BURST'],['remaining-old-load-listeners-suppressed'],['Window-error-navigation-finished'],['parser-data-types-and-inline-classic','parser-unsupported-types-error','parser-empty-becomes-dynamic'],['EOF-marked-script-inert'],['image-load-navigation-finished'],['image-error-navigation-finished'],['styles-do-not-consume-script-budget'],['script-outstanding-limit','script-budget-recovery'],['readiness-navigation-finished'],['DOMContentLoaded-navigation-finished'],['reentrant-load-keeps-document-guard']]
 if images_only:script_cases=[]
 for selected in range(script_start-1):
  start=len(output());key('f2');wait(r'SCRIPT\|TRIAL-SELECTED\|'+str(selected+1),start)
 for trial,labels in enumerate(script_cases,1):
  if trial<script_start:continue
  start=len(output());key('f3')
  for label in labels:wait((r'SCRIPT\|BURST\|queued-navigation' if label=='BURST' else r'SCRIPT\|CHECK\|'+re.escape(label)),start)
  wait(r'SCRIPT\|DOCUMENT-COMPLETE\|',start)
  if labels==['BURST']:
   assert 'SCRIPT|LIMIT|aggregate-requests' in output()[start:] and 'SCRIPT|LIMIT|link-requests' in output()[start:]
  if trial in (19,20):assert len(re.findall(r'BROWSER\|PAGE\|',output()[start:]))==1,output()[start:]
  result['checks'].append('Native script trial '+str(trial)+': '+', '.join(labels))
 if not images_only:
  start=len(output());key('f8');wait(r'SCRIPT\|CHECK\|retired-sessions-collected\|count=[1-9]\d*\|records=[1-9]\d*\|outstanding=0',start);wait(r'WINDOW\|CHECK\|retired-realms-collected',start)
  result['checks'].append('Script queues, transport callbacks, retired ClassicScript records and Window realms released after navigation with pending work')
 if not scripts_only:
  start=len(output());key('end');wait(r'BROWSER\|SCROLL\|y=[\d.]+',start);key('up');wait(r'PAINT\|FRAME\|',start)
  screen('native-classic-scripts','Native upstream classic scripts passed')
  result['checks'].append('Upstream classic-script DOM mutation reaches real scanout; native PNG image pipeline remains intact')
 image_cases=[['PNG-intrinsic-and-complete','JPEG-intrinsic-and-complete'],['newest-src-wins'],['shared-image-requests'],['failure-and-recovery'],['navigation-with-pending-image'],['load-navigation-handler-finished'],['error-navigation-handler-finished'],['request-limit-failures','request-budget-recovered'],['decoded-memory-limit','memory-budget-recovered'],['element-limit-errors-and-usability'],['shared-cache-bounded','cache-budget-recovered'],['reentrant-src-load-handler']]
 regressions=['empty-source-generation','invalid-source-generation','replacement-load-guard-settles','same-pending-url-completes','transient-quota-same-url-retry','collected-element-slots-reused','intrinsic-ratio-one-axis','shared-callback-fanout-GC']
 image_cases += [[v] for v in regressions]
 regression_results=[]
 for n in range(image_start-1):
  start=len(output());key('f11');wait(r'IMAGE\|TRIAL-SELECTED\|'+str(n+1),start)
 for trial,labels in enumerate(image_cases,1):
  if trial<image_start:continue
  start=len(output());key('f10')
  for label in labels:
   if trial>=13:
    r=wait(r'IMAGE\|REGRESSION\|'+re.escape(label)+r'\|ok=([01])',start);regression_results.append((label,r[1]=='1'))
   else:wait(r'IMAGE\|CHECK\|'+re.escape(label),start)
  time.sleep(.35)
  if trial==1 and not scripts_only:
   key('end');wait(r'BROWSER\|SCROLL\|y=',start);key('up');key('up');key('up');screen('native-images','Native image pipeline: PNG and JPEG ready')
  if trial==3:assert output()[start:].count('IMAGE|DECODE|mime=image/jpeg')==1
  if trial==5:wait(r'IMAGE\|STALE-COMPLETION-SUPPRESSED',start)
  if trial==8:assert 'IMAGE|LIMIT|outstanding' in output()[start:]
  start=len(output());key('f8');wait(r'IMAGE\|CHECK\|retired-elements-requests-collected',start)
  result['checks'].append('Native image trial '+str(trial)+': '+', '.join(labels))
 assert all(ok for label,ok in regression_results),regression_results
 result['image_regressions']=regression_results;result['image_start']=image_start
 result['image_checks']=re.findall(r'IMAGE\|CHECK\|([^\r\n]+)',output())
 result['script_checks']=re.findall(r'SCRIPT\|CHECK\|([^\r\n]+)',output())
 result['passed']=True;result['packaged_resources']=not scripts_only;result['scripts_only']=scripts_only;result['images_only']=images_only;result['script_start']=script_start;result['network']=False;result['storage']=False
 (stage/f'boot-{boot}-interaction.json').write_text(json.dumps(result,indent=2)+'\n');return result
