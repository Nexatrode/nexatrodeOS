# SPDX-License-Identifier: BSD-2-Clause
"""Actual DOM range APIs and safe UTF-16 rendering, through real VirtIO input."""
import hashlib,importlib.util,json,os,re,subprocess,time
from prepare import CONTROLS_SOURCE
from frame_sync import frame_pattern
from input_keys import keys_for_character
spec=importlib.util.spec_from_file_location('selection_controls_exercise',CONTROLS_SOURCE/'exercise.py');parent=importlib.util.module_from_spec(spec);spec.loader.exec_module(parent)
API_KEYS=frozenset('api-present value-collapses-end backward start-adjusts-end end-adjusts-start nullable clamp-direction reversed select-all replace-selected mode-select mode-start mode-end mode-preserve invalid-range receiver utf16-range split-dom-preserved long-range-replace reset-clamp queued-not-inline queued-events'.split())

def exercise(q,trace,stage,boot,*args):
 phase=os.getenv('LADYBIRD_SELECTION_PHASE');assert phase in (None,'api','unicode','editing','geometry','ownership','callbacks','focused','limits','history-focus','activation','focus-admission','pointer-release')
 if phase=='history-focus':
  import history_exercise
  old=os.environ.get('LADYBIRD_HISTORY_FOCUS_ONLY');os.environ['LADYBIRD_HISTORY_FOCUS_ONLY']='1'
  try:return history_exercise.exercise(q,trace,stage,boot,*args)
  finally:
   if old is None:os.environ.pop('LADYBIRD_HISTORY_FOCUS_ONLY',None)
   else:os.environ['LADYBIRD_HISTORY_FOCUS_ONLY']=old
 result=dict(passed=False,development=True,checks=[],scanout_sha256={}) if phase else parent.exercise(q,trace,stage,boot,*args)
 result['passed']=False;result['selection']={}
 origin='https://10.0.2.2:'+str(json.loads((stage/'fixture.json').read_text())['good_port'])
 def output():
  text=trace.read_text(errors='replace') if trace.exists() else ''
  assert not any(s in text for s in ('LADYBIRD|FAIL|','MON|ERROR','VMFault','WINDOW|STALE-CALLBACK|FAIL','SCRIPT|OLD-DOCUMENT-EVAL','SCRIPT|JS-ASSERT-ERROR','SCRIPT|UNHANDLED-EXCEPTION')),text[-3500:]
  bad=re.findall(r'NHTTPS\|CHECK\|selection-([^\r\n]*)\|ok=0',text);assert not bad,bad
  return text
 def wait(pattern,start=0):
  end=time.monotonic()+55
  while time.monotonic()<end:
   match=re.search(pattern,output()[start:])
   if match:return start+match.end()
   time.sleep(.04)
  raise TimeoutError(pattern+': '+output()[-2000:])
 def keys(names):q.send('input-send-event',{'events':[{'type':'key','data':{'down':down,'key':{'type':'qcode','data':name}}} for down,items in ((True,names),(False,names[::-1])) for name in items]})
 def address(url):
  start=len(output());keys(['ctrl','l']);cursor=wait(frame_pattern(),wait(r'BROWSER\|ADDRESS-FOCUS',start))
  for char in url:
   names=keys_for_character(char);keys(names)
   for _ in names:cursor=wait(frame_pattern().replace(r'PAINT\|FRAME\|',r'PAINT\|FRAME\|phase=100\|'),cursor)
  keys(['ret']);return start
 def load(path):
  start=address(path if '://' in path else origin+path)
  done=wait(r'HISTORY\|SETTLED[^\r\n]*\n',start);wait(frame_pattern(),done);return start
 def click_box(box,start=None,offset=None):
  x,y,w,h=map(float,box);px=x+(offset if offset is not None else w/2);py=y+h/2
  before=len(output());q.send('input-send-event',{'events':[{'type':'abs','data':{'axis':'x','value':round((52+px)*32767/800)}},{'type':'abs','data':{'axis':'y','value':round((92+py)*32767/500)}}]});wait(frame_pattern(),before)
  before=len(output());q.send('input-send-event',{'events':[{'type':'btn','data':{'down':down,'button':'left'}} for down in (True,False)]});wait(frame_pattern(),before);return before
 def boxes(identifier,start=0):
  return re.findall(r'FORMS\|BOX\|id='+identifier+r'\|x=([\d.-]+)\|y=([\d.-]+)\|w=([\d.-]+)\|h=([\d.-]+)',output()[start:])
 def snapshot(name,field=False):
  path=stage/f'boot-{boot}-{name}.ppm';q.send('screendump',{'filename':str(path)})
  raw=path.read_bytes();head=re.match(rb'P6\s+(\d+)\s+(\d+)\s+255\s',raw);assert head and tuple(map(int,head.groups()))==(1600,1000)
  subprocess.run(['magick',str(path),str(path.with_suffix('.png'))],check=True,timeout=20)
  result['scanout_sha256'][name]=hashlib.sha256(raw).hexdigest()
  if field:
   boxes=re.findall(r'FORMS\|BOX\|id=selection-field\|x=([\d.-]+)\|y=([\d.-]+)\|w=([\d.-]+)\|h=([\d.-]+)',output());assert boxes
   x,y,w,h=map(float,boxes[-1]);pixels=raw[head.end():];ink=0
   for py in range(max(184,round((92+y+2)*2)),min(876,round((92+y+h-2)*2))):
    for px in range(max(104,round((52+x+2)*2)),min(1496,round((52+x+w-2)*2))):ink+=pixels[(py*1600+px)*3:(py*1600+px)*3+3]==bytes.fromhex('23374f')
   assert ink>10,('native field value ink absent',ink)
  return raw[head.end():]
 wait(r'BROWSER\|READY\|interactive-local-forms');wait(r'HISTORY\|SETTLED[^\r\n]*\n')
 start=len(output());keys(['alt','f1']);wait(r'SELECTION\|CHECK\|native-Unicode-boundaries\|cases=7',start)
 result['selection']['native_unicode_boundaries']=True;result['checks'].append('Actual C++/Rust grapheme boundary ABI, offsets and bounded-value handling')
 if phase in (None,'api','focused'):
  start=load('/selection-api.html');end=wait(r'NHTTPS\|CHECK\|selection-queued-events\|ok=1',start);wait(frame_pattern(),end)
  seen=set(re.findall(r'NHTTPS\|CHECK\|selection-([^\r\n|]+)\|ok=1',output()[start:]));assert API_KEYS<=seen,API_KEYS-seen
  result['selection'].update({name.replace('-','_'):True for name in API_KEYS});snapshot('selection-api',True);result['checks'].append('Genuine upstream DOM range algorithms, bindings, modes, exceptions and queued events')
 if phase in (None,'editing','focused'):
  from editing_cases import CASES
  start=load('/selection-editing.html');wait(r'NHTTPS\|CHECK\|selection-editing-ready\|ok=1',start)
  cursor=click_box(boxes('selection-field',start)[-1])
  for name,names,*_ in CASES:
   cursor=wait(r'NHTTPS\|CHECK\|selection-armed-'+name+r'\|ok=1',cursor)
   keys(names);cursor=wait(r'NHTTPS\|CHECK\|selection-edit-'+name+r'\|ok=1',cursor);result['selection']['edit_'+name.replace('-','_')]=True
  wait(r'NHTTPS\|CHECK\|selection-editing-complete\|ok=1',cursor);snapshot('selection-editing',True);result['checks'].append('Native range-based keyboard defaults, grapheme edits, readonly/cancellation and reentrant value/range/focus')
 if phase in (None,'geometry','focused'):
  start=load('/selection-geometry.html');wait(r'NHTTPS\|CHECK\|selection-geometry-ready\|ok=1',start)
  before=len(output());keys(['shift','tab']);wait(r'NHTTPS\|CHECK\|selection-fresh-tab\|ok=1',before);wait(r'HISTORY\|FOCUS-REVEAL[^\r\n]*\|id=selection-low',before);result['selection']['fresh_tab']=True
  before=len(output());keys(['tab']);wait(frame_pattern(),before)
  click_box(boxes('selection-field',start)[-1],offset=12)
  def key_frame(names):
   before=len(output());keys(names);wait(r'NHTTPS\|CHECK\|selection-geometry-key\|ok=1',before);return before
  def field_pixels(name,box,selected=False):
   pixels=snapshot(name);x,y,w,h=map(float,box);bounds=(round((52+x+10)*2),round((92+y+8)*2),round((52+x+w-10)*2),round((92+y+h-8)*2))
   found={rgb:0 for rgb in ('087783','b5edf2','772211')};outside=0
   for py in range(184,876):
    for px in range(104,1496):
     pixel=pixels[(py*1600+px)*3:(py*1600+px)*3+3].hex()
     if pixel in found:
      found[pixel]+=1
      if pixel in ('087783','b5edf2') and not(bounds[0]<=px<bounds[2] and bounds[1]<=py<bounds[3]):outside+=1
   assert found['772211']>10,('author text ink',found)
   assert found['b5edf2' if selected else '087783']>20,('selection/caret pixels',found)
   assert outside==0,('selection/caret escaped actual field content clip',outside,bounds)
   found['escaped']=outside;result.setdefault('selection_pixels',{})[name]=found
   return found
  wait(r'NHTTPS\|CHECK\|selection-pointer-start\|ok=1',start);result['selection']['pointer_caret']=True
  key_frame(['end']);box=boxes('selection-field',start)[-1];field_pixels('selection-end-caret',box);result['selection']['visible_caret_follow']=True
  key_frame(['shift','home']);field_pixels('selection-highlight',box,True);result['selection']['visible_selection_clip']=True
  key_frame(['end']);key_frame(['g']);field_pixels('selection-active-style',boxes('selection-field',start)[-1]);result['selection']['active_style_follow']=True
  click_box(boxes('selection-resize',start)[-1]);wait(r'NHTTPS\|CHECK\|selection-geometry-mutated\|ok=1',start)
  key_frame(['end']);field_pixels('selection-font-width',boxes('selection-field',start)[-1]);result['selection']['font_width_follow']=True
  result['checks'].append('Actual2x scanout caret/highlight/author ink clipped to field after End, Shift+Home and font/width mutation')
  duplicate=boxes('duplicate',start)[-2:];assert len(duplicate)==2
  for index,box in enumerate(duplicate):
   click_box(box,offset=3);keys(['home']);before=len(output());keys(['x']);wait(r'NHTTPS\|CHECK\|selection-duplicate-'+('first' if index==0 else 'second')+r'\|ok=1',before)
  result['selection']['duplicate_identity']=True
  before=len(output());keys(['tab']);wait(r'NHTTPS\|CHECK\|selection-low-focused\|ok=1',before)
  wait(r'HISTORY\|FOCUS-REVEAL[^\r\n]*\|id=selection-low',before)
  reveal=re.search(r'HISTORY\|FOCUS-REVEAL\|[^\r\n]*scroll=([0-9.]+)\|id=selection-low',output()[before:]);assert reveal and float(reveal[1])>0
  snapshot('selection-offscreen-focus');result['selection']['offscreen_focus']=True;result['checks'].append('Duplicate IDs preserve separate native views; Tab reveals the actual offscreen control')
  start=load('/selection-long.html');wait(r'NHTTPS\|CHECK\|selection-long-ready\|ok=1',start);click_box(boxes('selection-field',start)[-1],offset=12)
  def saved_pixels(name):
   raw=(stage/f'boot-{boot}-{name}.ppm').read_bytes();head=re.match(rb'P6\s+1600\s+1000\s+255\s',raw);assert head;return raw[head.end():]
  def author_ink(pixels,box):
   x,y,w,h=map(float,box);return {py*1600+px for py in range(round((92+y+8)*2),round((92+y+h-8)*2)) for px in range(round((52+x+18)*2),round((52+x+w-18)*2)) if pixels[(py*1600+px)*3:(py*1600+px)*3+3]==bytes.fromhex('772211')}
  box=boxes('selection-field',start)[-1]
  before=len(output());keys(['home']);wait(r'NHTTPS\|CHECK\|selection-long-home\|ok=1',before);field_pixels('selection-long-home',box)
  original=author_ink(saved_pixels('selection-long-home'),box);assert original
  before=len(output());keys(['p']);cursor=wait(r'NHTTPS\|CHECK\|selection-dom-range-end\|ok=1',before);wait(frame_pattern(),cursor);assert author_ink(snapshot('selection-dom-end'),box)==original
  before=len(output());keys(['end']);wait(r'NHTTPS\|CHECK\|selection-long-end\|ok=1',before);field_pixels('selection-long-end',box);result['selection']['long_window_follow']=True
  original=author_ink(saved_pixels('selection-long-end'),box);assert original
  before=len(output());keys(['p']);cursor=wait(r'NHTTPS\|CHECK\|selection-dom-range-home\|ok=1',before);wait(frame_pattern(),cursor);assert author_ink(snapshot('selection-dom-home'),box)==original
  before=len(output());keys(['home']);wait(r'NHTTPS\|CHECK\|selection-long-home\|ok=1',before);field_pixels('selection-long-home',box);result['selection']['long_window_home']=True;result['selection']['programmatic_scroll_policy']=True;result['checks'].append('DOM range changes preserve actual horizontal ink in both directions; native End/Home follow the caret')

  start=load('/selection-detach.html');wait(r'NHTTPS\|CHECK\|selection-detach-ready\|ok=1',start);click_box(boxes('selection-field',start)[-1]);before=len(output());keys(['x']);wait(r'NHTTPS\|CHECK\|selection-detached-preserved\|ok=1',before);result['selection']['detached_beforeinput']=True;result['checks'].append('Actual beforeinput detachment preserves retired input value and suppresses stale input event')
 if phase in (None,'ownership','focused'):
  start=load('/selection-replace-controls.html');wait(r'NHTTPS\|CHECK\|selection-replaced-control\|ok=1',start);result['selection']['bounded_view_ownership']=True;result['checks'].append('All16 rooted field views replaced inside one script callback without stale-slot growth')
 if phase in (None,'callbacks','focused'):
  start=load('/selection-detach.html');wait(r'NHTTPS\|CHECK\|selection-detach-ready\|ok=1',start)
  before=len(output());keys(['alt','f2']);wait(r'NHTTPS\|CHECK\|selection-repeat-keyup\|ok=1',before);wait(r'SELECTION\|CALLBACK-PROBE\|armed',before)
  before=len(output());keys(['x']);wait(r'SELECTION\|CHECK\|native-beforeinput-navigation-preserved',before);wait(r'HISTORY\|SETTLED[^\r\n]*\n',before)
  result['selection']['repeat_keyup']=True;result['selection']['reentrant_navigation']=True;result['checks'].append('Actual native repeat/keyup DOM defaults and synchronous host navigation during beforeinput suppress stale editing')
 if phase in (None,'limits','focused'):
  for case,reason in (('too-long','Text exceeds native editing limits'),('huge-cluster','Text cluster exceeds native shaping limit')):
   start=address(origin+'/selection-'+case+'.html');wait(r'SITE\|PAGE-ERROR\|reason='+reason,start);settled=wait(r'HISTORY\|SETTLED[^\r\n]*\n',start);wait(frame_pattern(),settled);snapshot('selection-'+case+'-error');result['selection'][case.replace('-','_')+'_recovery']=True
   load('/selection-surrogate.html')
  result['checks'].append('Oversize edited value and single oversize grapheme fail recoverably, with valid navigation after each error')
 if phase in (None,'focused','activation'):
  start=load('/selection-activation.html');wait(r'NHTTPS\|CHECK\|selection-activation-ready\|ok=1',start);before=len(output());keys(['ret']);wait(r'NHTTPS\|CHECK\|selection-activation-detach\|ok=1',before);result['selection']['activation_readmission']=True;result['checks'].append('Actual keyboard activation stops after mousedown detaches its rooted target')
  pixels=snapshot('selection-activation-detached');focused=sum(pixels[(py*1600+px)*3:(py*1600+px)*3+3]==bytes.fromhex('148991') for py in range(184,876) for px in range(104,1496));assert focused==0,('rejected activation left stale focus pixels',focused);result.setdefault('rejection_pixels',{})['activation_focus_pixels']=focused
 if phase in (None,'focused','focus-admission'):
  start=load('/selection-focus-admission.html');wait(r'NHTTPS\|CHECK\|selection-focus-readmission\|ok=1',start);result['selection']['focus_readmission']=True;result['checks'].append('Actual blur handler hiding the next input cancels stale focus admission')
 if phase in (None,'focused','pointer-release'):
  start=load('/selection-pointer-release.html');wait(r'NHTTPS\|CHECK\|selection-pointer-release-ready\|ok=1',start);box=boxes('selection-button',start)[-1];before=click_box(box);wait(r'NHTTPS\|CHECK\|selection-pointer-readmission\|ok=1',before);result['selection']['pointer_readmission']=True;result['checks'].append('Actual pointer release rechecks visibility after mouseup before click dispatch')
  pixels=snapshot('selection-pointer-hidden');x,y,w,h=map(float,box);px=round((52+x+w-8)*2);py=round((92+y+h/2)*2);pixel=pixels[(py*1600+px)*3:(py*1600+px)*3+3].hex();assert pixel=='f7f9fd',('rejected pointer action was not presented',pixel);result.setdefault('rejection_pixels',{})['pointer_background']=pixel;result['selection']['rejected_state_presented']=True
 for case,label in (('surrogate','surrogate-preserved'),('split','prefix-pair-preserved')):
  start=load('/selection-'+case+'.html');wait(r'NHTTPS\|CHECK\|selection-'+label+r'\|ok=1',start);snapshot('selection-'+case,True)
  result['selection'][label.replace('-','_')]=True;result['checks'].append('Actual native rendering and DOM preservation: '+case)
 start=load('resource://ladybird-demo/first-page');keys(['f8']);wait(r'WINDOW\|CHECK\|retired-realms-collected',start);wait(r'SCRIPT\|CHECK\|retired-sessions-collected',start)
 result['selection']['navigation_cleanup']=True;result['checks'].append('Actual retired document/realm collection after range tasks and Unicode fields')
 result['passed']=True;return result
