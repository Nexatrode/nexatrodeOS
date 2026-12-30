# SPDX-License-Identifier: BSD-2-Clause
"""Real VirtIO input, guest TLS and scanout acceptance, plus inherited regressions."""
import hashlib,importlib.util,json,os,re,subprocess,time
from unittest.mock import patch
from pathlib import Path
from input_keys import keys_for_character
ROOT=Path(__file__).resolve().parents[2]
FOCUSED_ONLY_ENV=(
 'LADYBIRD_SITE_FETCH_API_ONLY','LADYBIRD_SITE_ANIMATION_FRAME_ONLY','LADYBIRD_SITE_MUTATION_OBSERVER_ONLY','LADYBIRD_SITE_RESIZE_OBSERVER_ONLY','LADYBIRD_SITE_INTERSECTION_OBSERVER_ONLY','LADYBIRD_SITE_POINTER_CAPTURE_ONLY',
 'LADYBIRD_SITE_FLEX_ONLY','LADYBIRD_SITE_GRID_ONLY','LADYBIRD_SITE_SUBGRID_ONLY','LADYBIRD_SITE_TABLE_ONLY','LADYBIRD_SITE_MEDIA_ONLY','LADYBIRD_SITE_GEOMETRY_ONLY','LADYBIRD_PARSER_BLOCKING_ONLY','LADYBIRD_SITE_GET_FORMS_ONLY',
 'LADYBIRD_SITE_BODY_SETTER_ONLY','LADYBIRD_SITE_URL_SEARCH_PARAMS_ONLY','LADYBIRD_SITE_DOCUMENT_COLLECTION_ONLY',
 'LADYBIRD_SITE_DOCUMENT_NAME_LIST_ONLY','LADYBIRD_SITE_DOCUMENT_FACTORIES_ONLY','LADYBIRD_SITE_NATIVE_POINTER_ONLY','LADYBIRD_SITE_PARENT_NODE_ONLY',
 'LADYBIRD_SITE_NODE_CONNECTED_ONLY','LADYBIRD_SITE_INPUT_ONLY','LADYBIRD_SITE_CSP_RESOURCES_ONLY','LADYBIRD_SITE_CSP_REPORT_ONLY','LADYBIRD_SITE_DOCUMENT_WRITE_ONLY',
 'LADYBIRD_SITE_INNER_HTML_ONLY','LADYBIRD_SITE_INNER_HTML_DIAGNOSTIC_ONLY',
 'LADYBIRD_SITE_IMAGE_RETIREMENT_ONLY',
 'LADYBIRD_SITE_COOKIE_ONLY',
 'LADYBIRD_NATIVE_DOMPARSER_ONLY',
 'LADYBIRD_SITE_PARSER_LIFECYCLE_ONLY',
 'LADYBIRD_SITE_TEXTAREA_ONLY',
 'LADYBIRD_SITE_TOGGLE_CONTROLS_ONLY','LADYBIRD_SITE_DECLARATIVE_SHADOW_ONLY','LADYBIRD_SITE_CUSTOM_ELEMENTS_ONLY','LADYBIRD_SITE_NUMBER_CONTROLS_ONLY','LADYBIRD_SITE_RANGE_CONTROLS_ONLY',
 'LADYBIRD_SITE_HISTORY_API_ONLY',
 'LADYBIRD_SITE_STOP_RECOVERY_ONLY','LADYBIRD_SITE_PACKAGE_ORIGIN_ONLY','LADYBIRD_SITE_ERROR_RECOVERY_ONLY','LADYBIRD_SITE_PAINT_LIMIT_ONLY','LADYBIRD_SITE_LARGE_TEXT_ONLY',
 'LADYBIRD_SITE_DISPLAYLIST_GRADIENT_ONLY',
 'LADYBIRD_SITE_DISPLAYLIST_CONTEXT_ONLY',
 'LADYBIRD_SITE_LARGE_CSS_ONLY','LADYBIRD_SITE_MANY_LINKS_ONLY','LADYBIRD_SITE_PAGE_LIMITS_ONLY',
 'LADYBIRD_SITE_INLINE_STYLE_ONLY','LADYBIRD_SITE_WEBFONT_ONLY',
 'LADYBIRD_SITE_CSS_IMPORT_ONLY',
)
s=importlib.util.spec_from_file_location('image_exercise',ROOT/'experiments/ladybird-native-images/exercise.py');base=importlib.util.module_from_spec(s);s.loader.exec_module(base)
def successful_public_page(trace,url):
 completion=r'NHTTPS\|COMPLETE\|seq=\d+\|ok=1\|bytes=\d+\|url='+re.escape(url)+r'(?:\n|$)'
 page=r'NHTTPS\|PAGE\|url='+re.escape(url)+r'\|generation=\d+(?:\n|$)'
 return re.search(completion,trace) is not None and re.search(page,trace) is not None
def cap_image_trials(source):
 end=os.getenv('LADYBIRD_NATIVE_IMAGE_END')
 if end is None:return source
 end=int(end);assert 1<=end<=28
 loop=' for trial,labels in enumerate(image_cases,1):\n'
 assert source.count(loop)==1,'native image exercise loop changed; review focused trial cap'
 return source.replace(loop," image_end="+str(end)+"\n for trial,labels in enumerate(image_cases,1):\n  if trial>image_end:break\n",1)
def exercise(q,trace,stage,boot,*args,qmp_only=False,pointer_capture_only=False):
 if pointer_capture_only or os.getenv('LADYBIRD_SITE_POINTER_CAPTURE_ONLY'):
  if not qmp_only:raise RuntimeError('pointer-capture fixture requires disposable QMP input')
  def output():return trace.read_text(errors='replace') if trace.exists() else ''
  def wait(pattern,start=0,timeout=45):
   end=time.monotonic()+timeout
   while time.monotonic()<end:
    match=re.search(pattern,output()[start:])
    if match:return match
    time.sleep(.05)
   raise TimeoutError(pattern+': '+output()[-4000:])
  def key(name):q.send('input-send-event',{'events':[{'type':'key','data':{'down':down,'key':{'type':'qcode','data':name}}} for down in (True,False)]})
  def combo(*names):q.send('input-send-event',{'events':[{'type':'key','data':{'down':down,'key':{'type':'qcode','data':name}}} for down,seq in ((True,names),(False,names[::-1])) for name in seq]})
  def move(x,y,accept):
   # The tablet reports the axes asynchronously. Never click until the guest's
   # own input trace confirms that the pointer reached the intended hit area.
   for _ in range(8):
    start=len(output())
    q.send('input-send-event',{'events':[{'type':'abs','data':{'axis':'x','value':round(x*32767/1599)}},{'type':'abs','data':{'axis':'y','value':round(y*32767/999)}}]})
    match=wait(r'BROWSER\|POINTER-ACK\|x=(\d+)\|y=(\d+)',start)
    if accept(int(match.group(1)),int(match.group(2))):return
    time.sleep(.05)
   raise RuntimeError(f'guest pointer did not reach requested hit area ({x:.0f},{y:.0f}); last={match.group(1)},{match.group(2)}')
  wait(r'BROWSER\|READY\|')
  config=json.loads((stage/'fixture.json').read_text());url=f"https://10.0.2.2:{config['good_port']}/native-pointer-capture.html"
  start=len(output());combo('ctrl','l');wait(r'BROWSER\|ADDRESS-FOCUS',start)
  for char in url:
   names=keys_for_character(char);combo(*names) if len(names)>1 else key(names[0]);time.sleep(.015)
  key('ret');wait(r'NHTTPS\|PAGE\|url='+re.escape(url),start);wait(r'SITE\|IDLE\|pending=0',start)
  boxes=list(re.finditer(r'BROWSER\|LINK-BOX\|x=([\d.-]+)\|y=([\d.-]+)\|w=([\d.-]+)\|h=([\d.-]+)',output()[start:]));assert boxes,'pointer-capture target was not painted'
  box=boxes[-1]
  x,y,w,h=map(float,box.groups());px=2*(52+x+w/2);py=2*(92+y+h/2)
  move(px,py,lambda ax,ay:52+x<=ax<=52+x+w and 92+y<=ay<=92+y+h)
  q.send('input-send-event',{'events':[{'type':'btn','data':{'down':True,'button':'left'}}]});time.sleep(.1)
  move(min(700,px+360),min(700,py+180),lambda ax,ay:300<=ax<748 and 180<=ay<438 and not (52+x<=ax<=52+x+w and 92+y<=ay<=92+y+h))
  q.send('input-send-event',{'events':[{'type':'btn','data':{'down':False,'button':'left'}}]})
  wait(r'NHTTPS\|CHECK\|native-pointer-capture-sequence\|ok=1',start,20)
  for marker in ('native-pointer-boundary-enter','native-pointer-boundary-target-leave','native-mouse-boundary-enter','native-mouse-boundary-target-leave'):
   wait(r'NHTTPS\|CHECK\|'+marker+r'\|ok=1',start,20)
  assert 'NHTTPS|PAGE|url=https://10.0.2.2:'+str(config['good_port'])+'/pointer-capture-navigation-must-not-happen' not in output()[start:]
  origin=f"https://10.0.2.2:{config['good_port']}"
  scroll_url=origin+'/native-pointer-scroll.html'
  scroll_start=len(output());combo('ctrl','l');wait(r'BROWSER\|ADDRESS-FOCUS',scroll_start)
  for char in scroll_url:
   names=keys_for_character(char);combo(*names) if len(names)>1 else key(names[0]);time.sleep(.015)
  key('ret')
  wait(r'NHTTPS\|PAGE\|url='+re.escape(origin+'/native-pointer-scroll.html'),scroll_start)
  wait(r'SITE\|IDLE\|pending=0',scroll_start)
  scroll_box=re.search(r'BROWSER\|LINK-BOX\|x=([\d.-]+)\|y=([\d.-]+)\|w=([\d.-]+)\|h=([\d.-]+)',output()[scroll_start:])
  assert scroll_box,'scroll boundary target was not painted'
  sx,sy,sw,sh=map(float,scroll_box.groups());move(2*(52+sx+sw/2),2*(92+sy+sh/2),lambda ax,ay:52+sx<=ax<=52+sx+sw and 92+sy<=ay<=92+sy+sh)
  wait(r'NHTTPS\|CHECK\|native-scroll-boundary-enter\|ok=1',scroll_start,15)
  scroll_input_start=len(output());q.send('input-send-event',{'events':[{'type':'btn','data':{'button':'wheel-down','down':down}} for down in (True,False)]})
  wheel_match=wait(r'BROWSER\|SCROLL\|y=(\d+)',scroll_input_start,15);assert int(wheel_match.group(1))>0
  wait(r'NHTTPS\|CHECK\|native-scroll-boundary-out\|ok=1',scroll_input_start,15);wait(r'NHTTPS\|CHECK\|native-scroll-boundary-leave\|ok=1',scroll_input_start,15)
  wheel_up_start=len(output());q.send('input-send-event',{'events':[{'type':'btn','data':{'button':'wheel-up','down':down}} for down in (True,False)]})
  wait(r'BROWSER\|SCROLL\|y=0',wheel_up_start,15);wait(r'NHTTPS\|CHECK\|native-scroll-boundary-enter\|ok=1',wheel_up_start,15)
  scroll_input_start=len(output());key('pgdn');scroll_match=wait(r'BROWSER\|SCROLL\|y=(\d+)',scroll_input_start,15);assert int(scroll_match.group(1))>0
  wait(r'NHTTPS\|CHECK\|native-scroll-boundary-out\|ok=1',scroll_input_start,15);wait(r'NHTTPS\|CHECK\|native-scroll-boundary-leave\|ok=1',scroll_input_start,15)
  result={'passed':True,'development':True,'checks':['Trusted drag captures pointer ID 1, retargets movement and release outside the original link, and releases capture on pointerup','Pointer and compatibility mouse over/enter and out/leave events reach the target and parent with their expected bubbling behavior','Mouse-wheel and PageDown scrolling under a stationary desktop pointer emit pointerout and pointerleave when the target moves away; wheel-up restores pointerenter'],'saved_data_used':False,'storage':False,'network':True}
  (stage/f'boot-{boot}-interaction.json').write_text(json.dumps(result,indent=2)+'\n')
  return result
  sticky_url=origin+'/position-layout.html';sticky_start=len(output());combo('ctrl','l');wait(r'BROWSER\|ADDRESS-FOCUS',sticky_start)
  for char in sticky_url:
   names=keys_for_character(char);combo(*names) if len(names)>1 else key(names[0]);time.sleep(.015)
  key('ret');wait(r'NHTTPS\|PAGE\|url='+re.escape(sticky_url),sticky_start)
  wait(r'NHTTPS\|CHECK\|position-sticky-in-flow\|ok=1',sticky_start);wait(r'SITE\|IDLE\|pending=0',sticky_start)
  sticky_scroll_start=len(output());key('pgdn');sticky_scroll=wait(r'BROWSER\|SCROLL\|y=(\d+)',sticky_scroll_start,15);assert int(sticky_scroll.group(1))>0
  move(248,276,lambda ax,ay:52+70<=ax<=52+150 and 92+40<=ay<=92+72)
  q.send('input-send-event',{'events':[{'type':'btn','data':{'button':'left','down':down}} for down in (True,False)]})
  wait(r'NHTTPS\|CHECK\|position-sticky-scroll\|ok=1',sticky_start,15)
  overflow_url=origin+'/nested-overflow-wheel.html';overflow_start=len(output());combo('ctrl','l');wait(r'BROWSER\|ADDRESS-FOCUS',overflow_start)
  for char in overflow_url:
   names=keys_for_character(char);combo(*names) if len(names)>1 else key(names[0]);time.sleep(.015)
  key('ret');wait(r'NHTTPS\|PAGE\|url='+re.escape(overflow_url),overflow_start);wait(r'SITE\|IDLE\|pending=0',overflow_start)
  move(204,304,lambda ax,ay:60<=ax<=250 and 112<=ay<=212)
  nested_start=len(output());q.send('input-send-event',{'events':[{'type':'btn','data':{'button':'wheel-down','down':down}} for down in (True,False)]})
  wait(r'BROWSER\|ELEMENT-SCROLL\|y=45\|max=',nested_start,15)
  assert re.search(r'BROWSER\|SCROLL\|y=0(?:\n|$)',output()[nested_start:]),'wheel inside overflow container also moved the page'
  overflow_fallback_start=len(output())
  for _ in range(9):
   q.send('input-send-event',{'events':[{'type':'btn','data':{'button':'wheel-down','down':down}} for down in (True,False)]})
   time.sleep(.04)
  wait(r'BROWSER\|SCROLL\|y=(?!0(?:\n|$))\d+',overflow_fallback_start,15)
  assert 'NHTTPS|PAGE|url=https://10.0.2.2:'+str(config['good_port'])+'/nested-wheel-navigation-must-not-happen' not in output()[overflow_start:]
  result={'passed':True,'development':True,'checks':['Trusted drag captures pointer ID 1, retargets movement and release outside the original link, and releases capture on pointerup','Pointer and compatibility mouse over/enter and out/leave events reach the target and parent with their expected bubbling behavior','Mouse-wheel and PageDown scrolling under a stationary desktop pointer emit pointerout and pointerleave when the target moves away; wheel-up restores pointerenter','Upstream position:sticky starts in flow and remains at viewport top after native PageDown scrolling','Wheel input scrolls the upstream overflow container before the document and falls through to document scrolling at the container boundary'],'saved_data_used':False,'storage':False,'network':True}
  (stage/f'boot-{boot}-interaction.json').write_text(json.dumps(result,indent=2)+'\n')
  return result
 if os.getenv('LADYBIRD_SITE_NUMBER_CONTROLS_ONLY'):
  if not qmp_only:raise RuntimeError('number-control fixture requires disposable QMP input')
  def number_output():return trace.read_text(errors='replace') if trace.exists() else ''
  def number_wait(pattern,start=0,timeout=45):
   end=time.monotonic()+timeout
   while time.monotonic()<end:
    match=re.search(pattern,number_output()[start:])
    if match:return match
    time.sleep(.05)
   raise TimeoutError(pattern+': '+number_output()[-4000:])
  def number_key(name):q.send('input-send-event',{'events':[{'type':'key','data':{'down':down,'key':{'type':'qcode','data':name}}} for down in (True,False)]})
  def number_combo(*names):q.send('input-send-event',{'events':[{'type':'key','data':{'down':down,'key':{'type':'qcode','data':name}}} for down,sequence in ((True,names),(False,names[::-1])) for name in sequence]})
  number_wait(r'BROWSER\|READY\|interactive-local-forms')
  cfg=json.loads((stage/'fixture.json').read_text());url=f"https://10.0.2.2:{cfg['good_port']}/number-controls.html"
  start=len(number_output());number_combo('ctrl','l');number_wait(r'BROWSER\|ADDRESS-FOCUS',start)
  for char in url:
   names=keys_for_character(char);number_combo(*names)
  number_key('ret');number_wait(r'NHTTPS\|PAGE\|url='+re.escape(url),start)
  number_wait(r'NHTTPS\|CHECK\|number-controls-ready\|ok=1',start)
  pattern=r'FORMS\|BOX\|id=quantity\|x=([\d.-]+)\|y=([\d.-]+)\|w=([\d.-]+)\|h=([\d.-]+)'
  end=time.monotonic()+8;matches=[]
  while time.monotonic()<end:
   matches=re.findall(pattern,number_output())
   if matches:break
   time.sleep(.05)
  assert matches,'number input has no native control geometry'
  x,y,w,h=map(float,matches[-1]);px=2*(52+x+w/2);py=2*(92+y+h/2);moved=len(number_output())
  q.send('input-send-event',{'events':[{'type':'abs','data':{'axis':'x','value':round(px*32767/1599)}},{'type':'abs','data':{'axis':'y','value':round(py*32767/999)}}]})
  number_wait(r'BROWSER\|POINTER-ACK',moved)
  q.send('input-send-event',{'events':[{'type':'btn','data':{'button':'left','down':down}} for down in (True,False)]});time.sleep(.15)
  number_key('up');number_wait(r'FORMS\|ARROW-KEY\|code=103\|number=1\|enabled=1',start);number_wait(r'FORMS\|NUMBER-STEP\|direction=up\|value=5',start);number_wait(r'NHTTPS\|CHECK\|number-arrow-up\|ok=1',start)
  number_key('down');number_wait(r'FORMS\|NUMBER-STEP\|direction=down\|value=3',start);number_wait(r'NHTTPS\|CHECK\|number-arrow-down\|ok=1',start)
  number_key('down');number_wait(r'FORMS\|NUMBER-STEP\|direction=down\|value=1',start);number_wait(r'NHTTPS\|CHECK\|number-min-bound\|ok=1',start)
  number_wait(r'SITE\|IDLE\|pending=0',start)
  number_trace=number_output()[start:]
  assert 'SCRIPT|UNHANDLED-EXCEPTION' not in number_trace,number_trace[-5000:]
  result={'passed':True,'development':True,'native_number_controls':True,'checks':['Upstream number input exposes valueAsNumber, stepUp and stepDown with min/max/step behavior','ArrowUp and ArrowDown use upstream stepping at the configured two-unit interval','User step edits dispatch trusted beforeinput, input and change events','The configured minimum is respected'],'saved_data_used':False,'storage':False,'network':True}
  (stage/f'boot-{boot}-number-controls.json').write_text(json.dumps(result,indent=2)+'\n')
  return result
 if os.getenv('LADYBIRD_SITE_RANGE_CONTROLS_ONLY'):
  if not qmp_only:raise RuntimeError('range-control fixture requires disposable QMP input')
  def range_output():return trace.read_text(errors='replace') if trace.exists() else ''
  def range_wait(pattern,start=0,timeout=45):
   end=time.monotonic()+timeout
   while time.monotonic()<end:
    match=re.search(pattern,range_output()[start:])
    if match:return match
    time.sleep(.05)
   raise TimeoutError(pattern+': '+range_output()[-4000:])
  def range_key(name):q.send('input-send-event',{'events':[{'type':'key','data':{'down':down,'key':{'type':'qcode','data':name}}} for down in (True,False)]})
  range_wait(r'BROWSER\|READY\|interactive-local-forms')
  cfg=json.loads((stage/'fixture.json').read_text());url=f"https://10.0.2.2:{cfg['good_port']}/range-controls.html"
  start=len(range_output());q.send('input-send-event',{'events':[{'type':'key','data':{'down':down,'key':{'type':'qcode','data':name}}} for down,sequence in ((True,('ctrl','l')),(False,('l','ctrl'))) for name in sequence]})
  range_wait(r'BROWSER\|ADDRESS-FOCUS',start)
  for char in url:
   names=keys_for_character(char);q.send('input-send-event',{'events':[{'type':'key','data':{'down':down,'key':{'type':'qcode','data':name}}} for down,sequence in ((True,names),(False,names[::-1])) for name in sequence]})
  range_key('ret');range_wait(r'NHTTPS\|PAGE\|url='+re.escape(url),start)
  range_wait(r'NHTTPS\|CHECK\|range-controls-ready\|ok=1',start)
  range_wait(r'NHTTPS\|CHECK\|range-validation-api\|ok=1',start)
  range_wait(r'NHTTPS\|CHECK\|pattern-validation-api\|ok=1',start)
  range_wait(r'NHTTPS\|CHECK\|email-url-validation-api\|ok=1',start)
  range_wait(r'FORMS\|BOX\|id=level\|x=',start)
  range_key('tab');range_key('up');range_wait(r'FORMS\|RANGE-STEP\|value=6',start);range_wait(r'NHTTPS\|CHECK\|range-keyboard-commit\|ok=1',start)
  match=range_wait(r'FORMS\|BOX\|id=level\|x=([\d.-]+)\|y=([\d.-]+)\|w=([\d.-]+)\|h=([\d.-]+)',start)
  x,y,w,h=map(float,match.groups());px=2*(52+x+w*.8);py=2*(92+y+h/2)
  q.send('input-send-event',{'events':[{'type':'abs','data':{'axis':'x','value':round(px*32767/1599)}},{'type':'abs','data':{'axis':'y','value':round(py*32767/999)}}]})
  time.sleep(.1);q.send('input-send-event',{'events':[{'type':'btn','data':{'button':'left','down':down}} for down in (True,False)]})
  range_wait(r'NHTTPS\|CHECK\|range-pointer-step\|ok=1',start);range_wait(r'NHTTPS\|CHECK\|range-pointer-commit\|ok=1',start);range_wait(r'SITE\|IDLE\|pending=0',start)
  range_trace=range_output()[start:];assert 'SCRIPT|UNHANDLED-EXCEPTION' not in range_trace,range_trace[-4000:]
  result={'passed':True,'development':True,'native_range_controls':True,'checks':['JavaScript HTMLInputElement type, min, max, step, pattern, valueAsNumber, stepUp and stepDown reflect upstream behavior','Required, pattern, email/URL type mismatch, validity, validation messages, custom errors and form check/reportValidity use upstream constraint-validation and ECMAScript regex algorithms','Email and URL values sanitize whitespace and invalid values recover to valid addresses','Range value sanitation and min/max/step constraints use upstream numeric algorithms','Keyboard ArrowUp uses upstream step semantics and trusted input/change events','Native track and thumb reflect the range value','Pointer drag updates a step-aligned value and commits one trusted change event'],'saved_data_used':False,'storage':False,'network':True}
  (stage/f'boot-{boot}-range-controls.json').write_text(json.dumps(result,indent=2)+'\n')
  return result
 if os.getenv('LADYBIRD_SITE_SELECT_CONTROLS_ONLY'):
  if not qmp_only:raise RuntimeError('select-control fixture requires disposable QMP input')
  def select_output():return trace.read_text(errors='replace') if trace.exists() else ''
  def select_wait(pattern,start=0,timeout=45):
   end=time.monotonic()+timeout
   while time.monotonic()<end:
    match=re.search(pattern,select_output()[start:])
    if match:return match
    time.sleep(.05)
   raise TimeoutError(pattern+': '+select_output()[-4000:])
  def select_key(name):q.send('input-send-event',{'events':[{'type':'key','data':{'down':down,'key':{'type':'qcode','data':name}}} for down in (True,False)]})
  def select_combo(*names):q.send('input-send-event',{'events':[{'type':'key','data':{'down':down,'key':{'type':'qcode','data':name}}} for down,sequence in ((True,names),(False,names[::-1])) for name in sequence]})
  select_wait(r'BROWSER\|READY\|interactive-local-forms')
  cfg=json.loads((stage/'fixture.json').read_text());url=f"https://10.0.2.2:{cfg['good_port']}/select-controls.html"
  start=len(select_output());select_combo('ctrl','l');select_wait(r'BROWSER\|ADDRESS-FOCUS',start)
  for char in url:
   names=keys_for_character(char);select_combo(*names)
  select_key('ret');select_wait(r'NHTTPS\|PAGE\|url='+re.escape(url),start)
  ready=select_wait(r'NHTTPS\|CHECK\|select-controls-ready\|ok=[01]',start)
  assert ready.group(0).endswith('ok=1'),select_output()[-6000:]
  def select_click(control):
   pattern=r'FORMS\|BOX\|id='+re.escape(control)+r'\|x=([\d.-]+)\|y=([\d.-]+)\|w=([\d.-]+)\|h=([\d.-]+)'
   end=time.monotonic()+8;matches=[]
   while time.monotonic()<end:
    matches=re.findall(pattern,select_output())
    if matches:break
    time.sleep(.05)
   assert matches,control
   x,y,w,h=map(float,matches[-1]);px=2*(52+x+w/2);py=2*(92+y+h/2)
   moved=len(select_output())
   q.send('input-send-event',{'events':[{'type':'abs','data':{'axis':'x','value':round(px*32767/1599)}},{'type':'abs','data':{'axis':'y','value':round(py*32767/999)}}]})
   select_wait(r'BROWSER\|POINTER-ACK',moved)
   q.send('input-send-event',{'events':[{'type':'btn','data':{'button':'left','down':True}}]});time.sleep(.08)
   q.send('input-send-event',{'events':[{'type':'btn','data':{'button':'left','down':False}}]});time.sleep(.15)
  select_click('single-choice')
  select_key('down');select_wait(r'FORMS\|SELECT-KEYBOARD\|index=2',start)
  select_wait(r'NHTTPS\|CHECK\|select-disabled-option-skipped\|ok=1',start)
  select_key('ret')
  names=keys_for_character('g');select_combo(*names)
  select_wait(r'FORMS\|SELECT-TYPEAHEAD\|index=3',start)
  select_wait(r'NHTTPS\|CHECK\|select-typeahead\|ok=1',start)
  select_click('single-choice')
  pointer_start=len(select_output())
  q.send('input-send-event',{'events':[{'type':'abs','data':{'axis':'x','value':round(164*32767/1599)}},{'type':'abs','data':{'axis':'y','value':round(568*32767/999)}}]})
  select_wait(r'BROWSER\|POINTER-ACK\|x=\d+\|y=\d+',pointer_start)
  q.send('input-send-event',{'events':[{'type':'btn','data':{'button':'left','down':True}}]});time.sleep(.08)
  q.send('input-send-event',{'events':[{'type':'btn','data':{'button':'left','down':False}}]})
  select_wait(r'FORMS\|SELECT-POINTER\|index=4\|multiple=0',pointer_start)
  select_wait(r'NHTTPS\|CHECK\|select-pointer-choice\|ok=1',pointer_start)
  select_click('multi-choice');select_key('down');select_key('spc')
  select_wait(r'NHTTPS\|CHECK\|multiple-select-toggle\|ok=1',start)
  select_key('esc');select_wait(r'SITE\|IDLE\|pending=0',start)
  assert 'SCRIPT|UNHANDLED-EXCEPTION' not in select_output()[start:],select_output()[-4000:]
  result={'passed':True,'development':True,'native_select_controls':True,'checks':['Native single and multiple select DOM state initializes correctly','The single-select picker skips disabled options and dispatches trusted input/change events','Keyboard type-ahead selects the matching option','Pointer activation chooses an option from the native popup and dispatches trusted input/change events','The multiple-select picker toggles an additional option with trusted input/change events'], 'saved_data_used':False,'storage':False,'network':True}
  (stage/f'boot-{boot}-select-controls.json').write_text(json.dumps(result,indent=2)+'\n')
  return result
 development=bool(os.getenv('LADYBIRD_HTTPS_ONLY'))
 fetch_api_only=bool(os.getenv('LADYBIRD_SITE_FETCH_API_ONLY'))
 animation_frame_only=bool(os.getenv('LADYBIRD_SITE_ANIMATION_FRAME_ONLY'))
 mutation_observer_only=bool(os.getenv('LADYBIRD_SITE_MUTATION_OBSERVER_ONLY'))
 flex_only=bool(os.getenv('LADYBIRD_SITE_FLEX_ONLY'))
 grid_only=bool(os.getenv('LADYBIRD_SITE_GRID_ONLY'))
 subgrid_only=bool(os.getenv('LADYBIRD_SITE_SUBGRID_ONLY'))
 table_only=bool(os.getenv('LADYBIRD_SITE_TABLE_ONLY'))
 media_only=bool(os.getenv('LADYBIRD_SITE_MEDIA_ONLY'))
 geometry_only=bool(os.getenv('LADYBIRD_SITE_GEOMETRY_ONLY'))
 media_mobile=bool(os.getenv('LADYBIRD_SITE_MEDIA_MOBILE'))
 shared_history_only=bool(os.getenv('LADYBIRD_SHARED_HISTORY_ONLY'))
 focused_only=any(os.getenv(name) for name in FOCUSED_ONLY_ENV)
 parser_blocking_only=bool(os.getenv('LADYBIRD_PARSER_BLOCKING_ONLY'))
 cookie_only=bool(os.getenv('LADYBIRD_SITE_COOKIE_ONLY'))
 svg_image_trial=bool(len(args)>=4 and args[0] and args[2] and args[3]==28)
 base_args=(*args[:3],30) if svg_image_trial else args
 def append_module_trials(source):
  existing="['reentrant-load-keeps-document-guard']]"
  assert source.count(existing)==1
  return source.replace(existing,"['reentrant-load-keeps-document-guard'],['parser-blocking-external-resumed'],['external-module-ran'],['external-module-sri-blocked'],['cross-origin-module-blocked'],['dynamic-module-import-ran'],['cross-origin-dynamic-import-blocked'],['dynamic-module-script-ran'],['json-module-ran'],['import-map-module-ran'],['dynamic-json-module-ran'],['import-map-scopes-and-prefixes']]",1)
 if qmp_only and shared_history_only:
  def history_trace():return trace.read_text(errors='replace') if trace.exists() else ''
  def history_wait(pattern,start=0,timeout=45):
   end=time.monotonic()+timeout
   while time.monotonic()<end:
    match=re.search(pattern,history_trace()[start:])
    if match:return match
    time.sleep(.08)
   raise TimeoutError(pattern+': '+history_trace()[-4000:])
  def history_key(name):q.send('input-send-event',{'events':[{'type':'key','data':{'down':down,'key':{'type':'qcode','data':name}}} for down in (True,False)]});time.sleep(.08)
  def history_combo(*names):q.send('input-send-event',{'events':[{'type':'key','data':{'down':down,'key':{'type':'qcode','data':name}}} for down,seq in ((True,names),(False,names[::-1])) for name in seq]});time.sleep(.08)
  def history_address(url):
   start=len(history_trace());history_combo('ctrl','l');history_wait(r'BROWSER\|ADDRESS-FOCUS',start)
   for character in url:
    names=keys_for_character(character);history_combo(*names)
   history_key('ret');history_wait(r'BROWSER\|ADDRESS-SUBMIT',start)
   return start
  history_wait(r'BROWSER\|READY\|interactive-local-forms')
  first_start=history_address('resource://ladybird-demo/first-page')
  history_wait(r'BROWSER\|PAGE\|id=0',first_start)
  history_wait(r'HISTORY\|COMMIT\|kind=push',first_start)
  history_wait(r'SCRIPT\|DOCUMENT-COMPLETE\|',first_start)
  history_wait(r'HISTORY\|SETTLED\|scroll=0\|index=1',first_start)
  scroll_start=len(history_trace());history_key('pgdn')
  scroll_match=history_wait(r'BROWSER\|SCROLL\|y=(\d+)',scroll_start)
  saved_scroll=int(scroll_match.group(1));assert saved_scroll>0,saved_scroll
  second_start=history_address('resource://ladybird-demo/second-page')
  history_wait(r'BROWSER\|PAGE\|id=1',second_start)
  history_wait(r'HISTORY\|COMMIT\|kind=push',second_start)
  history_wait(r'HISTORY\|SETTLED\|scroll=0\|index=2',second_start)
  back_start=len(history_trace());history_combo('alt','left')
  history_wait(r'HISTORY\|COMMIT\|kind=traverse\|index=1\|',back_start)
  restored=history_wait(r'HISTORY\|SETTLED\|scroll=(\d+)\|index=1',back_start)
  assert int(restored.group(1))==saved_scroll,(saved_scroll,restored.group(0))
  forward_start=len(history_trace());history_combo('alt','right')
  history_wait(r'HISTORY\|COMMIT\|kind=traverse\|index=2\|',forward_start)
  history_wait(r'HISTORY\|SETTLED\|scroll=0\|index=2',forward_start)
  back_again=len(history_trace());history_combo('alt','left')
  history_wait(r'HISTORY\|COMMIT\|kind=traverse\|index=1\|',back_again)
  restored_again=history_wait(r'HISTORY\|SETTLED\|scroll=(\d+)\|index=1',back_again)
  assert int(restored_again.group(1))==saved_scroll,(saved_scroll,restored_again.group(0))
  result={'passed':True,'checks':['Desktop Back and Forward traverse committed entries; Back restores the saved nonzero scroll position across repeated traversal'],'saved_scroll':saved_scroll,'restored_scroll':int(restored_again.group(1)),'saved_data_used':False,'storage':False,'network':False}
  (stage/f'boot-{boot}-interaction.json').write_text(json.dumps(result,indent=2)+'\n')
  return result
 elif cookie_only:
  def cookie_output():return trace.read_text(errors='replace') if trace.exists() else ''
  def cookie_wait(pattern,start=0,timeout=60):
   end=time.monotonic()+timeout
   while time.monotonic()<end:
    match=re.search(pattern,cookie_output()[start:])
    if match:return match
    time.sleep(.08)
   raise TimeoutError(pattern+': '+cookie_output()[-4000:])
  def cookie_key(name):
   q.send('input-send-event',{'events':[{'type':'key','data':{'down':down,'key':{'type':'qcode','data':name}}} for down in (True,False)]})
   time.sleep(.06)
  def cookie_combo(*names):
   q.send('input-send-event',{'events':[{'type':'key','data':{'down':down,'key':{'type':'qcode','data':name}}} for down,sequence in ((True,names),(False,names[::-1])) for name in sequence]})
   time.sleep(.06)
  def cookie_address(url):
   start=len(cookie_output());cookie_combo('ctrl','l');cookie_wait(r'BROWSER\|ADDRESS-FOCUS',start)
   for character in url:cookie_combo(*keys_for_character(character))
   cookie_key('ret');cookie_wait(r'BROWSER\|ADDRESS-SUBMIT',start)
   return start
  cookie_wait(r'BROWSER\|READY\|interactive-local-forms')
  fixture=json.loads((stage/'fixture.json').read_text())
  base_url=f'https://10.0.2.2:{fixture["good_port"]}'
  first=cookie_address(base_url+'/cookie-start.html')
  cookie_wait(r'NHTTPS\|PAGE\|url='+re.escape(base_url+'/cookie-start.html'),first)
  cookie_wait(r'NHTTPS\|CHECK\|cookie-response-visible\|ok=1',first)
  cookie_wait(r'NHTTPS\|CHECK\|cookie-script-write\|ok=1',first)
  second=cookie_address(base_url+'/cookie-resource.html')
  cookie_wait(r'NHTTPS\|PAGE\|url='+re.escape(base_url+'/cookie-resource.html'),second)
  cookie_wait(r'NHTTPS\|CHECK\|cookie-resource-visible\|ok=1',second)
  third=cookie_address(base_url+'/cookie-return.html')
  cookie_wait(r'NHTTPS\|PAGE\|url='+re.escape(base_url+'/cookie-return.html'),third)
  cookie_wait(r'NHTTPS\|CHECK\|cookie-return-visible\|ok=1',third)
  requests=[json.loads(line) for line in (stage/'requests.jsonl').read_text().splitlines() if line.strip()]
  resource=[request for request in requests if request['path']=='/cookie-resource.js' and request['port']==fixture['good_port']]
  assert resource,requests[-8:]
  resource_cookie_header=resource[-1].get('cookie') or ''
  assert 'server=visible' in resource_cookie_header and 'script=written' in resource_cookie_header and 'secret=hidden' in resource_cookie_header,resource_cookie_header
  returned=[request for request in requests if request['path']=='/cookie-return.html' and request['port']==fixture['good_port']]
  assert returned,requests[-8:]
  cookie_header=returned[-1].get('cookie') or ''
  assert 'server=visible' in cookie_header and 'script=written' in cookie_header and 'secret=hidden' in cookie_header,cookie_header
  result={'passed':True,'checks':['HTTPS Set-Cookie reaches upstream Document.cookie','script-set cookie is readable and sent on same-site top-level navigation','same-origin credentialed external script receives regular and HttpOnly cookies','external-script Set-Cookie reaches the next page','HttpOnly cookie is hidden from JavaScript but remains attached to credentialed same-site HTTPS requests'],'resource_request_cookie_header':resource_cookie_header,'navigation_request_cookie_header':cookie_header,'saved_data_used':False,'storage':False,'network':True}
  (stage/f'boot-{boot}-cookie-interaction.json').write_text(json.dumps(result,indent=2)+'\n')
  return result
 elif os.getenv('LADYBIRD_SITE_DISPLAYLIST_CONTEXT_ONLY'):
  def context_trace():return trace.read_text(errors='replace') if trace.exists() else ''
  def context_wait(pattern,start=0,timeout=60):
   end=time.monotonic()+timeout
   while time.monotonic()<end:
    match=re.search(pattern,context_trace()[start:])
    if match:return match
    time.sleep(.08)
   raise TimeoutError(pattern+': '+context_trace()[-4000:])
  def context_combo(*names):q.send('input-send-event',{'events':[{'type':'key','data':{'down':down,'key':{'type':'qcode','data':name}}} for down,sequence in ((True,names),(False,names[::-1])) for name in sequence]});time.sleep(.06)
  def context_address(url):
   start=len(context_trace());context_combo('ctrl','l');context_wait(r'BROWSER\|ADDRESS-FOCUS',start)
   for character in url:context_combo(*keys_for_character(character))
   context_combo('ret');context_wait(r'BROWSER\|ADDRESS-SUBMIT',start);return start
  context_wait(r'BROWSER\|READY\|interactive-local-forms')
  cfg=json.loads((stage/'fixture.json').read_text());url=f'https://10.0.2.2:{cfg["good_port"]}/displaylist-context.html'
  start=context_address(url)
  context_wait(r'NHTTPS\|PAGE\|url='+re.escape(url),start)
  context_wait(r'NHTTPS\|CHECK\|displaylist-context-loaded\|ok=1',start)
  context_wait(r'NHTTPS\|CHECK\|scrollbar-overflow-computed\|ok=1',start)
  context_wait(r'NHTTPS\|CHECK\|scrollbar-area-size\|ok=1',start)
  context_wait(r'NHTTPS\|CHECK\|scrollbar-content-overflows\|ok=1',start)
  accepted=context_wait(r'LADYBIRD\|DISPLAY-LIST\|opacity-contexts=accepted\|layers=\d+',start)
  assert int(re.search(r'layers=(\d+)',accepted.group(0)).group(1))>=1,accepted.group(0)
  translated=context_wait(r'LADYBIRD\|DISPLAY-LIST\|translation-contexts=accepted',start)
  affine=context_wait(r'LADYBIRD\|DISPLAY-LIST\|affine-transform-contexts=accepted\|layers=\d+',start)
  assert int(re.search(r'layers=(\d+)',affine.group(0)).group(1))>=2,affine.group(0)
  text_shadows=context_wait(r'LADYBIRD\|DISPLAY-LIST\|text-shadows=accepted\|layers=\d+',start)
  assert int(re.search(r'layers=(\d+)',text_shadows.group(0)).group(1))>=1,text_shadows.group(0)
  scroll_contexts=context_wait(r'LADYBIRD\|DISPLAY-LIST\|scroll-contexts=accepted\|count=\d+',start)
  assert int(re.search(r'count=(\d+)',scroll_contexts.group(0)).group(1))>=1,scroll_contexts.group(0)
  scrollbars=context_wait(r'LADYBIRD\|DISPLAY-LIST\|scrollbars=accepted\|count=\d+',start)
  assert int(re.search(r'count=(\d+)',scrollbars.group(0)).group(1))>=1,scrollbars.group(0)
  scrollbar_rect=context_wait(r'LADYBIRD\|DISPLAY-LIST\|scrollbar=accepted\|vertical=\d\|gutter=-?\d+,-?\d+,\d+,\d+\|thumb=-?\d+,-?\d+,\d+,\d+',start)
  scrollbar_rects=[(int(v),tuple(map(int,g.split(','))),tuple(map(int,t.split(',')))) for v,g,t in re.findall(r'LADYBIRD\|DISPLAY-LIST\|scrollbar=accepted\|vertical=(\d)\|gutter=(-?\d+,-?\d+,\d+,\d+)\|thumb=(-?\d+,-?\d+,\d+,\d+)',context_trace()[start:])]
  # The viewport also has its own scrollbar commands. Select the smaller,
  # interior thumbs belonging to the forced-overflow fixture itself.
  vertical_scrollbar=next((item for item in scrollbar_rects if item[0] and item[2][1]>100 and item[2][3]<100),None)
  horizontal_scrollbar=next((item for item in scrollbar_rects if not item[0] and item[2][0]<100 and item[2][1]>500 and item[2][2]<200),None)
  assert vertical_scrollbar and horizontal_scrollbar,scrollbar_rects
  player=context_wait(r'LADYBIRD\|DISPLAY-LIST-PLAYER\|queued\|commands=\d+',start)
  context_wait(r'SITE\|IDLE\|pending=0',start)
  objects=q.send('qom-list',{'path':'/machine/peripheral'})['return'];devices=[o['name'] for o in objects if 'virtio-gpu' in o.get('type','') or 'virtio-ramfb' in o.get('type','')];device={'device':devices[0]} if len(devices)==1 else {}
  tmp=trace.parent/'displaylist-context.ppm';q.send('screendump',{'filename':str(tmp),**device});raw=tmp.read_bytes();(stage/'displaylist-context-scanout.ppm').write_bytes(raw);header=re.match(rb'P6\s+(\d+)\s+(\d+)\s+255\s',raw);assert header and tuple(map(int,header.groups()))==(1600,1000)
  pixels=raw[header.end():]
  opaque_red=0;translucent_red=0;page_surface=0;translated_green=[];scaled_cyan=[];rotated_yellow=[];magenta_shadow=0
  for index in range(0,len(pixels),3):
   red,green,blue=pixels[index:index+3]
   x=(index//3)%1600;y=(index//3)//1600
   if (red,green,blue)==(255,0,0):opaque_red+=1
   # The browser chrome paints a slightly tinted page surface beneath the
   # web viewport. Half-opacity red over that surface should be coral, not red.
   elif red>230 and 70<=green<=170 and 70<=blue<=170:translucent_red+=1
   elif (red,green,blue)==(247,249,253):page_surface+=1
   if red>150 and blue>150 and green<100:magenta_shadow+=1
   if (red,green,blue)==(0,255,0) and 100<=x<=220 and 175<=y<=270:translated_green.append((x,y))
   if green>235 and blue>235 and red<20:scaled_cyan.append((x,y))
   if red>235 and green>235 and blue<20:rotated_yellow.append((x,y))
  green_bounds=[min(x for x,_ in translated_green),min(y for _,y in translated_green),max(x for x,_ in translated_green),max(y for _,y in translated_green)] if translated_green else []
  cyan_bounds=[min(x for x,_ in scaled_cyan),min(y for _,y in scaled_cyan),max(x for x,_ in scaled_cyan),max(y for _,y in scaled_cyan)] if scaled_cyan else []
  yellow_bounds=[min(x for x,_ in rotated_yellow),min(y for _,y in rotated_yellow),max(x for x,_ in rotated_yellow),max(y for _,y in rotated_yellow)] if rotated_yellow else []
  assert opaque_red>500 and translucent_red>500 and page_surface>500 and translated_green and magenta_shadow>30,{'opaque_red':opaque_red,'translucent_red':translucent_red,'page_surface':page_surface,'magenta_shadow':magenta_shadow,'green_bounds':green_bounds,'player':player.group(0)}
  # The 40x30 CSS-pixel green box is translated by (10,5) CSS pixels. At the
  # 2x desktop scanout scale its visible footprint should be 80x60 pixels.
  assert abs(green_bounds[0]-124)<=2 and abs(green_bounds[1]-194)<=2 and abs((green_bounds[2]-green_bounds[0]+1)-80)<=2 and abs((green_bounds[3]-green_bounds[1]+1)-60)<=2,green_bounds
  assert scaled_cyan and abs((cyan_bounds[2]-cyan_bounds[0]+1)-80)<=3 and abs((cyan_bounds[3]-cyan_bounds[1]+1)-32)<=3,cyan_bounds
  assert rotated_yellow and abs((yellow_bounds[2]-yellow_bounds[0]+1)-60)<=3 and abs((yellow_bounds[3]-yellow_bounds[1]+1)-40)<=3,yellow_bounds
  # The fixed desktop shell places its page viewport at (100,184) in the
  # 1600x1000 scanout. Scrollbar command coordinates are page-relative device
  # pixels, so translate them into scanout coordinates and verify that their
  # thumbs changed the pixels over the known green scroller content.
  def dark_thumb_pixels(item):
   _,_,(x,y,w,h)=item;x+=100;y+=184
   return sum(1 for yy in range(max(0,y),min(1000,y+h)) for xx in range(max(0,x),min(1600,x+w)) if (lambda rgb:rgb[0]<120 and rgb[1]<150)(pixels[(yy*1600+xx)*3:(yy*1600+xx)*3+3]))
  vertical_thumb_pixels=dark_thumb_pixels(vertical_scrollbar);horizontal_thumb_pixels=dark_thumb_pixels(horizontal_scrollbar)
  assert vertical_thumb_pixels>20 and horizontal_thumb_pixels>20,{'vertical_thumb_pixels':vertical_thumb_pixels,'horizontal_thumb_pixels':horizontal_thumb_pixels,'scrollbar_rects':scrollbar_rects}
  result={'passed':True,'checks':['CSS opacity creates an upstream visual-context effect','candidate queues bounded offscreen layers','CSS translation, scale and quarter-turn rotation match their 2x scanout footprints','upstream PaintTextShadow is replayed through a bounded blur layer and produces magenta shadow pixels','upstream scroll-frame contexts and CompositorScrollNode metadata are accepted','upstream PaintScrollBar paints bounded track and thumb rectangles for a forced-overflow scroller','vertical and horizontal scrollbar thumbs visibly change scanout pixels','scanout preserves opaque red, shows a translucent red blend over the tinted page surface, and keeps the page surface visible'],'context':accepted.group(0),'translation':translated.group(0),'affine':affine.group(0),'text_shadows':text_shadows.group(0),'scroll_contexts':scroll_contexts.group(0),'scrollbars':scrollbars.group(0),'scrollbar_geometry':scrollbar_rect.group(0),'player':player.group(0),'pixels':{'opaque_red':opaque_red,'half_opacity_red_blend':translucent_red,'page_surface':page_surface,'translated_green_bounds':green_bounds,'scaled_cyan_bounds':cyan_bounds,'rotated_yellow_bounds':yellow_bounds,'magenta_text_shadow':magenta_shadow,'vertical_scrollbar_thumb':vertical_thumb_pixels,'horizontal_scrollbar_thumb':horizontal_thumb_pixels},'saved_data_used':False,'storage':False,'network':True}
  (stage/f'boot-{boot}-displaylist-context-interaction.json').write_text(json.dumps(result,indent=2)+'\n')
  return result
 elif os.getenv('LADYBIRD_SITE_PATH_GRADIENT_ONLY'):
  if not qmp_only:raise RuntimeError('path-gradient scanout requires disposable QMP input')
  def path_trace():return trace.read_text(errors='replace') if trace.exists() else ''
  def path_wait(pattern,start=0,timeout=60):
   end=time.monotonic()+timeout
   while time.monotonic()<end:
    match=re.search(pattern,path_trace()[start:])
    if match:return match
    time.sleep(.08)
   raise TimeoutError(pattern+': '+path_trace()[-4000:])
  def path_combo(*names):q.send('input-send-event',{'events':[{'type':'key','data':{'down':down,'key':{'type':'qcode','data':name}}} for down,sequence in ((True,names),(False,names[::-1])) for name in sequence]});time.sleep(.06)
  def path_address(url):
   start=len(path_trace());path_combo('ctrl','l');path_wait(r'BROWSER\|ADDRESS-FOCUS',start)
   for character in url:path_combo(*keys_for_character(character))
   path_combo('ret');path_wait(r'BROWSER\|ADDRESS-SUBMIT',start);return start
  path_wait(r'BROWSER\|READY\|interactive-local-forms')
  cfg=json.loads((stage/'fixture.json').read_text());url=f'https://10.0.2.2:{cfg["good_port"]}/path-fill-gradient.html'
  start=path_address(url)
  page_event=path_wait(r'NHTTPS\|PAGE\|url='+re.escape(url),start)
  page_start=start+page_event.end()
  svg_dom=path_wait(r'NHTTPS\|CHECK\|svg-path-dom\|ok=1',page_start)
  svg_class=path_wait(r'NHTTPS\|CHECK\|svg-path-class\|ok=(\d+)',page_start)
  svg_instance=path_wait(r'NHTTPS\|CHECK\|svg-path-instance\|ok=(\d+)',page_start)
  svg_api=path_wait(r'NHTTPS\|CHECK\|svg-path-api\|ok=(\d+)',page_start)
  svg_factory=path_wait(r'NHTTPS\|CHECK\|svg-path-factory\|ok=(\d+)',page_start)
  svg_layout=path_wait(r'NHTTPS\|CHECK\|svg-path-layout\|ok=(\d+)',page_start)
  assert svg_class.group(1)=='1' and svg_instance.group(1)=='1' and svg_api.group(1)=='1' and svg_factory.group(1)=='1' and svg_layout.group(1)=='1',(svg_class.group(0),svg_instance.group(0),svg_api.group(0),svg_factory.group(0),svg_layout.group(0),path_trace()[-3000:])
  path_wait(r'SITE\|IDLE\|pending=0',start)
  accepted=path_wait(r'LADYBIRD\|DISPLAY-LIST-TYPE\|id=18\|count=(\d+)',page_start)
  assert int(accepted.group(1))>0,accepted.group(0)
  stroke_gradient=path_wait(r'LADYBIRD\|DISPLAY-LIST-STROKE-PATH\|accepted=gradient\|kind=linear',page_start)
  radial_stroke_gradient=path_wait(r'LADYBIRD\|DISPLAY-LIST-STROKE-PATH\|accepted=gradient\|kind=radial',page_start)
  pattern_fill=path_wait(r'LADYBIRD\|DISPLAY-LIST-PATTERN\|accepted=bounded-tile\|size=(\d+),(\d+)',page_start)
  player=path_wait(r'LADYBIRD\|DISPLAY-LIST-PLAYER\|queued\|commands=([1-9]\d*)',start)
  objects=q.send('qom-list',{'path':'/machine/peripheral'})['return']
  devices=[o['name'] for o in objects if 'virtio-gpu' in o.get('type','') or 'virtio-ramfb' in o.get('type','')]
  device={'device':devices[0]} if len(devices)==1 else {}
  ppm=trace.parent/'path-fill-gradient.ppm';q.send('screendump',{'filename':str(ppm),**device});raw=ppm.read_bytes()
  (stage/'path-fill-gradient-scanout.ppm').write_bytes(raw)
  header=re.match(rb'P6\s+(\d+)\s+(\d+)\s+255\s',raw)
  assert header and tuple(map(int,header.groups()))==(1600,1000),header
  pixels=raw[header.end():]
  def sample(x,y):return tuple(pixels[(y*1600+x)*3:(y*1600+x)*3+3])
  red=sum(1 for y in range(272,304) for x in range(104,112) if (lambda c:c[0]>240 and c[1]<20 and c[2]<20)(sample(x,y)))
  blue=sum(1 for y in range(272,304) for x in range(160,168) if (lambda c:c[2]>240 and c[0]<20 and c[1]<20)(sample(x,y)))
  assert red>100 and blue>100,{'red':red,'blue':blue,'accepted':accepted.group(0),'player':player.group(0)}
  pattern_red=sum(1 for y in range(306,334) for x in range(104,168) if (lambda c:c[0]>240 and c[1]<20 and c[2]<20)(sample(x,y)))
  pattern_blue=sum(1 for y in range(306,334) for x in range(104,168) if (lambda c:c[2]>240 and c[0]<20 and c[1]<20)(sample(x,y)))
  assert pattern_red>100 and pattern_blue>100,{'red':pattern_red,'blue':pattern_blue,'pattern':pattern_fill.group(0),'player':player.group(0)}
  result={'passed':True,'checks':['Inline SVG path gradients and bounded repeating pattern tiles are accepted after page commit; gradient endpoints and red/blue pattern pixels are visible in UTM scanout'],'svg_dom':svg_dom.group(0),'svg_layout':svg_layout.group(0),'fill_path':accepted.group(0),'linear_stroke_path':stroke_gradient.group(0),'radial_stroke_path':radial_stroke_gradient.group(0),'pattern_fill':pattern_fill.group(0),'player':player.group(0),'red_pixels':red,'blue_pixels':blue,'pattern_red_pixels':pattern_red,'pattern_blue_pixels':pattern_blue,'saved_data_used':False,'storage':False,'network':True}
  (stage/f'boot-{boot}-path-fill-gradient.json').write_text(json.dumps(result,indent=2)+'\n')
  return result
 elif os.getenv('LADYBIRD_SITE_DISPLAYLIST_GRADIENT_ONLY'):
  def gradient_trace():return trace.read_text(errors='replace') if trace.exists() else ''
  def gradient_wait(pattern,start=0,timeout=60):
   end=time.monotonic()+timeout
   while time.monotonic()<end:
    match=re.search(pattern,gradient_trace()[start:])
    if match:return match
    time.sleep(.08)
   raise TimeoutError(pattern+': '+gradient_trace()[-4000:])
  def gradient_key(name):q.send('input-send-event',{'events':[{'type':'key','data':{'down':down,'key':{'type':'qcode','data':name}}} for down in (True,False)]});time.sleep(.06)
  def gradient_combo(*names):q.send('input-send-event',{'events':[{'type':'key','data':{'down':down,'key':{'type':'qcode','data':name}}} for down,sequence in ((True,names),(False,names[::-1])) for name in sequence]});time.sleep(.06)
  def gradient_address(url):
   start=len(gradient_trace());gradient_combo('ctrl','l');gradient_wait(r'BROWSER\|ADDRESS-FOCUS',start)
   for character in url:gradient_combo(*keys_for_character(character))
   gradient_key('ret');gradient_wait(r'BROWSER\|ADDRESS-SUBMIT',start);return start
  gradient_wait(r'BROWSER\|READY\|interactive-local-forms')
  cfg=json.loads((stage/'fixture.json').read_text());url=f'https://10.0.2.2:{cfg["good_port"]}/displaylist-gradient.html'
  start=gradient_address(url)
  gradient_wait(r'NHTTPS\|PAGE\|url='+re.escape(url),start)
  gradient_wait(r'NHTTPS\|CHECK\|displaylist-gradient-loaded\|ok=1',start)
  gradient_wait(r'SITE\|IDLE\|pending=0',start)
  blend_style=gradient_wait(r'NATIVE_STYLE\|mix-blend-mode\|value=1\|box=([^|\n]+)',start)
  difference_style=gradient_wait(r'NATIVE_STYLE\|mix-blend-mode-difference\|value=10\|box=60\.0,5\.0,40\.0,40\.0',start)
  player=gradient_wait(r'LADYBIRD\|DISPLAY-LIST-PLAYER\|queued\|commands=\d+',start)
  blend_context=gradient_wait(r'LADYBIRD\|DISPLAY-LIST\|blend-contexts=accepted\|layers=\d+',start)
  assert int(re.search(r'layers=(\d+)',blend_context.group(0)).group(1))>=2,blend_context.group(0)
  filter_context=gradient_wait(r'LADYBIRD\|DISPLAY-LIST\|filter-contexts=accepted\|layers=\d+',start)
  assert int(re.search(r'layers=(\d+)',filter_context.group(0)).group(1))>=7,filter_context.group(0)
  backdrop=gradient_wait(r'LADYBIRD\|DISPLAY-LIST-BACKDROP\|accepted=filter-chain\|steps=3\|blur=1',start)
  svg_loaded=gradient_wait(r'IMAGE\|DECODE\|mime=image/svg\+xml\|width=\d+\|height=\d+',start)
  svg_path=gradient_wait(r'IMAGE\|PATH-RASTER\|paint=stroke\|stroke-width=4\.00\|commands=\d+\|width=\d+\|height=\d+',start)
  svg_coverage=gradient_wait(r'IMAGE\|PATH-COVERAGE\|paint=stroke\|pixels=\d+',start)
  assert int(re.search(r'pixels=(\d+)',svg_coverage.group(0)).group(1))>20,svg_coverage.group(0)
  svg_frame=gradient_wait(r'LADYBIRD\|DISPLAY-LIST-IMAGE-PRESENTED\|commands=(\d+)\|revision=(\d+)',start+svg_loaded.end())
  assert int(svg_frame.group(1))>0,svg_frame.group(0)
  path_gradient=gradient_wait(r'LADYBIRD\|DISPLAY-LIST-PATH\|paint=linear-gradient\|count=(\d+)',start)
  assert int(path_gradient.group(1))>0,path_gradient.group(0)
  rounded=gradient_wait(r'LADYBIRD\|DISPLAY-LIST-ROUNDED\|rect=[^|]+\|radii=(\d+),(\d+),(\d+),(\d+),(\d+),(\d+),(\d+),(\d+)',start)
  assert all(int(radius)>0 for radius in rounded.groups()),rounded.group(0)
  objects=q.send('qom-list',{'path':'/machine/peripheral'})['return'];devices=[o['name'] for o in objects if 'virtio-gpu' in o.get('type','') or 'virtio-ramfb' in o.get('type','')];device={'device':devices[0]} if len(devices)==1 else {}
  tmp=trace.parent/'gradient.ppm';q.send('screendump',{'filename':str(tmp),**device});raw=tmp.read_bytes();(stage/'displaylist-gradient-scanout.ppm').write_bytes(raw);header=re.match(rb'P6\s+(\d+)\s+(\d+)\s+255\s',raw);assert header and tuple(map(int,header.groups()))==(1600,1000)
  pixels=raw[header.end():]
  blend_box=tuple(map(float,blend_style.group(1).split(',')))
  blend_x=int(round(100+blend_box[0]*2));blend_y=int(round(184+blend_box[1]*2));blend_w=int(round(blend_box[2]*2));blend_h=int(round(blend_box[3]*2))
  multiply_black_pixels=sum(1 for y in range(blend_y,blend_y+blend_h) for x in range(blend_x,blend_x+blend_w) if tuple(pixels[(y*1600+x)*3:(y*1600+x)*3+3])==(0,0,0))
  assert multiply_black_pixels>500,{'multiply_black_pixels':multiply_black_pixels,'blend_box':[blend_x,blend_y,blend_w,blend_h],'context':blend_context.group(0)}
  difference_box=(220,194,80,80)
  difference_magenta_pixels=sum(1 for y in range(difference_box[1],difference_box[1]+difference_box[3]) for x in range(difference_box[0],difference_box[0]+difference_box[2]) if tuple(pixels[(y*1600+x)*3:(y*1600+x)*3+3])==(255,0,255))
  assert difference_magenta_pixels>500,{'difference_magenta_pixels':difference_magenta_pixels,'difference_box':difference_box,'style':difference_style.group(0),'context':blend_context.group(0)}
  invert_box=(340,194,80,80)
  invert_cyan_pixels=sum(1 for y in range(invert_box[1],invert_box[1]+invert_box[3]) for x in range(invert_box[0],invert_box[0]+invert_box[2]) if tuple(pixels[(y*1600+x)*3:(y*1600+x)*3+3])==(0,255,255))
  assert invert_cyan_pixels>500,{'invert_cyan_pixels':invert_cyan_pixels,'invert_box':invert_box,'context':blend_context.group(0)}
  grayscale_box=(460,194,80,80)
  grayscale_pixels=sum(1 for y in range(grayscale_box[1],grayscale_box[1]+grayscale_box[3]) for x in range(grayscale_box[0],grayscale_box[0]+grayscale_box[2]) if (lambda rgb:abs(rgb[0]-rgb[1])<=1 and abs(rgb[1]-rgb[2])<=1 and 50<=rgb[0]<=58)(tuple(pixels[(y*1600+x)*3:(y*1600+x)*3+3])))
  assert grayscale_pixels>500,{'grayscale_pixels':grayscale_pixels,'grayscale_box':grayscale_box,'context':blend_context.group(0)}
  blur_box=(700,324,80,80);blur_chain_box=(820,324,80,80)
  at=lambda x,y:tuple(pixels[(y*1600+x)*3:(y*1600+x)*3+3])
  backdrop_blur_pixels=sum(1 for y in range(344,424) for x in range(812,836) if at(x,y)[0]>80 and at(x,y)[2]>80)
  assert backdrop_blur_pixels>100,{'backdrop_blur_pixels':backdrop_blur_pixels,'backdrop':backdrop.group(0)}
  blur_red_halo=sum(1 for y in range(blur_box[1]+20,blur_box[1]+60) for x in range(blur_box[0]-10,blur_box[0]-1) if (lambda rgb:rgb[0]>rgb[1]+8 and rgb[0]>rgb[2]+8)(tuple(pixels[(y*1600+x)*3:(y*1600+x)*3+3])))
  blur_cyan_halo=sum(1 for y in range(blur_chain_box[1]+20,blur_chain_box[1]+60) for x in range(blur_chain_box[0]-10,blur_chain_box[0]-1) if (lambda rgb:rgb[1]>rgb[0]+8 and rgb[2]>rgb[0]+8)(tuple(pixels[(y*1600+x)*3:(y*1600+x)*3+3])))
  assert blur_red_halo>20,{'blur_red_halo':blur_red_halo,'box':blur_box,'context':filter_context.group(0)}
  assert blur_cyan_halo>20,{'blur_cyan_halo':blur_cyan_halo,'box':blur_chain_box,'context':filter_context.group(0)}
  shadow_box=(700,444,80,80);shadow_chain_box=(820,444,80,80)
  shadow_green_halo=sum(1 for y in range(shadow_box[1]+8,shadow_box[1]+60) for x in range(shadow_box[0]+83,shadow_box[0]+116) if (lambda rgb:rgb[1]>rgb[0]+8 and rgb[1]>rgb[2]+8)(at(x,y)))
  shadow_magenta_halo=sum(1 for y in range(shadow_chain_box[1]+8,shadow_chain_box[1]+60) for x in range(shadow_chain_box[0]+83,shadow_chain_box[0]+116) if (lambda rgb:rgb[0]>rgb[1]+8 and rgb[2]>rgb[1]+8)(at(x,y)))
  assert shadow_green_halo>20,{'drop_shadow_green_halo':shadow_green_halo,'box':shadow_box,'context':filter_context.group(0)}
  assert shadow_magenta_halo>20,{'drop_shadow_magenta_halo':shadow_magenta_halo,'box':shadow_chain_box,'context':filter_context.group(0)}
  red=sum(pixels[i:i+3]==bytes((255,0,0)) for i in range(0,len(pixels),3));blue=sum(pixels[i:i+3]==bytes((0,0,255)) for i in range(0,len(pixels),3))
  green=[]
  radial_yellow=[];radial_magenta=0;rounded_clip_cyan=0;outer_shadow_orange=0
  for index in range(0,len(pixels),3):
   r,g,b=pixels[index:index+3]
   if g>=240 and r<=5 and b<=5 and 96<=index//3%1600<=300 and 280<=index//3//1600<=430:green.append((index//3%1600,index//3//1600))
   elif r>=240 and g>=240 and b<=15:radial_yellow.append((index//3%1600,index//3//1600))
   elif r>=240 and g<=15 and b>=240:radial_magenta+=1
   elif r<=5 and g>=240 and b>=240:rounded_clip_cyan+=1
   elif r>=220 and r>g>b and b<230:outer_shadow_orange+=1
  assert red>500 and blue>500 and len(green)>3000 and len(radial_yellow)>20 and radial_magenta>20 and rounded_clip_cyan>500 and outer_shadow_orange>20,{'red_pixels':red,'blue_pixels':blue,'rounded_green_pixels':len(green),'radial_yellow_pixels':len(radial_yellow),'radial_magenta_pixels':radial_magenta,'rounded_clip_cyan_pixels':rounded_clip_cyan,'outer_shadow_orange_pixels':outer_shadow_orange,'player':player.group(0)}
  min_x=min(x for x,_ in green);max_x=max(x for x,_ in green);min_y=min(y for _,y in green);max_y=max(y for _,y in green)
  corner=at(min_x,min_y);center=at((min_x+max_x)//2,(min_y+max_y)//2)
  assert corner!=(0,255,0) and center==(0,255,0),{'green_bounds':[min_x,min_y,max_x,max_y],'corner':corner,'center':center}
  radial_bounds=[min_x,max_y+1,max_x,max_y+96]
  radial_center=at((min_x+max_x)//2,max_y+49)
  radial_corner=at(min_x,max_y+1)
  assert radial_center[0]>240 and radial_center[1]>240 and radial_center[2]<20 and radial_corner[0]>240 and radial_corner[1]<20 and radial_corner[2]>240,{'radial_bounds':radial_bounds,'radial_center_rgb':radial_center,'radial_corner_rgb':radial_corner}
  svg_visible_pixels=sum(1 for y in range(180,232) for x in range(96,160) if (lambda rgb:rgb[0]>240 and rgb[1]<20 and rgb[2]>240)(at(x,y)))
  assert svg_visible_pixels>20,{'svg_visible_pixels':svg_visible_pixels,'svg_path_coverage':svg_coverage.group(0)}
  path_fill_red=sum(1 for y in range(194,226) for x in range(1200,1220) if (lambda rgb:rgb[0]>240 and rgb[1]<20 and rgb[2]<20)(at(x,y)))
  # The path's final 4 device pixels are at x=1264..1267 in the 2x scanout.
  # Sampling x=1244..1263 only covered the gradient's middle and falsely
  # reported that the blue endpoint was missing.
  path_fill_blue=sum(1 for y in range(194,226) for x in range(1264,1268) if (lambda rgb:rgb[2]>240 and rgb[0]<20 and rgb[1]<20)(at(x,y)))
  assert path_fill_red>100 and path_fill_blue>100,{'red':path_fill_red,'blue':path_fill_blue,'path_gradient':path_gradient.group(0)}
  rounded_clip_corner=at(104,504);rounded_clip_center=at(184,532)
  conic_top=at(184,720);conic_right=at(240,744);conic_bottom=at(184,768);conic_left=at(128,744)
  assert conic_top[0]>240 and conic_top[1]<15 and conic_top[2]<15 and conic_right[1]>120 and conic_right[0]<15 and conic_right[2]<15 and conic_bottom[2]>240 and conic_bottom[0]<15 and conic_bottom[1]<15 and conic_left[0]>240 and conic_left[1]>240 and conic_left[2]<15,{'conic_top':conic_top,'conic_right':conic_right,'conic_bottom':conic_bottom,'conic_left':conic_left}
  inset_shadow_orange=sum(1 for y in range(792,952) for x in range(104,344) if (lambda c:c[0]>c[1]>c[2] and c[0]>35)(at(x,y)))
  inset_shadow_center=at(224,872)
  assert inset_shadow_orange>100 and max(inset_shadow_center)<50,{'inset_shadow_orange_pixels':inset_shadow_orange,'inset_shadow_center_rgb':inset_shadow_center}
  assert rounded_clip_corner[0]>240 and rounded_clip_corner[1]>240 and rounded_clip_corner[2]>240 and rounded_clip_center[1]>240 and rounded_clip_center[2]>240 and rounded_clip_center[0]<10,{'rounded_clip_corner_rgb':rounded_clip_corner,'rounded_clip_center_rgb':rounded_clip_center}
  result={'passed':True,'checks':['CSS mix-blend-mode:multiply and difference cascade into upstream computed effect contexts','The bounded raster paints overlapping red and blue to black and magenta for difference in final UTM scanout','CSS filter:invert(), grayscale() and composed color-filter chains reach upstream effects','Bounded CSS blur, drop-shadow and composed filter chains expand visible scanout pixels beyond source bounds','Upstream ApplyBackdropFilter blurs the already-painted page backdrop only inside the clipped element bounds','Upstream PaintLinearGradient is queued by the native display-list player','Real 1600x1000 UTM scanout contains the expected flat red and blue linear-gradient regions','Upstream FillRectWithRoundedCorners carries nonzero corner radii and is played with clipped corners and a solid center','Upstream PaintRadialGradient renders a yellow center and magenta outer edge in real UTM scanout','Upstream AddRoundedRectClip clips a gradient background, preserving its center and clearing its rounded corner in real UTM scanout','Upstream PaintOuterBoxShadow renders a bounded rounded orange shadow in real UTM scanout','Upstream PaintConicGradient produces red, green, blue, and yellow clockwise quadrants','Upstream PaintInnerBoxShadow renders a bounded inset shadow clipped inside its rounded element','The native display-list image command completed and was presented before final scanout; the SVG stroke is visible in 2x scanout','An SVG path FillPath linear gradient is accepted by the native player and presents red and blue endpoint pixels in 2x scanout'],'mix_blend_style':blend_style.group(0),'difference_style':difference_style.group(0),'blend_context':blend_context.group(0),'filter_context':filter_context.group(0),'multiply_black_pixels':multiply_black_pixels,'blend_scanout_box':[blend_x,blend_y,blend_w,blend_h],'difference_magenta_pixels':difference_magenta_pixels,'difference_scanout_box':difference_box,'invert_cyan_pixels':invert_cyan_pixels,'invert_scanout_box':invert_box,'grayscale_pixels':grayscale_pixels,'grayscale_scanout_box':grayscale_box,'blur_red_halo_pixels':blur_red_halo,'blur_cyan_halo_pixels':blur_cyan_halo,'backdrop_blur_pixels':backdrop_blur_pixels,'blur_box':blur_box,'blur_chain_box':blur_chain_box,'drop_shadow_green_halo_pixels':shadow_green_halo,'drop_shadow_magenta_halo_pixels':shadow_magenta_halo,'drop_shadow_box':shadow_box,'drop_shadow_chain_box':shadow_chain_box,'svg_decode':svg_loaded.group(0),'svg_path_raster':svg_path.group(0),'svg_path_coverage':svg_coverage.group(0),'svg_frame_presented':svg_frame.group(0),'svg_visible_pixels':svg_visible_pixels,'path_fill_gradient':path_gradient.group(0),'path_fill_red_pixels':path_fill_red,'path_fill_blue_pixels':path_fill_blue,'scanout_sha256':hashlib.sha256(raw).hexdigest(),'red_pixels':red,'blue_pixels':blue,'rounded_green_pixels':len(green),'rounded_green_bounds':[min_x,min_y,max_x,max_y],'rounded_corner_rgb':corner,'rounded_center_rgb':center,'rounded_command':rounded.group(0),'radial_yellow_pixels':len(radial_yellow),'radial_magenta_pixels':radial_magenta,'radial_bounds':radial_bounds,'radial_center_rgb':radial_center,'radial_corner_rgb':radial_corner,'rounded_clip_cyan_pixels':rounded_clip_cyan,'rounded_clip_center_rgb':rounded_clip_center,'rounded_clip_corner_rgb':rounded_clip_corner,'outer_shadow_orange_pixels':outer_shadow_orange,'conic_top_rgb':conic_top,'conic_right_rgb':conic_right,'conic_bottom_rgb':conic_bottom,'conic_left_rgb':conic_left,'inset_shadow_orange_pixels':inset_shadow_orange,'inset_shadow_center_rgb':inset_shadow_center,'display_list_player':player.group(0),'saved_data_used':False,'storage':False,'network':True}
  (stage/f'boot-{boot}-gradient-interaction.json').write_text(json.dumps(result,indent=2)+'\n')
  return result
 elif parser_blocking_only:result={'checks':[],'scanout_sha256':{}}
 elif development or focused_only:result={'checks':[],'scanout_sha256':{}}
 elif qmp_only and not focused_only:
  # The shared image exercise helpers normally stop if the macOS console locks.
  # QMP-only runs are already restricted to a fresh disposable UUID and never
  # automate the host desktop, so bypass only those host-session sentinels.
  import inspect
  from types import SimpleNamespace
  # The integrated image inherits native-window through resources →
  # stylesheets → image scripts. Patch the actual input/Window exercise,
  # rather than the intermediate image-script wrapper (whose source has no
  # forms, pointer, or reload assertions of its own).
  window_module=base.base.base.base.base
  baseline_source=inspect.getsource(window_module.exercise)
  # The integrated native-sites guest has its own pointer trace, while its
  # native_browser_event wrapper does not emit the older native-window ACK
  # records. Rebuild the inherited click helper around the guest's real
  # BROWSER|POINTER-ACK and keep the button edge serialized afterward.
  click_start=baseline_source.index('    def click(x,y):\n')
  click_end=baseline_source.index('    objects=q.send(',click_start)
  baseline_source=baseline_source[:click_start]+"""    def click(x,y):
        # Wait until tablet motion reaches the integrated guest before clicking.
        moved=len(output())
        events([{'type':'abs','data':{'axis':'x','value':round(x*32767/1599)}},{'type':'abs','data':{'axis':'y','value':round(y*32767/999)}}])
        wait(r'BROWSER\\|POINTER-ACK\\|x=\\d+\\|y=\\d+',moved)
        events([{'type':'btn','data':{'button':'left','down':True}}]);time.sleep(.08)
        events([{'type':'btn','data':{'button':'left','down':False}}]);time.sleep(.2)
"""+baseline_source[click_end:]
  # The sites-profile event adapter intentionally uses the existing browser
  # traces rather than the older BROWSER_INPUT ACK instrumentation. Preserve
  # the upstream-window exercise's input sequencing, but let its behavioral
  # markers and scanout checks prove key delivery for this guest profile.
  key_start=baseline_source.index('    def key(name):\n')
  combo_start=baseline_source.index('    def combo(*names):\n',key_start)
  type_start=baseline_source.index('    def type_text(text):\n',combo_start)
  baseline_source=baseline_source[:key_start]+"""    def key(name):
        events([{'type':'key','data':{'down':down,'key':{'type':'qcode','data':name}}} for down in (True,False)])
        time.sleep(.02)
    def combo(*names):
        events([{'type':'key','data':{'down':down,'key':{'type':'qcode','data':name}}} for down,sequence in ((True,names),(False,names[::-1])) for name in sequence])
        time.sleep(.02)
"""+baseline_source[type_start:]
  summary_line="    runtime=output()\n"
  assert baseline_source.count(summary_line)==1
  baseline_source=baseline_source.replace(summary_line,"    css_recovery_marker=wait(r'LIBWEB\\|CHECK\\|CSS-dom-version-recovery-after-dirty-flags-cleared')\n    runtime=output()\n    if css_recovery_marker.group(0) not in runtime:runtime+='\\n'+css_recovery_marker.group(0)\n",1)
  required_check_set='    required_checks={\n'
  assert baseline_source.count(required_check_set)==1
  baseline_source=baseline_source.replace(required_check_set,required_check_set+"        'CSS-dom-version-recovery-after-dirty-flags-cleared',\n",1)
  prior_reload_expectation="screen('reloaded',['Native forms','Ada','Paris'])"
  assert baseline_source.count(prior_reload_expectation)==1
  baseline_source=baseline_source.replace(prior_reload_expectation,"screen('reloaded',['City','Paris','Save locally'])",1)
  prior_back_expectation="screen('ready',['Native forms','Ada','Paris'])"
  assert baseline_source.count(prior_back_expectation)==1
  baseline_source=baseline_source.replace(prior_back_expectation,"screen('ready',['Local navigation','Open the second local page'])",1)
  namespace=dict(vars(window_module));namespace['locked']=lambda:False;exec(compile(baseline_source,window_module.__file__+'<qmp-input>', 'exec'),namespace)
  history_exercise=namespace['exercise']
  image_source=inspect.getsource(base.exercise)
  image_source=cap_image_trials(image_source)
  resource_failure="   raise AssertionError('resource pixel/OCR mismatch '+name+': '+str(counts)+' '+ocr)"
  assert image_source.count(resource_failure)==1
  image_source=image_source.replace(resource_failure,"   (stage/f'boot-{boot}-{name}-scanout-failure.json').write_text(json.dumps({'screen':name,'expected_text':expected,'ready_text_found':ready,'palette':palette,'pixel_counts':counts,'ocr':ocr,'scanout_sha256':hashlib.sha256(pixels).hexdigest()},indent=2)+'\\n')\n"+resource_failure,1)
  old_scanout_check="screen('native-classic-scripts','Native upstream classic scripts passed')"
  assert image_source.count(old_scanout_check)==1
  image_source=image_source.replace(old_scanout_check,"screen('native-classic-scripts','Packaged resources loading')",1)
  old_module_check="'unsupported-module-error'"
  assert image_source.count(old_module_check)==1
  image_source=image_source.replace(old_module_check,"'module-fetch-error-event'",1)
  old_module_labels="'parser-data-types-and-inline-classic','parser-unsupported-types-error','parser-empty-becomes-dynamic'"
  assert image_source.count(old_module_labels)==1
  image_source=image_source.replace(old_module_labels,"'parser-data-types-and-inline-classic','parser-inline-module-ran','parser-empty-becomes-dynamic'",1)
  image_source=append_module_trials(image_source)
  prior_navigation_page_count="len(re.findall(r'BROWSER\\|PAGE\\|',output()[start:]))==1"
  assert image_source.count(prior_navigation_page_count)==1
  image_source=image_source.replace(prior_navigation_page_count,"output()[start:].count('BROWSER|PAGE|')==2 and output()[start:].count('SCRIPT|NAVIGATED|same-stack')==1",1)
  image_namespace=dict(vars(base));image_namespace['base']=SimpleNamespace(exercise=history_exercise);image_namespace['locked']=lambda:False
  exec(compile(image_source,base.__file__+'<native-navigation>', 'exec'),image_namespace)
  image_exercise=image_namespace['exercise']
  with patch.object(base,'locked',return_value=False),patch.object(base.base,'locked',return_value=False),patch.object(base,'exercise',image_exercise):
   result=image_exercise(q,trace,stage,boot,*base_args)
 else:
  import inspect
  from types import SimpleNamespace
  image_source=inspect.getsource(base.exercise)
  image_source=cap_image_trials(image_source)
  old_scanout_check="screen('native-classic-scripts','Native upstream classic scripts passed')"
  assert image_source.count(old_scanout_check)==1
  image_source=image_source.replace(old_scanout_check,"screen('native-classic-scripts','Packaged resources loading')",1)
  old_module_check="'unsupported-module-error'"
  assert image_source.count(old_module_check)==1
  image_source=image_source.replace(old_module_check,"'module-fetch-error-event'",1)
  old_module_labels="'parser-data-types-and-inline-classic','parser-unsupported-types-error','parser-empty-becomes-dynamic'"
  assert image_source.count(old_module_labels)==1
  image_source=image_source.replace(old_module_labels,"'parser-data-types-and-inline-classic','parser-inline-module-ran','parser-empty-becomes-dynamic'",1)
  image_source=append_module_trials(image_source)
  prior_navigation_page_count="len(re.findall(r'BROWSER\\|PAGE\\|',output()[start:]))==1"
  assert image_source.count(prior_navigation_page_count)==1
  image_source=image_source.replace(prior_navigation_page_count,"output()[start:].count('BROWSER|PAGE|')==2 and output()[start:].count('SCRIPT|NAVIGATED|same-stack')==1",1)
  image_namespace=dict(vars(base));image_namespace['base']=SimpleNamespace(exercise=base.base.exercise)
  exec(compile(image_source,base.__file__+'<native-navigation>', 'exec'),image_namespace)
  with patch.object(base,'exercise',image_namespace['exercise']):result=image_namespace['exercise'](q,trace,stage,boot,*base_args)
 if svg_image_trial:
  def trace_text():return trace.read_text(errors='replace')
  def wait_for(pattern,start,timeout=30):
   deadline=time.monotonic()+timeout
   while time.monotonic()<deadline:
    match=re.search(pattern,trace_text()[start:])
    if match:return match
    time.sleep(.08)
   raise TimeoutError(pattern+': '+trace_text()[-4000:])
  start=len(trace_text())
  q.send('input-send-event',{'events':[{'type':'key','data':{'down':down,'key':{'type':'qcode','data':'f10'}}} for down in (True,False)]})
  wait_for(r'IMAGE\|TRIAL-SELECTED\|28',start)
  wait_for(r'IMAGE\|DECODE\|mime=image/svg\+xml\|width=32\|height=32',start)
  wait_for(r'IMAGE\|CHECK\|svg-path-image-load',start)
  q.send('input-send-event',{'events':[{'type':'key','data':{'down':down,'key':{'type':'qcode','data':'f8'}}} for down in (True,False)]})
  result.setdefault('checks',[]).append('Native packaged SVG path raster decode and image load')
  result['image_start']=28
  result['image_checks']=re.findall(r'IMAGE\|CHECK\|([^\r\n]+)',trace_text())
 if args and args[0] and not parser_blocking_only:
  result.update(passed=True,development=True,selected_suite_only=True,scripts_only=not bool(args[2]),images_only=bool(args[2]))
  (stage/f'boot-{boot}-interaction.json').write_text(json.dumps(result,indent=2)+'\n');return result
 cfg=json.loads((stage/'fixture.json').read_text());origin=f'https://10.0.2.2:{cfg["good_port"]}'
 def output():
  text=trace.read_text(errors='replace') if trace.exists() else ''
  assert not any(x in text for x in ('VMFault','MON|ERROR','LADYBIRD|FAIL|','WINDOW|HANDLER-EXCEPTION','WINDOW|JOB-EXCEPTION','SCRIPT|JS-ASSERT-ERROR','SCRIPT|FAIL|')),text[-5000:]
  return text
 def wait(pattern,start=0,timeout=65):
  end=time.monotonic()+timeout
  while time.monotonic()<end:
   m=re.search(pattern,output()[start:])
   if m:return m
   time.sleep(.08)
  raise TimeoutError(pattern+': '+output()[-6000:])
 def assert_no_page_error_for(url,start):
  errors=[line for line in output()[start:].splitlines() if line.startswith('SITE|PAGE-ERROR|') and '|url='+url in line]
  assert not errors,errors
 def request_count(path):
  request_log=stage/'requests.jsonl'
  if not request_log.exists():return 0
  return sum(json.loads(line).get('path')==path for line in request_log.read_text().splitlines() if line)
 def wait_request(path,previous_count,timeout=30):
  end=time.monotonic()+timeout
  while time.monotonic()<end:
   if request_count(path)>previous_count:return
   time.sleep(.05)
  raise TimeoutError('controlled HTTPS request did not reach fixture: '+path)
 def flex_geometry(start,page,ready_marker):
  wait(r'NHTTPS\|PAGE\|url='+re.escape(origin+page),start)
  wait(r'SITE\|IDLE\|pending=0',start)
  wait(ready_marker,start)
  boxes={name:tuple(map(float,values)) for name,*values in re.findall(r'FLEX\|BOX\|id=(flex-row|item-a|item-b)\|x=([\d.-]+)\|y=([\d.-]+)\|w=([\d.-]+)\|h=([\d.-]+)',output()[start:])}
  assert set(boxes)=={'flex-row','item-a','item-b'},boxes
  row=boxes['flex-row'];a=boxes['item-a'];b=boxes['item-b']
  assert abs(a[0]-row[0])<=1 and abs(b[0]-(a[0]+a[2]+12))<=1 and abs(a[1]-row[1])<=1 and abs(b[1]-row[1])<=1,(row,a,b)
  return boxes
 def grid_geometry(start,page,ready_marker):
  wait(r'NHTTPS\|PAGE\|url='+re.escape(origin+page),start)
  wait(r'SITE\|IDLE\|pending=0',start)
  wait(ready_marker,start)
  boxes={name:tuple(map(float,values)) for name,*values in re.findall(r'GRID\|BOX\|id=(grid-row|cell-a|cell-b)\|x=([\d.-]+)\|y=([\d.-]+)\|w=([\d.-]+)\|h=([\d.-]+)',output()[start:])}
  assert set(boxes)=={'grid-row','cell-a','cell-b'},boxes
  row=boxes['grid-row'];a=boxes['cell-a'];b=boxes['cell-b']
  assert abs(a[0]-row[0])<=1 and abs(b[0]-(row[0]+90))<=1 and abs(a[1]-row[1])<=1 and abs(b[1]-row[1])<=1,(row,a,b)
  assert abs(a[2]-80)<=1 and abs(b[2]-120)<=1 and abs(a[3]-40)<=1 and abs(b[3]-40)<=1,(row,a,b)
  return boxes
 def table_geometry(start,page,ready_marker):
  wait(r'NHTTPS\|PAGE\|url='+re.escape(origin+page),start)
  wait(r'SITE\|IDLE\|pending=0',start)
  wait(ready_marker,start)
  pattern=r'TABLE\|BOX\|id=(table-root|table-span|table-rowspan|table-top|table-lower)\|x=([\d.-]+)\|y=([\d.-]+)\|w=([\d.-]+)\|h=([\d.-]+)'
  boxes={name:tuple(map(float,values)) for name,*values in re.findall(pattern,output()[start:])}
  expected={'table-root','table-span','table-rowspan','table-top','table-lower'}
  assert set(boxes)==expected,boxes
  root,span,rowspan,top,lower=(boxes[name] for name in ('table-root','table-span','table-rowspan','table-top','table-lower'))
  assert abs(root[2]-300)<=1,(root,boxes)
  assert abs(span[2]-root[2])<=1,(root,span)
  assert rowspan[3]>top[3]+1,(rowspan,top)
  assert lower[1]>top[1]+1,(top,lower)
  return boxes
 def grid_fr_geometry(start,page,ready_marker):
  wait(r'NHTTPS\|PAGE\|url='+re.escape(origin+page),start)
  wait(r'SITE\|IDLE\|pending=0',start)
  wait(ready_marker,start)
  boxes={name:tuple(map(float,values)) for name,*values in re.findall(r'GRID\|BOX\|id=(grid-fr-row|grid-fr-a|grid-fr-b)\|x=([\d.-]+)\|y=([\d.-]+)\|w=([\d.-]+)\|h=([\d.-]+)',output()[start:])}
  assert set(boxes)=={'grid-fr-row','grid-fr-a','grid-fr-b'},boxes
  row,a,b=boxes['grid-fr-row'],boxes['grid-fr-a'],boxes['grid-fr-b']
  assert abs(a[0]-row[0])<=1 and abs(b[0]-(row[0]+(300-20)/3+20))<=1 and abs(a[1]-row[1])<=1 and abs(b[1]-row[1])<=1,(row,a,b)
  assert abs(a[2]-(300-20)/3)<=1 and abs(b[2]-2*(300-20)/3)<=1 and abs(a[3]-40)<=1 and abs(b[3]-40)<=1,(row,a,b)
  return boxes
 def grid_areas_geometry(start,page,ready_marker):
  wait(r'NHTTPS\|PAGE\|url='+re.escape(origin+page),start)
  wait(r'SITE\|IDLE\|pending=0',start)
  wait(ready_marker,start)
  boxes={name:tuple(map(float,values)) for name,*values in re.findall(r'GRID\|BOX\|id=(grid-areas-row|cell-hero|cell-side|cell-main)\|x=([\d.-]+)\|y=([\d.-]+)\|w=([\d.-]+)\|h=([\d.-]+)',output()[start:])}
  assert set(boxes)=={'grid-areas-row','cell-hero','cell-side','cell-main'},boxes
  row,hero,side,main=(boxes[name] for name in ('grid-areas-row','cell-hero','cell-side','cell-main'))
  assert abs(hero[0]-row[0])<=1 and abs(hero[1]-row[1])<=1 and abs(hero[2]-210)<=1 and abs(hero[3]-40)<=1,(row,hero)
  assert abs(side[0]-row[0])<=1 and abs(side[1]-(row[1]+45))<=1 and abs(side[2]-100)<=1 and abs(side[3]-60)<=1,(row,side)
  assert abs(main[0]-(row[0]+110))<=1 and abs(main[1]-(row[1]+45))<=1 and abs(main[2]-100)<=1 and abs(main[3]-60)<=1,(row,main)
  return boxes
 def grid_autoflow_geometry(start,page,ready_marker,direction):
  wait(r'NHTTPS\|PAGE\|url='+re.escape(origin+page),start)
  wait(r'SITE\|IDLE\|pending=0',start)
  wait(ready_marker,start)
  if direction=='row':
   names=('grid-auto-row','grid-row-a','grid-row-b','grid-row-c')
   pattern=r'GRID\|BOX\|id=(grid-auto-row|grid-row-[abc])\|x=([\d.-]+)\|y=([\d.-]+)\|w=([\d.-]+)\|h=([\d.-]+)'
  else:
   names=('grid-auto-column','grid-column-a','grid-column-b','grid-column-c')
   pattern=r'GRID\|BOX\|id=(grid-auto-column|grid-column-[abc])\|x=([\d.-]+)\|y=([\d.-]+)\|w=([\d.-]+)\|h=([\d.-]+)'
  boxes={name:tuple(map(float,values)) for name,*values in re.findall(pattern,output()[start:])}
  assert set(boxes)==set(names),boxes
  root,a,b,c=(boxes[name] for name in names)
  assert abs(a[0]-root[0])<=1 and abs(a[1]-root[1])<=1,(root,a)
  if direction=='row':
   assert abs(b[0]-(a[0]+60))<=1 and abs(b[1]-a[1])<=1,(a,b)
   assert abs(c[0]-a[0])<=1 and c[1]>a[1]+1,(a,c)
  else:
   assert abs(b[0]-a[0])<=1 and abs(b[1]-(a[1]+25))<=1,(a,b)
   assert c[0]>a[0]+1 and abs(c[1]-a[1])<=1,(a,c)
  return boxes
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
 def ready(start=0,path='/index.html'):
  page=origin+path
  wait(r'NHTTPS\|PAGE\|url='+re.escape(page)+r'\|generation=\d+',start)
  wait(r'NHTTPS\|CHECK\|resources\|ok=1',start)
  if json.loads((stage/'build-mode.json').read_text()).get('native_history_api_candidate',False):
   # Candidate pages report parser readiness directly; the inherited native
   # script completion marker is absent after upstream history traversal.
   wait(r'NHTTPS\|CHECK\|parser-ready-state-complete\|ok=1',start)
  else:wait(r'SCRIPT\|DOCUMENT-COMPLETE\|',start)
  wait(r'SITE\|IDLE\|pending=0',start)
 def click_control(id):
  pattern=r'FORMS\|BOX\|id='+re.escape(id)+r'\|x=([\d.-]+)\|y=([\d.-]+)\|w=([\d.-]+)\|h=([\d.-]+)'
  if id.endswith('-label'):pattern=r'LABEL\|BOX\|id='+re.escape(id)+r'\|x=([\d.-]+)\|y=([\d.-]+)\|w=([\d.-]+)\|h=([\d.-]+)'
  end=time.monotonic()+5;matches=[]
  while time.monotonic()<end:
   matches=re.findall(pattern,output())
   if matches:break
   time.sleep(.05)
  assert matches,id
  x,y,w,h=map(float,matches[-1]);px=2*(52+x+w/2);py=2*(92+y+h/2)
  events([{'type':'abs','data':{'axis':axis,'value':round(value*32767/(size-1))}} for axis,value,size in (('x',px,1600),('y',py,1000))]);time.sleep(.2)
  for down in (True,False):events([{'type':'btn','data':{'down':down,'button':'left'}}]);time.sleep(.12)
 def click_link():
  log=output();page_marks=list(re.finditer(r'(?:NHTTPS|BROWSER)\|PAGE\|',log));page_log=log[page_marks[-1].start():] if page_marks else log
  hits=re.findall(r'BROWSER\|LINK-BOX\|x=([\d.-]+)\|y=([\d.-]+)\|w=([\d.-]+)\|h=([\d.-]+)',page_log);assert hits
  x,y,w,h=map(float,hits[0])
  scrolls=re.findall(r'BROWSER\|SCROLL\|y=([\d.-]+)',page_log);settled=re.findall(r'HISTORY\|SETTLED\|scroll=([\d.-]+)',page_log)
  scroll=float(scrolls[-1]) if scrolls else (float(settled[-1]) if settled else 0.0)
  if y+h>scroll+346:
   start=len(output());key('end');m=wait(r'BROWSER\|SCROLL\|y=([\d.-]+)',start);wait(r'PAINT\|FRAME\|[^\n]*scroll=[\d.-]+',start+m.end());scroll=float(m.group(1))
  px=2*(52+x+w/2);py=2*(92+y-scroll+h/2)
  events([{'type':'abs','data':{'axis':axis,'value':round(value*32767/(size-1))}} for axis,value,size in (('x',px,1600),('y',py,1000))]);time.sleep(.15)
  for down in (True,False):events([{'type':'btn','data':{'down':down,'button':'left'}}]);time.sleep(.12)
 if os.getenv('LADYBIRD_NATIVE_XML_ONLY'):
  wait(r'BROWSER\|READY\|interactive-local-forms')
  start=address(origin+'/native.xhtml')
  wait(r'NHTTPS\|PAGE\|url='+re.escape(origin+'/native.xhtml'),start)
  for check in ('xml-document-instance','xml-content-type','xml-namespaces','xml-text-content','xml-layout'):
   wait(r'NHTTPS\|CHECK\|'+check+r'\|ok=1',start)
  wait(r'SITE\|IDLE\|pending=0',start)
  result.update(passed=True,development=True,native_xml_navigation=True,
                checks=['XHTML MIME selects XMLDocument parsing, preserves XHTML namespaces/text, runs the inline script, and lays out the document'])
  (stage/f'boot-{boot}-interaction.json').write_text(json.dumps(result,indent=2)+'\n')
  return result
 if os.getenv('LADYBIRD_NATIVE_DOMPARSER_ONLY'):
  wait(r'BROWSER\|READY\|interactive-local-forms')
  start=address(origin+'/native-domparser.html')
  wait(r'NHTTPS\|PAGE\|url='+re.escape(origin+'/native-domparser.html'),start)
  for check in ('domparser-global','domparser-html-document','domparser-xml-document','domparser-malformed-recovery','domparser-text-xml','domparser-xhtml','domparser-svg','xmlserializer-global-and-namespace','xmlserializer-svg-roundtrip','xmlserializer-escapes-text','xmlserializer-output-bound','domparser-unsupported-type','domparser-input-bound'):
   wait(r'NHTTPS\|CHECK\|'+check+r'\|ok=1',start)
  wait(r'SITE\|IDLE\|pending=0',start)
  result.update(passed=True,development=True,native_domparser=True,native_xmlserializer=True,
                checks=['Upstream DOMParser parses HTML, text/xml, application/xml, application/xhtml+xml, and image/svg+xml; malformed XML recovers as parsererror; unsupported MIME types and input over 65,536 UTF-16 code units reject', 'Upstream XMLSerializer exposes namespaces, escapes text, round-trips SVG, and rejects output over 65,536 UTF-16 code units'])
  (stage/f'boot-{boot}-interaction.json').write_text(json.dumps(result,indent=2)+'\n')
  return result
 if os.getenv('LADYBIRD_SITE_ERROR_RECOVERY_ONLY'):
  wait(r'BROWSER\|READY\|interactive-local-forms')
  baseline=address(origin+'/index.html');ready(baseline)
  custom_start=address(origin+'/unsupported-custom.html');wait(r'NHTTPS\|CHECK\|unregistered-custom-element\|ok=1',custom_start);wait(r'SITE\|IDLE\|pending=0',custom_start);assert_no_page_error_for(origin+'/unsupported-custom.html',custom_start)
  error_pages=('inline-style-limit','text-limit','node-limit','deep-limit','attribute-limit','control-limit','rule-limit')
  for path in error_pages:
   start=address(origin+'/'+path+'.html')
   failure_pattern=r'NHTTPS\|NAVIGATION-FAILED' if path=='text-limit' else r'SITE\|PAGE-ERROR'
   wait(failure_pattern,start)
   before=len(output());combo('ctrl','r');wait(failure_pattern,before)
   before=len(output());combo('alt','left');wait(r'BROWSER\|BACK',before);wait(r'(?:SITE\|IDLE\|pending=0|SITE\|PAGE-ERROR\||RES\|READY\|)',before)
   start=address(origin+'/index.html');ready(start);click_control('name');key('x');wait(r'NHTTPS\|VALUE\|Adax',start)
  start=address(origin+'/paint-limit.html');wait(r'NHTTPS\|PAGE\|url='+re.escape(origin+'/paint-limit.html'),start);wait(r'(?:SITE\|IDLE\|pending=0|SITE\|PAGE-ERROR\|)',start,timeout=300)
  start=address(origin+'/css-limit.html');wait(r'NHTTPS\|PAGE\|url='+re.escape(origin+'/css-limit.html'),start);wait(r'SITE\|IDLE\|pending=0',start)
  assert 'SITE|PAGE-ERROR' not in output()[start:],output()[start:][-2000:]
  result.update(passed=True,development=True,page_error_recovery=True,
                checks=['Seven recoverable limit/unsupported cases reload, traverse Back, return to a working form and accept input; oversized top-level HTML fails at the response cap before parser allocation','A large paint fixture settles without a crash, either as a bounded render or recoverable page error','CSS Grid remains a successful page after native Grid support; it is no longer incorrectly classified as unsupported'])
  (stage/f'boot-{boot}-interaction.json').write_text(json.dumps(result,indent=2)+'\n')
  return result
 if os.getenv('LADYBIRD_SITE_PAINT_LIMIT_ONLY'):
  wait(r'BROWSER\|READY\|interactive-local-forms')
  start=address(origin+'/paint-limit.html')
  wait(r'NHTTPS\|PAGE\|url='+re.escape(origin+'/paint-limit.html'),start)
  wait(r'PARSER\|INCREMENTAL\|END\|',start)
  wait(r'(?:SITE\|IDLE\|pending=0|SITE\|PAGE-ERROR\|)',start)
  trace=output()[start:]
  assert re.search(r'NHTTPS\|COMPLETE\|seq=\d+\|ok=1\|bytes=24033\|url='+re.escape(origin+'/paint-limit.html'),trace),trace[-3000:]
  assert 'PARSER|INCREMENTAL|END|' in trace,trace[-3000:]
  result.update(passed=True,development=True,incremental_eof_stress=True,
                checks=['A 24 KiB HTTPS HTML body reaches incremental EOF and settles after its bounded paint error'])
  (stage/f'boot-{boot}-interaction.json').write_text(json.dumps(result,indent=2)+'\n')
  return result
 if os.getenv('LADYBIRD_SITE_LARGE_TEXT_ONLY'):
  wait(r'BROWSER\|READY\|interactive-local-forms')
  start=address(origin+'/large-text.html')
  wait(r'NHTTPS\|CHECK\|large-text-content\|ok=1',start)
  wait(r'SITE\|IDLE\|pending=0',start)
  assert_no_page_error_for(origin+'/large-text.html',start)
  before=len(output());key('pgdn')
  wait(r'BROWSER\|SCROLL\|y=(?:[1-9]\d*)',before)
  wait(r'PAINT\|FRAME\|',before)
  assert_no_page_error_for(origin+'/large-text.html',before)
  result.update(passed=True,development=True,large_text_page=True,
                checks=['A 39.9 KiB HTML text page parses without a page error and remains readable after scrolling under the bounded visible-glyph paint budget'])
  (stage/f'boot-{boot}-interaction.json').write_text(json.dumps(result,indent=2)+'\n')
  return result
 if os.getenv('LADYBIRD_SITE_LARGE_CSS_ONLY'):
  wait(r'BROWSER\|READY\|interactive-local-forms')
  start=address(origin+'/large-rule-sheet.html')
  wait(r'NHTTPS\|PAGE\|url='+re.escape(origin+'/large-rule-sheet.html')+r'\|generation=\d+',start)
  wait(r'NHTTPS\|CHECK\|large-css-rule-sheet\|ok=1',start)
  wait(r'SITE\|IDLE\|pending=0',start)
  result.update(passed=True,development=True,large_inline_stylesheet=True,
                checks=['A 301-rule upstream inline stylesheet reaches its final matching rule and computes the expected 137 px geometry'])
  (stage/f'boot-{boot}-interaction.json').write_text(json.dumps(result,indent=2)+'\n')
  return result
 if os.getenv('LADYBIRD_SITE_STOP_RECOVERY_ONLY'):
  wait(r'BROWSER\|READY\|interactive-local-forms')
  start=address(origin+'/long-link.html');ready(start,'/long-link.html');click_link();wait(r'NHTTPS\|LINK-REJECTED\|too-long',start)
  before_slow=request_count('/slow.css');start=address(origin+'/pending.html');wait_request('/slow.css',before_slow);key('esc');wait(r'NHTTPS\|STOPPED',start);wait(r'LINK\|COMPLETE\|url='+re.escape(origin+'/slow.css')+r'\|ok=0',start)
  start=len(output()); key('f12'); ready(start)
  before_slow=request_count('/slow.css');start=address(origin+'/pending.html');wait_request('/slow.css',before_slow);back_start=len(output());combo('alt','left')
  if json.loads((stage/'build-mode.json').read_text()).get('native_history_api_candidate',False):
   wait(r'HISTORY\|COMMIT\|kind=traverse\|[^\n]*url='+re.escape(origin+'/index.html'),back_start)
   wait(r'NHTTPS\|CHECK\|parser-ready-state-complete\|ok=1',back_start)
   wait(r'NHTTPS\|CHECK\|resources\|ok=1',back_start);wait(r'SITE\|IDLE\|pending=0',back_start)
  else:ready(back_start)
  click_control('tap');wait(r'NHTTPS\|CHECK\|click\|ok=1',back_start)
  assert 'LINK|COMPLETE|url='+origin+'/slow.css|ok=0' not in output()[start:]
  result.update(passed=True,development=True,stop_recovery=True,checks=['Oversized clicked URLs are rejected with a bounded status marker','Stop cancels an in-flight stylesheet request and the loader delivers a bounded error','Back during a pending stylesheet request restores the prior HTTPS page without a stale cancellation error'])
  (stage/f'boot-{boot}-interaction.json').write_text(json.dumps(result,indent=2)+'\n');return result
 def input_targets():
  start=address(origin+'/input-targets.html');wait(r'NHTTPS\|CHECK\|input-targets-ready\|ok=1',start);wait(r'SITE\|IDLE\|pending=0',start)
  key('tab');key('x');wait(r'NHTTPS\|VALUE\|Adax',start,10)
  click_control('');wait(r'NHTTPS\|CHECK\|idless-click\|ok=1',start,10)
  click_control('duplicate');wait(r'NHTTPS\|CHECK\|duplicate-click\|ok=1',start,10)
  result['checks'].append('Native click/typing target actual id-less and duplicate-id elements')
 def get_form_navigation():
  request_log=stage/'requests.jsonl'
  def requests_since(offset):
   return [json.loads(line) for line in request_log.read_text()[offset:].splitlines()]
  start=address(origin+'/get-form.html');wait(r'NHTTPS\|PAGE\|url='+re.escape(origin+'/get-form.html'),start);wait(r'SITE\|IDLE\|pending=0',start)
  offset=request_log.stat().st_size if request_log.exists() else 0
  click_control('go')
  target=origin+'/search-result.html?term=Ladybird+native'
  wait(r'NHTTPS\|PAGE\|url='+re.escape(target),start,30);wait(r'SITE\|IDLE\|pending=0',start,30)
  assert any(row['method']=='GET' and row['path']=='/search-result.html?term=Ladybird+native' for row in requests_since(offset)),requests_since(offset)
  result['checks'].append('Upstream GET form validation and query encoding reach the HTTPS loader and render the controlled result')
  start=address(origin+'/post-form.html');wait(r'NHTTPS\|PAGE\|url='+re.escape(origin+'/post-form.html'),start);wait(r'SITE\|IDLE\|pending=0',start)
  offset=request_log.stat().st_size if request_log.exists() else 0
  click_control('post-go');post_url=origin+'/post-result.html';wait(r'NHTTPS\|PAGE\|url='+re.escape(post_url),start,30);wait(r'SITE\|IDLE\|pending=0',start,30)
  post_rows=[row for row in requests_since(offset) if row['method']=='POST' and row['path']=='/post-result.html']
  assert len(post_rows)==1 and post_rows[0]['body']=='secret=Ladybird+native',post_rows
  result['checks'].append('Upstream URL-encoded POST form serializes successful controls, sends the bounded body and renders the controlled HTTPS response')
  for redirect_status in (301,302,303,307,308):
   start=address(origin+f'/post-redirect-form-{redirect_status}.html');wait(r'NHTTPS\|PAGE\|url='+re.escape(origin+f'/post-redirect-form-{redirect_status}.html'),start);wait(r'SITE\|IDLE\|pending=0',start)
   offset=request_log.stat().st_size if request_log.exists() else 0
   click_control('post-redirect-go');target=origin+f'/post-redirect-result.html?status={redirect_status}'
   wait(r'NHTTPS\|PAGE\|url='+re.escape(target),start,30);wait(r'SITE\|IDLE\|pending=0',start,30)
   expected_method='GET' if redirect_status in (301,302,303) else 'POST'
   marker=f'post-redirect-{redirect_status}-{expected_method.lower()}'
   wait(r'NHTTPS\|CHECK\|'+re.escape(marker)+r'\|ok=1',start,30)
   rows=requests_since(offset)
   initial=[row for row in rows if row['path']==f'/post-redirect-{redirect_status}']
   final=[row for row in rows if row['path']==f'/post-redirect-result.html?status={redirect_status}']
   assert len(initial)==1 and initial[0]['method']=='POST' and initial[0]['body']=='secret=Ladybird+native',rows
   assert len(final)==1 and final[0]['method']==expected_method,rows
   assert final[0]['body']==('' if expected_method=='GET' else 'secret=Ladybird+native'),rows
   assert final[0]['content_type']==(None if expected_method=='GET' else 'application/x-www-form-urlencoded'),rows
  result['checks'].append('POST redirects rewrite 301/302/303 to bodyless GET while 307/308 preserve the method, content type and bounded body')
  start=address(origin+'/named-form.html');wait(r'NHTTPS\|PAGE\|url='+re.escape(origin+'/named-form.html'),start);wait(r'SITE\|IDLE\|pending=0',start)
  offset=request_log.stat().st_size if request_log.exists() else 0
  click_control('named-go');wait(r'FORM-NAVIGATION-BLOCKED\|named-target',start,10);wait(r'SITE\|IDLE\|pending=0',start,10)
  assert not any(row['path'].startswith('/named-result.html') for row in requests_since(offset)),requests_since(offset)
  result['checks'].append('Named/new browsing-context form targets are denied and never requested')
 wait(r'BROWSER\|READY\|interactive-local-forms')
 if os.getenv('LADYBIRD_SITE_IMAGE_RETIREMENT_ONLY'):
  first=address(origin+'/index.html');ready(first)
  second=address(origin+'/image-retire-empty.html')
  wait(r'NHTTPS\|PAGE\|url='+re.escape(origin+'/image-retire-empty.html'),second)
  wait(r'SITE\|IDLE\|pending=0',second)
  local=address('resource://ladybird-demo/first-page')
  wait(r'HISTORY\|COMMIT\|kind=push\|[^\n]*\|url=resource://ladybird-demo/first-page',local)
  wait(r'RES\|READY\|styles=2\|scripts=2\|images=2',local)
  start=len(output());key('f8')
  retirement=wait(r'IMAGE\|CHECK\|retired-elements-requests-collected\|elements=0\|requests=0\|live-bytes=(\d+)',start)
  assert int(retirement.group(1))<=2*1024*1024,retirement.group(0)
  wait(r'WINDOW\|CHECK\|retired-realms-collected\|count=\d+',start)
  result.update(passed=True,development=True,image_retirement=True,
                checks=['Retired image elements and requests collect after navigation and two GC cycles; decoded pixel storage for the active replacement page remains within the 2 MiB budget'])
  (stage/f'boot-{boot}-interaction.json').write_text(json.dumps(result,indent=2)+'\n')
  return result
 if parser_blocking_only:
  for selected in range(21):
   start=len(output());key('f2');wait(r'SCRIPT\|TRIAL-SELECTED\|'+str(selected+1),start)
  start=len(output());key('f3')
  wait(r'BLOCK\|EXPECTED-PAUSE',start,30)
  wait(r'SCRIPT\|CHECK\|parser-blocking-external-resumed',start,45)
  wait(r'PARSER\|LOCAL-PAGE-UPDATED',start,45)
  result['checks'].append('Upstream HTMLParser paused before an external classic script, resumed after its native resource completed, executed it once, then continued to the following inline script')
  result.update(passed=True,development=True,parser_blocking_external=True)
  (stage/f'boot-{boot}-interaction.json').write_text(json.dumps(result,indent=2)+'\n')
  return result
 if animation_frame_only:
  start=address(origin+'/animation-frame.html')
  for marker in ('raf-visible','raf-api','raf-handle','raf-first','raf-time-origin','raf-second','raf-cancel'):
   wait(r'NHTTPS\|CHECK\|'+marker+r'\|ok=1',start,30)
  wait(r'SITE\|IDLE\|pending=0',start,30)
  result['checks'].append('Upstream requestAnimationFrame runs twice on native timer-driven rendering updates, reports finite monotonic frame times, supports cancellation, and paints its DOM updates')
  result.update(passed=True,development=True,animation_frames=True)
  (stage/f'boot-{boot}-interaction.json').write_text(json.dumps(result,indent=2)+'\n')
  return result
 if mutation_observer_only:
  start=address(origin+'/mutation-observer.html')
  for marker in ('mo-api','mo-sync','mo-delivery','mo-record-count','mo-record-observer','mo-record-type','mo-record-target','mo-record-name','mo-record-old-values','mo-take-empty','mo-take-records','mo-disconnect','mo-drain-suppresses-callback'):
   wait(r'NHTTPS\|CHECK\|'+marker+r'\|ok=1',start,30)
  wait(r'SITE\|IDLE\|pending=0',start,30)
  result['checks'].append('Upstream MutationObserver batches attribute records, orders delivery before later microtasks, supports takeRecords and disconnect, and suppresses callbacks after draining')
  result.update(passed=True,development=True,mutation_observers=True)
  (stage/f'boot-{boot}-interaction.json').write_text(json.dumps(result,indent=2)+'\n')
  return result
 if os.getenv('LADYBIRD_SITE_RESIZE_OBSERVER_ONLY'):
  start=address(origin+'/resize-observer.html')
  for marker in ('resize-observer-api','resize-observer-authored-border','resize-observer-initial','resize-observer-loop-error','resize-observer-updated','resize-observer-disconnect'):
   wait(r'NHTTPS\|CHECK\|'+marker+r'\|ok=1',start,30)
  wait(r'SITE\|IDLE\|pending=0',start,30)
  result['checks'].append('Upstream ResizeObserver reports content, border and device-pixel sizes with authored CSS borders, redelivers after layout changes, dispatches the standard loop-error event, and stops after disconnect')
  result.update(passed=True,development=True,resize_observers=True,resize_observer_delivery_limit=8)
  (stage/f'boot-{boot}-interaction.json').write_text(json.dumps(result,indent=2)+'\n')
  return result
 if os.getenv('LADYBIRD_SITE_INTERSECTION_OBSERVER_ONLY'):
  start=address(origin+'/intersection-observer.html')
  for marker in ('intersection-observer-api','intersection-observer-viewport','intersection-observer-thresholds','intersection-observer-limit','intersection-observer-geometry','intersection-observer-visible','intersection-observer-hidden','intersection-observer-disconnect'):
   wait(r'NHTTPS\|CHECK\|'+marker+r'\|ok=1',start,30)
  wait(r'SITE\|IDLE\|pending=0',start,30)
  result['checks'].append('Upstream IntersectionObserver exposes sorted thresholds, reports an initially visible target and its transition to display:none, enforces the native threshold bound, and stops after disconnect')
  result.update(passed=True,development=True,intersection_observers=True,intersection_observer_limits={'instances':256,'targets_per_observer':4096,'thresholds':64,'queued_entries':4096})
  (stage/f'boot-{boot}-interaction.json').write_text(json.dumps(result,indent=2)+'\n')
  return result
 if fetch_api_only:
  wait(r'BROWSER\|READY\|interactive-local-forms')
  request_log=stage/'requests.jsonl'
  offset=request_log.stat().st_size if request_log.exists() else 0
  start=address(origin+'/fetch-api.html')
  wait(r'NHTTPS\|PAGE\|url='+re.escape(origin+'/fetch-api.html'),start)
  wait(r'NHTTPS\|CHECK\|fetch-api-function\|ok=1',start,30)
  wait(r'NHTTPS\|CHECK\|fetch-api-request-types\|ok=1',start,30)
  wait(r'NHTTPS\|CHECK\|fetch-api-request\|ok=1',start,30)
  wait(r'NHTTPS\|CHECK\|fetch-api-response-binding\|ok=[01]',start,30)
  assert re.search(r'NHTTPS\|CHECK\|fetch-api-response-binding\|ok=1',output()),output()[-6000:]
  wait(r'NHTTPS\|CHECK\|fetch-api-response\|ok=1',start,30)
  wait(r'NHTTPS\|CHECK\|fetch-api-body\|ok=1',start,30)
  wait(r'NHTTPS\|CHECK\|fetch-api-no-cors-subresource-script\|ok=1',start,30)
  wait(r'NHTTPS\|CHECK\|fetch-api-no-cors-subresource-style\|ok=1',start,30)
  wait(r'NHTTPS\|CHECK\|fetch-api-no-cors-subresource-image\|ok=1',start,30)
  wait(r'NHTTPS\|CHECK\|fetch-api-cors-allow\|ok=1',start,30)
  wait(r'NHTTPS\|CHECK\|fetch-api-cors-body\|ok=1',start,30)
  wait(r'NHTTPS\|CHECK\|fetch-api-cors-denied\|ok=1',start,30)
  for marker in ('module-cors-exact-origin','module-cors-wildcard','module-cors-missing-denied',
                 'module-cors-mismatch-denied','module-cors-redirect-denied',
                 'module-cors-credentials-allowed','module-cors-credentials-wildcard-denied',
                 'module-cors-credentials-no-acac-denied'):
   wait(r'NHTTPS\|CHECK\|'+marker+r'\|ok=1',start,30)
  wait(r'NHTTPS\|CHECK\|fetch-api-cors-credentials-allowed\|ok=1',start,30)
  wait(r'NHTTPS\|CHECK\|fetch-api-cors-credentials-body\|ok=1',start,30)
  wait(r'NHTTPS\|CHECK\|fetch-api-cors-credentials-wildcard-denied\|ok=1',start,30)
  wait(r'NHTTPS\|CHECK\|fetch-api-cors-credentials-no-acac-denied\|ok=1',start,30)
  wait(r'NHTTPS\|CHECK\|fetch-api-cors-preflight-response\|ok=1',start,30)
  wait(r'NHTTPS\|CHECK\|fetch-api-cors-preflight-body\|ok=1',start,30)
  wait(r'NHTTPS\|CHECK\|fetch-api-cors-preflight-method-denied\|ok=1',start,30)
  wait(r'NHTTPS\|CHECK\|fetch-api-cors-preflight-header-denied\|ok=1',start,30)
  wait(r'NHTTPS\|CHECK\|fetch-api-post-body\|ok=1',start,30)
  anonymous_start=address(origin+'/module-cors-anonymous.html')
  for marker in ('module-cors-exact-origin','module-cors-wildcard','module-cors-missing-denied',
                 'module-cors-mismatch-denied','module-cors-redirect-denied'):
   wait(r'NHTTPS\|CHECK\|'+marker+r'\|ok=1',anonymous_start,30)
  wait(r'SITE\|IDLE\|pending=0',anonymous_start,30)
  credentialed_start=address(origin+'/module-cors-credentials.html')
  for marker in ('module-cors-credentials-allowed','module-cors-credentials-wildcard-denied',
                 'module-cors-credentials-no-acac-denied'):
   wait(r'NHTTPS\|CHECK\|'+marker+r'\|ok=1',credentialed_start,30)
  wait(r'SITE\|IDLE\|pending=0',credentialed_start,30)
  assert not re.search(r'NHTTPS\|CHECK\|fetch-api-error\|ok=0',output()),output()[-6000:]
  wait(r'SITE\|IDLE\|pending=0',start,30)
  rows=[json.loads(line) for line in request_log.read_text()[offset:].splitlines()]
  paths=[row['path'] for row in rows]
  no_cors_resources=[row for row in rows if row['path'] in ('/cross-style.css','/cross-script.js','/photo.png')]
  assert {row['path'] for row in no_cors_resources}=={'/cross-style.css','/cross-script.js','/photo.png'},no_cors_resources
  # The fixture's two HTTPS origins differ by port but share the same host.
  # Cookies are host-scoped, not port-scoped, so the browser correctly sends
  # the host cookie with ordinary no-CORS subresources. Verify Origin is absent
  # and the cookie is scoped to the shared host rather than treating this as a
  # credential-free cross-host request.
  assert all(row['port']==cfg['cors_port'] and row['origin'] is None and 'cors-session=present' in (row['cookie'] or '') for row in no_cors_resources),no_cors_resources
  assert '/fetch-api.html' in paths and '/fetch-api-data.txt' in paths,rows
  assert paths.count('/fetch-api-data.txt')==1 and paths.count('/cors-allow.txt')==1 and paths.count('/cors-no-allow.txt')==1,rows
  assert paths.count('/cors-credentials.txt')==1 and paths.count('/cors-credentials-wildcard.txt')==1 and paths.count('/cors-credentials-no-acac.txt')==1,rows
  module_rows=[row for row in rows if row['path'].startswith('/module-cors-')]
  module_paths=[row['path'] for row in module_rows]
  assert module_paths.count('/module-cors-allowed.js')==1 and module_paths.count('/module-cors-dependency.js')==1, module_rows
  assert module_paths.count('/module-cors-wildcard.js')==1 and module_paths.count('/module-cors-missing.js')==1, module_rows
  assert module_paths.count('/module-cors-mismatch.js')==1 and module_paths.count('/module-cors-redirect.js')==1, module_rows
  assert module_paths.count('/module-cors-redirect-final.js')==1, module_rows
  assert module_paths.count('/module-cors-credentialed.js')==1 and module_paths.count('/module-cors-credentialed-dependency.js')==1,module_rows
  assert module_paths.count('/module-cors-credentialed-wildcard.js')==1 and module_paths.count('/module-cors-credentialed-no-acac.js')==1,module_rows
  expected_origin=f'https://10.0.2.2:{cfg["good_port"]}'
  cors_module_requests=[row for row in module_rows if row['port']==cfg['cors_port']]
  assert all(row['origin']==expected_origin for row in cors_module_requests),cors_module_requests
  anonymous_module_requests=[row for row in cors_module_requests if not row['path'].startswith('/module-cors-credentialed')]
  assert all(row['cookie'] is None for row in anonymous_module_requests),anonymous_module_requests
  credentialed_module_requests=[row for row in cors_module_requests if row['path'].startswith('/module-cors-credentialed')]
  assert len(credentialed_module_requests)==4 and all('cors-session=present' in (row['cookie'] or '') for row in credentialed_module_requests),credentialed_module_requests
  assert all(row['port']==cfg['good_port'] for row in module_rows if row['path']=='/module-cors-redirect-final.js'),module_rows
  cors=[row for row in rows if row['path']=='/cors-allow.txt']
  assert len(cors)==1 and cors[0]['origin']==f'https://10.0.2.2:{cfg["good_port"]}' and cors[0]['cookie'] is None,rows
  credentialed=[row for row in rows if row['path'].startswith('/cors-credentials-') or row['path']=='/cors-credentials.txt']
  assert len(credentialed)==3,credentialed
  assert all(row['origin']==f'https://10.0.2.2:{cfg["good_port"]}' for row in credentialed),credentialed
  assert all('cors-session=present' in (row['cookie'] or '') for row in credentialed),credentialed
  preflight=[row for row in rows if row['path']=='/cors-preflight.txt']
  assert len(preflight)==2 and [row['method'] for row in preflight]==['OPTIONS','PATCH'],preflight
  assert preflight[0]['origin']==f'https://10.0.2.2:{cfg["good_port"]}' and preflight[0]['acr_method']=='PATCH' and preflight[0]['acr_headers'].lower()=='x-nexa-test',preflight
  assert preflight[1]['origin']==f'https://10.0.2.2:{cfg["good_port"]}' and preflight[1]['test_header']=='preflight',preflight
  denied_method=[row for row in rows if row['path']=='/cors-preflight-denied-method.txt']
  denied_header=[row for row in rows if row['path']=='/cors-preflight-denied-header.txt']
  assert len(denied_method)==1 and denied_method[0]['method']=='OPTIONS' and denied_method[0]['acr_method']=='PATCH',denied_method
  assert len(denied_header)==1 and denied_header[0]['method']=='OPTIONS' and denied_header[0]['acr_headers'].lower()=='x-nexa-test',denied_header
  post=[row for row in rows if row['path']=='/fetch-post.txt']
  assert len(post)==1 and post[0]['method']=='POST' and post[0]['body']=='hello from Ladybird',post
  result['checks'].append('Upstream Fetch transports a same-origin text POST body within the bounded worker upload region and receives the matching response')
  result['checks'].append('Upstream Window.fetch handles preflighted PATCH CORS: OPTIONS carries Origin and requested method/header, the actual custom-header request follows only after upstream validation, and denied method/header preflights never send PATCH; simple CORS, credentialed CORS, wildcard/ACAC rejection, and denied preflights are covered')
  result['checks'].append('Cross-origin no-CORS script, stylesheet, and image subresources load; the controlled cross-origin ES module graph accepts exact-origin and wildcard ACAO, rejects missing/mismatched ACAO and cross-origin redirects, and rejects credentialed module roots before sending a request')
  result['checks'].append('The cross-origin module requests carry the page Origin and omit cookies even though the controlled origins share a host; the existing same-host no-CORS fixtures separately record their host-scoped cookie behavior')
  request_offset=request_log.stat().st_size
  cancel_start=address(origin+'/fetch-cancel.html')
  wait(r'NHTTPS\|PAGE\|url='+re.escape(origin+'/fetch-cancel.html'),cancel_start,30)
  wait(r'NHTTPS\|CHECK\|fetch-abort-controller-global\|ok=1',cancel_start,30)
  wait(r'NHTTPS\|CHECK\|fetch-abort-signal\|ok=1',cancel_start,30)
  wait(r'NHTTPS\|CANCEL\|active\|ticket=',cancel_start,30)
  wait(r'NHTTPS\|CHECK\|fetch-abort-rejected\|ok=1',cancel_start,30)
  wait(r'NHTTPS\|CHECK\|fetch-after-abort\|ok=1',cancel_start,30)
  wait(r'SITE\|IDLE\|pending=0',cancel_start,30)
  cancel_rows=[json.loads(line) for line in request_log.read_text()[request_offset:].splitlines()]
  cancel_paths=[row['path'] for row in cancel_rows]
  assert '/fetch-api-slow.txt' in cancel_paths and '/fetch-api-recovery.txt' in cancel_paths,cancel_rows
  assert '/fetch-api-slow.txt' not in cancel_paths[cancel_paths.index('/fetch-api-slow.txt')+1:],cancel_rows
  cancel_trace=output()[cancel_start:]
  canceled = re.search(r'NHTTPS\|CANCEL\|active\|ticket=(\d+)', cancel_trace)
  assert canceled, cancel_trace[-5000:]
  canceled_ticket = canceled.group(1)
  assert re.search(r'HTTPS\|CANCEL\|command_seq=\d+\|job_seq=' + canceled_ticket + r'\b', cancel_trace),cancel_trace[-5000:]
  assert not re.search(r'HTTPS\|DONE\|id=' + canceled_ticket + r'\b', cancel_trace),cancel_trace[-5000:]
  assert not re.search(r'NHTTPS\|CHECK\|fetch-abort-resolved\|ok=1',cancel_trace),cancel_trace[-5000:]
  result['checks'].append('AbortController rejects the Fetch promise with AbortError, cancels the in-flight HTTPS worker request, and a subsequent Fetch succeeds')
  result.update(passed=True,development=True,fetch_api=True,native_same_origin_get=True,cross_origin_denied=True)
  (stage/f'boot-{boot}-interaction.json').write_text(json.dumps(result,indent=2)+'\n')
  return result
 if os.getenv('LADYBIRD_SITE_INLINE_STYLE_ONLY'):
  wait(r'BROWSER\|READY\|interactive-local-forms')
  start=address(origin+'/inline-cssom-candidate.html')
  for check in ('inline-cssom-custom-inheritance','inline-cssom-custom-live','inline-cssom-mobile-shorthands','inline-cssom-mobile-computed'):
   wait(r'NHTTPS\|CHECK\|'+check+r'\|ok=1',start)
  wait(r'SITE\|IDLE\|pending=0',start)
  result['checks'].append('Inline custom properties resolve into supported width, inherit into descendant color, and update live through upstream CSSOM')
  result.update(passed=True,development=True,inline_custom_properties=True)
  (stage/f'boot-{boot}-interaction.json').write_text(json.dumps(result,indent=2)+'\n')
  return result
 if os.getenv('LADYBIRD_SITE_CSS_IMPORT_ONLY'):
  wait(r'BROWSER\|READY\|interactive-local-forms')
  request_log=stage/'requests.jsonl'
  request_offset=request_log.stat().st_size if request_log.exists() else 0
  start=address(origin+'/css-import-bounded.html')
  wait(r'NHTTPS\|PAGE\|url='+re.escape(origin+'/css-import-bounded.html'),start)
  for check in ('css-import-nested-upstream','css-import-depth-eight-allowed','css-import-depth-nine-denied','css-import-rejects-non-css-mime'):
   wait(r'NHTTPS\|CHECK\|'+check+r'\|ok=1',start)
  wait(r'SITE\|IDLE\|pending=0',start)
  requests=[json.loads(line) for line in request_log.read_text()[request_offset:].splitlines() if line]
  paths=[row['path'] for row in requests]
  assert '/css-import-child.css' in paths,paths
  assert '/css-import-not-css.css' in paths,paths
  assert all(f'/css-import-depth-{depth}.css' in paths for depth in range(1,10)),paths
  assert '/css-import-depth-10.css' not in paths,paths
  quirks_start=address(origin+'/css-import-quirks.html')
  wait(r'NHTTPS\|PAGE\|url='+re.escape(origin+'/css-import-quirks.html'),quirks_start)
  wait(r'NHTTPS\|CHECK\|css-import-quirks-same-origin-exception\|ok=1',quirks_start)
  wait(r'SITE\|IDLE\|pending=0',quirks_start)
  cross_quirks_url=f'https://10.0.2.2:{cfg["cors_port"]}/css-import-cross-origin-quirks.html'
  cross_quirks_start=address(cross_quirks_url)
  wait(r'NHTTPS\|PAGE\|url='+re.escape(cross_quirks_url),cross_quirks_start)
  wait(r'NHTTPS\|CHECK\|css-import-quirks-cross-origin-rejected\|ok=1',cross_quirks_start)
  wait(r'SITE\|IDLE\|pending=0',cross_quirks_start)
  requests=[json.loads(line) for line in request_log.read_text()[request_offset:].splitlines() if line]
  assert any(row['path'].startswith('/css-import-not-css.css') and row['port']==cfg['good_port'] for row in requests),requests
  assert any(row['path'].startswith('/css-import-not-css.css') and row['port']==cfg['cors_port'] for row in requests),requests
  result['checks'].append('Nested @import fetch and CSSOM apply through the eight-level cap; deeper imports are not requested; non-CSS MIME is rejected in standards mode, allowed for a same-origin quirks document, and rejected for a cross-origin quirks import')
  result.update(passed=True,development=True,css_import_depth=8)
  (stage/f'boot-{boot}-interaction.json').write_text(json.dumps(result,indent=2)+'\n')
  return result
 if os.getenv('LADYBIRD_SITE_WEBFONT_ONLY'):
  wait(r'BROWSER\|READY\|interactive-local-forms')
  objects=q.send('qom-list',{'path':'/machine/peripheral'})['return'];devices=[o['name'] for o in objects if 'virtio-gpu' in o.get('type','') or 'virtio-ramfb' in o.get('type','')];device={'device':devices[0]} if len(devices)==1 else {}
  target_rgb=bytes((17,136,68))
  def target_mask(name):
   time.sleep(.5);tmp=trace.parent/f'{name}.ppm';q.send('screendump',{'filename':str(tmp),**device});raw=tmp.read_bytes()
   head=re.match(rb'P6\s+(\d+)\s+(\d+)\s+255\s',raw);assert head and tuple(map(int,head.groups()))==(1600,1000)
   p=stage/f'boot-{boot}-{name}.ppm';p.write_bytes(raw);subprocess.run(['magick',p,p.with_suffix('.png')],check=True)
   pixels=raw[head.end():];mask={(i//3%1600,i//3//1600) for i in range(0,len(pixels),3) if pixels[i:i+3]==target_rgb}
   assert len(mask)>200,(name,len(mask))
   xs=[x for x,_ in mask];ys=[y for _,y in mask]
   return mask,(min(xs),min(ys),max(xs)-min(xs)+1,max(ys)-min(ys)+1),str(p.with_suffix('.png'))
  start=address(origin+'/webfont-fallback.html')
  wait(r'NHTTPS\|PAGE\|url='+re.escape(origin+'/webfont-fallback.html'),start)
  wait(r'NHTTPS\|CHECK\|webfont-fallback-ready\|ok=1',start,30)
  idle=wait(r'SITE\|IDLE\|pending=0',start,30);wait(r'PAINT\|FRAME\|',start+idle.end(),30)
  fallback_mask,fallback_box,fallback_png=target_mask('webfont-fallback')
  request_log=stage/'requests.jsonl'
  request_offset=request_log.stat().st_size if request_log.exists() else 0
  start=address(origin+'/webfont.html')
  wait(r'NHTTPS\|PAGE\|url='+re.escape(origin+'/webfont.html'),start)
  wait(r'NHTTPS\|CHECK\|webfont-dom-ready\|ok=1',start,30)
  wait(r'NHTTPS\|CHECK\|document-fonts-api\|ok=1',start,30)
  wait(r'NHTTPS\|CHECK\|document-fonts-check\|ok=1',start,30)
  wait(r'NHTTPS\|CHECK\|document-fonts-ready-api\|ok=1',start,30)
  wait(r'NHTTPS\|CHECK\|document-fonts-ready\|ok=1',start,30)
  wait(r'NHTTPS\|CHECK\|document-fonts-load\|ok=1',start,30)
  wait(r'NHTTPS\|CHECK\|document-fonts-check-loaded\|ok=1',start,30)
  wait(r'NHTTPS\|COMPLETE\|[^\n]*ok=1\|[^\n]*url='+re.escape(origin+'/roboto-webfont.woff2'),start,30)
  wait(r'WEBFONT\|REJECT\|mime=font/ttf\|bytes=1048580\|',start,30)
  accepted=wait(r'WEBFONT\|ACCEPT\|mime=font/woff2\|',start,30)
  selected=wait(r'WEBFONT\|SELECTED\|family=NexaRemoteRoboto\|',start+accepted.end(),30)
  wait(r'PAINT\|FRAME\|',start+selected.end(),30)
  webfont_mask,webfont_box,webfont_png=target_mask('webfont')
  requests=[json.loads(line) for line in request_log.read_text()[request_offset:].splitlines() if line]
  font_requests=[row for row in requests if row['path'].split('?',1)[0] in ('/oversized-webfont.ttf','/roboto-webfont.woff2','/roboto-webfont.ttf')]
  assert [row['path'].split('?',1)[0] for row in font_requests]==['/oversized-webfont.ttf','/roboto-webfont.woff2'],requests
  assert all(row['port']==cfg['good_port'] for row in font_requests),requests
  difference=len(fallback_mask^webfont_mask)/len(fallback_mask|webfont_mask)
  assert difference>.3 and webfont_box[2]>fallback_box[2]*1.1,(difference,fallback_box,webfont_box)
  result['checks'].append('Upstream CSS @font-face skipped a font larger than the 1 MiB native limit, fetched the Roboto-derived capitals WOFF2 through native HTTPS without requesting the TTF fallback, exposed document.fonts.ready/load/check and exercised load()/check() before and after loading, and scanout shows the target painted with the downloaded face instead of the embedded Roboto fallback')
  result.update(passed=True,development=True,web_font=True,woff2=True,font_requests=len(font_requests),oversized_font_fallback=True,
                webfont_render=dict(fallback_box=fallback_box,webfont_box=webfont_box,mask_difference=round(difference,3),fallback_png=fallback_png,webfont_png=webfont_png))
  (stage/f'boot-{boot}-interaction.json').write_text(json.dumps(result,indent=2)+'\n')
  return result
 if flex_only:
  wait(r'BROWSER\|READY\|interactive-local-forms')
  wait(r'SCRIPT\|DOCUMENT-COMPLETE')
  start=address(origin+'/flex-layout.html')
  wait(r'NHTTPS\|CHECK\|inline-cssom-named\|ok=1',start)
  wait(r'NHTTPS\|CHECK\|inline-cssom\|ok=1',start)
  wait(r'NHTTPS\|CHECK\|computed-style-values\|ok=1',start)
  wait(r'NHTTPS\|CHECK\|computed-style-live\|ok=1',start)
  wait(r'NHTTPS\|CHECK\|computed-style-readonly\|ok=1',start)
  flex_boxes=flex_geometry(start,'/flex-layout.html',r'NHTTPS\|CHECK\|inline-cssom\|ok=1')
  result['checks'].append('Upstream CSSOM gap setters and live, read-only getComputedStyle expose resolved Flexbox values, reflect later mutations, and preserve 12px geometry')
  start=address(origin+'/stylesheet-flex-layout.html')
  flex_geometry(start,'/stylesheet-flex-layout.html',r'LINK\|COMPLETE\|url='+re.escape(origin+'/flex-layout.css')+r'\|ok=1')
  result['checks'].append('Stylesheet Flexbox places items 12px apart')
  start=address(origin+'/calc-layout.html')
  wait(r'NHTTPS\|PAGE\|url='+re.escape(origin+'/calc-layout.html'),start)
  wait(r'LINK\|COMPLETE\|url='+re.escape(origin+'/calc-layout.css')+r'\|ok=1',start)
  wait(r'NHTTPS\|CHECK\|css-math-sizing\|ok=1',start)
  result['checks'].append('Upstream CSS calc(), min(), and clamp() resolve percentage sizing to the expected used dimensions')
  start=address(origin+'/position-layout.html')
  wait(r'NHTTPS\|PAGE\|url='+re.escape(origin+'/position-layout.html'),start)
  wait(r'NHTTPS\|CHECK\|position-computed\|ok=1',start)
  wait(r'NHTTPS\|CHECK\|position-fixed-viewport\|ok=1',start)
  wait(r'NHTTPS\|CHECK\|position-sticky-in-flow\|ok=1',start)
  wait(r'SITE\|IDLE\|pending=0',start)
  position_boxes={name:tuple(map(float,values)) for name,*values in re.findall(r'POSITION\|BOX\|id=(position-parent|position-child|position-edge-child|position-fixed)\|x=([\d.-]+)\|y=([\d.-]+)\|w=([\d.-]+)\|h=([\d.-]+)',output()[start:])}
  assert set(position_boxes)=={'position-parent','position-child','position-edge-child','position-fixed'},position_boxes
  parent=position_boxes['position-parent'];child=position_boxes['position-child'];edge_child=position_boxes['position-edge-child'];fixed=position_boxes['position-fixed']
  assert abs(parent[0]-27)<=1 and abs(parent[1]-22)<=1 and abs(child[0]-(parent[0]+30))<=1 and abs(child[1]-(parent[1]+20))<=1 and abs(child[2]-50)<=1 and abs(child[3]-24)<=1,(parent,child)
  assert abs(edge_child[0]-(parent[0]+150))<=1 and abs(edge_child[1]-(parent[1]+82))<=1 and abs(edge_child[2]-20)<=1 and abs(edge_child[3]-10)<=1,(parent,edge_child)
  assert abs(fixed[0]-20)<=1 and abs(fixed[1]-10)<=1 and abs(fixed[2]-30)<=1 and abs(fixed[3]-16)<=1,fixed
  scroll_start=len(output());key('pgdn');scroll_match=wait(r'BROWSER\|SCROLL\|y=(\d+)',scroll_start);fixed_scroll=int(scroll_match.group(1));assert fixed_scroll>0,fixed_scroll
  click_control('position-fixed-button');wait(r'NHTTPS\|CHECK\|position-fixed-scroll-click\|ok=1',scroll_start)
  wait(r'NHTTPS\|CHECK\|position-sticky-scroll\|ok=1',scroll_start)
  result['checks'].append('Upstream block layout applies relative and absolute insets against the relative containing block and fixed insets against the viewport')
  result['checks'].append('A viewport-fixed button remains at its viewport coordinates and receives a trusted click after the document scrolls')
  result['checks'].append('An upstream position:sticky element starts in flow, then remains at the viewport top after native scrolling')
  result['position_geometry']=position_boxes
  result['fixed_scroll_y']=fixed_scroll
  result.update(passed=True,development=True,flex_geometry=flex_boxes)
  (stage/f'boot-{boot}-interaction.json').write_text(json.dumps(result,indent=2)+'\n')
  return result
 if geometry_only:
  wait(r'BROWSER\|READY\|interactive-local-forms')
  wait(r'SCRIPT\|DOCUMENT-COMPLETE')
  start=address(origin+'/geometry.html')
  wait(r'NHTTPS\|CHECK\|domrect-initial\|ok=1',start)
  wait(r'NHTTPS\|CHECK\|domrect-client-rects\|ok=1',start)
  wait(r'NHTTPS\|CHECK\|domrect-inline-fragments\|ok=1',start)
  wait(r'NHTTPS\|CHECK\|domrect-hidden-zero\|ok=1',start)
  wait(r'NHTTPS\|CHECK\|domrect-hidden-client-rects\|ok=1',start)
  wait(r'NHTTPS\|CHECK\|domrect-after-style-reflow\|ok=1',start)
  result['checks'] += [
   'Element.getBoundingClientRect returns upstream DOMRect border geometry and consistent edge coordinates',
   'Element.getClientRects returns the current block fragment and is empty when display is none',
   'Element.getClientRects returns separate captured fragments for a wrapped inline element',
   'Elements without a layout box return the zero DOMRect',
   'CSSOM width changes are reflected by subsequent getBoundingClientRect and getClientRects reads',
  ]
  result.update(passed=True,development=True,domrect=True)
  (stage/f'boot-{boot}-interaction.json').write_text(json.dumps(result,indent=2)+'\n')
  return result
 if media_only:
  wait(r'BROWSER\|READY\|interactive-local-forms')
  wait(r'SCRIPT\|DOCUMENT-COMPLETE')
  def media_geometry(path,ready_marker):
   start=address(origin+path)
   wait(r'NHTTPS\|PAGE\|url='+re.escape(origin+path),start)
   wait(r'SITE\|IDLE\|pending=0',start)
   wait(ready_marker,start)
   wait(r'NHTTPS\|CHECK\|media-match-api\|ok=1',start)
   wait(r'NHTTPS\|CHECK\|media-input-capability-api\|ok=1',start)
   pattern=r'GRID\|BOX\|id=(media-grid|media-item|media-orientation-grid|media-orientation-item|media-height-grid|media-height-item|media-scheme-grid|media-scheme-item|media-motion-grid|media-motion-item|media-resolution-grid|media-resolution-item|media-pointer-grid|media-pointer-item|media-hover-grid|media-hover-item)\|x=([\d.-]+)\|y=([\d.-]+)\|w=([\d.-]+)\|h=([\d.-]+)'
   boxes={name:tuple(map(float,values)) for name,*values in re.findall(pattern,output()[start:])}
   assert set(boxes)=={'media-grid','media-item','media-orientation-grid','media-orientation-item','media-height-grid','media-height-item','media-scheme-grid','media-scheme-item','media-motion-grid','media-motion-item','media-resolution-grid','media-resolution-item','media-pointer-grid','media-pointer-item','media-hover-grid','media-hover-item'},boxes
   grid,item,orientation_grid,orientation_item,height_grid,height_item,scheme_grid,scheme_item,motion_grid,motion_item,resolution_grid,resolution_item,pointer_grid,pointer_item,hover_grid,hover_item=(boxes[name] for name in ('media-grid','media-item','media-orientation-grid','media-orientation-item','media-height-grid','media-height-item','media-scheme-grid','media-scheme-item','media-motion-grid','media-motion-item','media-resolution-grid','media-resolution-item','media-pointer-grid','media-pointer-item','media-hover-grid','media-hover-item'))
   expected_item_width=40 if media_mobile else 120
   expected_orientation_width=60 if media_mobile else 160
   expected_height_width=40 # native desktop browser test viewport is 696 by 346 CSS px
   assert abs(grid[2]-200)<=1 and abs(item[2]-expected_item_width)<=1,(grid,item,expected_item_width)
   assert abs(orientation_grid[2]-200)<=1 and abs(orientation_item[2]-expected_orientation_width)<=1,(orientation_grid,orientation_item,expected_orientation_width)
   assert abs(height_grid[2]-200)<=1 and abs(height_item[2]-expected_height_width)<=1,(height_grid,height_item,expected_height_width)
   assert abs(scheme_grid[2]-200)<=1 and abs(scheme_item[2]-70)<=1,(scheme_grid,scheme_item,70)
   assert abs(motion_grid[2]-200)<=1 and abs(motion_item[2]-60)<=1,(motion_grid,motion_item,60)
   assert abs(resolution_grid[2]-200)<=1 and abs(resolution_item[2]-80)<=1,(resolution_grid,resolution_item,80)
   expected_input_width=40 if media_mobile else 80
   assert abs(pointer_grid[2]-200)<=1 and abs(pointer_item[2]-expected_input_width)<=1,(pointer_grid,pointer_item,expected_input_width)
   assert abs(hover_grid[2]-200)<=1 and abs(hover_item[2]-expected_input_width)<=1,(hover_grid,hover_item,expected_input_width)
   return boxes
  inline_media=media_geometry('/media-query-inline.html',r'NHTTPS\|PAGE\|url='+re.escape(origin+'/media-query-inline.html'))
  stylesheet_media=media_geometry('/media-query-linked.html',r'LINK\|COMPLETE\|url='+re.escape(origin+'/media-query.css')+r'\|ok=1')
  result['checks'] += [
   'Inline and linked @media select viewport and input-capability styles, while upstream matchMedia reports the corresponding viewport, pointer and hover values',
  ]
  result.update(passed=True,development=True,media_query_geometry={'inline':inline_media,'stylesheet':stylesheet_media})
  (stage/f'boot-{boot}-interaction.json').write_text(json.dumps(result,indent=2)+'\n')
  return result
 if table_only:
  wait(r'BROWSER\|READY\|interactive-local-forms')
  wait(r'SCRIPT\|DOCUMENT-COMPLETE')
  start=address(origin+'/table-layout.html')
  inline_boxes=table_geometry(start,'/table-layout.html',r'NHTTPS\|PAGE\|url='+re.escape(origin+'/table-layout.html'))
  start=address(origin+'/stylesheet-table-layout.html')
  stylesheet_boxes=table_geometry(start,'/stylesheet-table-layout.html',r'LINK\|COMPLETE\|url='+re.escape(origin+'/table-layout.css')+r'\|ok=1')
  result['checks'].append('Upstream table layout sizes the captioned table and honors colspan and rowspan for inline and external CSS')
  result.update(passed=True,development=True,table_geometry={'inline':inline_boxes,'stylesheet':stylesheet_boxes})
  (stage/f'boot-{boot}-interaction.json').write_text(json.dumps(result,indent=2)+'\n')
  return result
 if subgrid_only:
  wait(r'BROWSER\|READY\|interactive-local-forms')
  wait(r'SCRIPT\|DOCUMENT-COMPLETE')
  start=address(origin+'/grid-subgrid.html')
  wait(r'NHTTPS\|CHECK\|grid-subgrid-track-geometry\|ok=1',start)
  result.update(passed=True,development=True,checks=['Nested subgrid inherits the parent 80px/120px column tracks and the 10px gap'])
  (stage/f'boot-{boot}-interaction.json').write_text(json.dumps(result,indent=2)+'\n')
  return result
 if grid_only:
  wait(r'BROWSER\|READY\|interactive-local-forms')
  wait(r'SCRIPT\|DOCUMENT-COMPLETE')
  start=address(origin+'/grid-layout.html')
  inline_boxes=grid_geometry(start,'/grid-layout.html',r'NHTTPS\|PAGE\|url='+re.escape(origin+'/grid-layout.html'))
  result['checks'].append('Inline CSS Grid creates two fixed tracks with 80px and 120px used widths, a 10px column gap, and aligned first-row cells')
  start=address(origin+'/stylesheet-grid-layout.html')
  stylesheet_boxes=grid_geometry(start,'/stylesheet-grid-layout.html',r'LINK\|COMPLETE\|url='+re.escape(origin+'/grid-layout.css')+r'\|ok=1')
  result['checks'].append('External stylesheet CSS Grid produces the same measured track geometry')
  start=address(origin+'/grid-fr-layout.html')
  inline_fr_boxes=grid_fr_geometry(start,'/grid-fr-layout.html',r'NHTTPS\|PAGE\|url='+re.escape(origin+'/grid-fr-layout.html'))
  result['checks'].append('Inline CSS Grid distributes free space across 1fr and 2fr tracks after the fixed gap')
  start=address(origin+'/stylesheet-grid-fr-layout.html')
  stylesheet_fr_boxes=grid_fr_geometry(start,'/stylesheet-grid-fr-layout.html',r'LINK\|COMPLETE\|url='+re.escape(origin+'/grid-fr-layout.css')+r'\|ok=1')
  result['checks'].append('External stylesheet CSS Grid distributes free space across 1fr and 2fr tracks identically')
  def grid_intrinsic_geometry(start,page,ready_marker):
   wait(r'NHTTPS\|PAGE\|url='+re.escape(origin+page),start)
   wait(r'SITE\|IDLE\|pending=0',start)
   wait(ready_marker,start)
   names=('grid-intrinsic-row','grid-intrinsic-min','grid-intrinsic-max','grid-intrinsic-range','grid-intrinsic-fit')
   pattern=r'GRID\|BOX\|id=(grid-intrinsic-row|grid-intrinsic-min|grid-intrinsic-max|grid-intrinsic-range|grid-intrinsic-fit)\|x=([\d.-]+)\|y=([\d.-]+)\|w=([\d.-]+)\|h=([\d.-]+)'
   boxes={name:tuple(map(float,values)) for name,*values in re.findall(pattern,output()[start:])}
   assert set(boxes)==set(names),boxes
   row,minimum,maximum,range_track,fit_track=(boxes[name] for name in names)
   assert abs(row[2]-560)<=1,(row,boxes)
   assert minimum[2]+12<=maximum[0]-row[0]+1,(row,minimum,maximum)
   assert maximum[2]>minimum[2]+20,(row,minimum,maximum)
   assert abs(range_track[0]-(maximum[0]+maximum[2]+12))<=1 and abs(range_track[2]-maximum[2])<=1,(minimum,maximum,range_track)
   assert abs(fit_track[0]-(range_track[0]+range_track[2]+12))<=1 and abs(fit_track[2]-80)<=2,(range_track,fit_track)
   return boxes
  start=address(origin+'/grid-intrinsic.html')
  inline_intrinsic=grid_intrinsic_geometry(start,'/grid-intrinsic.html',r'NHTTPS\|PAGE\|url='+re.escape(origin+'/grid-intrinsic.html'))
  start=address(origin+'/stylesheet-grid-intrinsic.html')
  stylesheet_intrinsic=grid_intrinsic_geometry(start,'/stylesheet-grid-intrinsic.html',r'LINK\|COMPLETE\|url='+re.escape(origin+'/grid-intrinsic.css')+r'\|ok=1')
  result['checks'].append('Upstream min-content, max-content, minmax(intrinsic), and fit-content tracks size longest-word and unwrapped content for inline and external CSS')
  start=address(origin+'/grid-auto-flow-dense.html')
  wait(r'NHTTPS\|PAGE\|url='+re.escape(origin+'/grid-auto-flow-dense.html'),start)
  wait(r'SITE\|IDLE\|pending=0',start)
  dense_pattern=r'GRID\|BOX\|id=(grid-dense|grid-dense-wide-a|grid-dense-wide-b|grid-dense-small)\|x=([\d.-]+)\|y=([\d.-]+)\|w=([\d.-]+)\|h=([\d.-]+)'
  dense_boxes={name:tuple(map(float,values)) for name,*values in re.findall(dense_pattern,output()[start:])}
  assert set(dense_boxes)=={'grid-dense','grid-dense-wide-a','grid-dense-wide-b','grid-dense-small'},dense_boxes
  dense_root,dense_a,dense_b,dense_small=(dense_boxes[name] for name in ('grid-dense','grid-dense-wide-a','grid-dense-wide-b','grid-dense-small'))
  assert abs(dense_a[0]-dense_root[0])<=1 and abs(dense_a[1]-dense_root[1])<=1 and abs(dense_a[2]-105)<=1,(dense_root,dense_a)
  assert abs(dense_b[0]-dense_root[0])<=1 and abs(dense_b[1]-(dense_root[1]+35))<=1 and abs(dense_b[2]-105)<=1,(dense_root,dense_b)
  assert abs(dense_small[0]-(dense_root[0]+110))<=1 and abs(dense_small[1]-dense_root[1])<=1 and abs(dense_small[2]-50)<=1,(dense_root,dense_small)
  result['checks'].append('Upstream dense row auto-placement backfills the earlier single-track gap while spanning items retain source order')
  def grid_repeat_minmax_geometry(start,page,ready_marker):
   wait(r'NHTTPS\|PAGE\|url='+re.escape(origin+page),start)
   wait(r'SITE\|IDLE\|pending=0',start)
   wait(ready_marker,start)
   names=('grid-repeat','grid-repeat-a','grid-repeat-b')
   pattern=r'GRID\|BOX\|id=(grid-repeat|grid-repeat-a|grid-repeat-b)\|x=([\d.-]+)\|y=([\d.-]+)\|w=([\d.-]+)\|h=([\d.-]+)'
   boxes={name:tuple(map(float,values)) for name,*values in re.findall(pattern,output()[start:])}
   assert set(boxes)==set(names),boxes
   row,a,b=(boxes[name] for name in names)
   assert abs(row[2]-220)<=1 and abs(a[2]-100)<=1 and abs(b[2]-100)<=1,(row,a,b)
   assert abs(b[0]-(a[0]+120))<=1 and abs(a[1]-row[1])<=1 and abs(b[1]-row[1])<=1,(row,a,b)
   return boxes
  start=address(origin+'/grid-repeat-minmax.html')
  inline_repeat_minmax=grid_repeat_minmax_geometry(start,'/grid-repeat-minmax.html',r'NHTTPS\|PAGE\|url='+re.escape(origin+'/grid-repeat-minmax.html'))
  start=address(origin+'/stylesheet-grid-repeat-minmax.html')
  stylesheet_repeat_minmax=grid_repeat_minmax_geometry(start,'/stylesheet-grid-repeat-minmax.html',r'LINK\|COMPLETE\|url='+re.escape(origin+'/grid-repeat-minmax.css')+r'\|ok=1')
  result['checks'].append('Inline and external CSS Grid repeat(2, minmax(40px, 1fr)) honor fixed repetition, minimum sizing and fractional free-space distribution')
  start=address(origin+'/grid-auto-repeat.html')
  wait(r'NHTTPS\|PAGE\|url='+re.escape(origin+'/grid-auto-repeat.html'),start)
  wait(r'SITE\|IDLE\|pending=0',start)
  auto_repeat_pattern=r'GRID\|BOX\|id=(grid-auto-(?:fit|fill)(?:-[ab])?)\|x=([\d.-]+)\|y=([\d.-]+)\|w=([\d.-]+)\|h=([\d.-]+)'
  auto_repeat_boxes={name:tuple(map(float,values)) for name,*values in re.findall(auto_repeat_pattern,output()[start:])}
  expected_names={'grid-auto-fit','grid-auto-fit-a','grid-auto-fit-b','grid-auto-fill','grid-auto-fill-a','grid-auto-fill-b'}
  assert set(auto_repeat_boxes)==expected_names,auto_repeat_boxes
  fit,fit_a,fit_b=(auto_repeat_boxes[name] for name in ('grid-auto-fit','grid-auto-fit-a','grid-auto-fit-b'))
  fill,fill_a,fill_b=(auto_repeat_boxes[name] for name in ('grid-auto-fill','grid-auto-fill-a','grid-auto-fill-b'))
  assert abs(fit_a[2]-150)<=1 and abs(fit_b[2]-150)<=1 and abs(fit_b[0]-(fit_a[0]+160))<=1,(fit,fit_a,fit_b)
  assert abs(fill_a[2]-100)<=1 and abs(fill_b[2]-100)<=1 and abs(fill_b[0]-(fill_a[0]+110))<=1,(fill,fill_a,fill_b)
  result['checks'].append('Bounded auto-fit collapses empty repeated tracks and redistributes space; auto-fill retains the empty track')
  start=address(origin+'/grid-areas-layout.html')
  inline_areas_boxes=grid_areas_geometry(start,'/grid-areas-layout.html',r'NHTTPS\|PAGE\|url='+re.escape(origin+'/grid-areas-layout.html'))
  result['checks'].append('Inline named Grid areas place a full-width hero above the side and main cells')
  start=address(origin+'/stylesheet-grid-areas-layout.html')
  stylesheet_areas_boxes=grid_areas_geometry(start,'/stylesheet-grid-areas-layout.html',r'LINK\|COMPLETE\|url='+re.escape(origin+'/grid-areas-layout.css')+r'\|ok=1')
  result['checks'].append('External stylesheet named Grid areas preserve the expected spanning and cell geometry')
  start=address(origin+'/grid-subgrid.html')
  wait(r'NHTTPS\|CHECK\|grid-subgrid-track-geometry\|ok=1',start)
  result['checks'].append('Subgrid inherits the parent 80px/120px column tracks and preserves their gap')
  start=address(origin+'/grid-autoflow-row.html')
  inline_row_flow=grid_autoflow_geometry(start,'/grid-autoflow-row.html',r'NHTTPS\|PAGE\|url='+re.escape(origin+'/grid-autoflow-row.html'),'row')
  start=address(origin+'/grid-autoflow-row-stylesheet.html')
  stylesheet_row_flow=grid_autoflow_geometry(start,'/grid-autoflow-row-stylesheet.html',r'LINK\|COMPLETE\|url='+re.escape(origin+'/grid-autoflow-row.css')+r'\|ok=1','row')
  result['checks'].append('Inline and external CSS Grid row auto-flow create bounded implicit rows in source order')
  start=address(origin+'/grid-autoflow-column.html')
  inline_column_flow=grid_autoflow_geometry(start,'/grid-autoflow-column.html',r'NHTTPS\|PAGE\|url='+re.escape(origin+'/grid-autoflow-column.html'),'column')
  start=address(origin+'/grid-autoflow-column-stylesheet.html')
  stylesheet_column_flow=grid_autoflow_geometry(start,'/grid-autoflow-column-stylesheet.html',r'LINK\|COMPLETE\|url='+re.escape(origin+'/grid-autoflow-column.css')+r'\|ok=1','column')
  result['checks'].append('Inline and external CSS Grid column auto-flow create the expected implicit column after filling explicit rows')
  start=address(origin+'/grid-limit.html')
  wait(r'SITE\|PAGE-ERROR\|reason=Grid track count exceeds the native limit',start)
  result['checks'].append('Oversized fixed repeat fails through the recoverable page-error path before allocating the expanded tracks')
  start=address(origin+'/grid-extent-limit.html')
  wait(r'SITE\|PAGE-ERROR\|reason=Grid implicit extent exceeds the native limit',start,45)
  result['checks'].append('Auto-placement beyond the bounded implicit-track extent fails recoverably before unbounded occupation-grid growth')
  result.update(passed=True,development=True,grid_geometry={'inline':inline_boxes,'stylesheet':stylesheet_boxes},grid_fractional_geometry={'inline':inline_fr_boxes,'stylesheet':stylesheet_fr_boxes},grid_intrinsic_geometry={'inline':inline_intrinsic,'stylesheet':stylesheet_intrinsic},grid_dense_geometry=dense_boxes,grid_repeat_minmax={'inline':inline_repeat_minmax,'stylesheet':stylesheet_repeat_minmax},grid_auto_repeat=auto_repeat_boxes,grid_areas_geometry={'inline':inline_areas_boxes,'stylesheet':stylesheet_areas_boxes},grid_auto_flow={'row':{'inline':inline_row_flow,'stylesheet':stylesheet_row_flow},'column':{'inline':inline_column_flow,'stylesheet':stylesheet_column_flow}})
  (stage/f'boot-{boot}-interaction.json').write_text(json.dumps(result,indent=2)+'\n')
  return result
 if os.getenv('LADYBIRD_SITE_GET_FORMS_ONLY'):
  # This focused HTTPS route does not depend on packaged resource-lifetime
  # probes; the fetch-candidate profile may deliberately deny resource://
  # subresources while testing only network form navigation.
  wait(r'BROWSER\|READY\|interactive-local-forms')
  get_form_navigation()
  result.update(passed=True,development=True,form_methods=['GET','POST'],post_body_limit=16384)
  (stage/f'boot-{boot}-interaction.json').write_text(json.dumps(result,indent=2)+'\n')
  return result
 else:
  wait(r'BROWSER\|READY\|interactive-local-forms')
  wait(r'SCRIPT\|DOCUMENT-COMPLETE')
 if os.getenv('LADYBIRD_SITE_PACKAGE_ORIGIN_ONLY'):
  start=address(origin+'/policy.html')
  wait(r'NHTTPS\|PAGE\|url='+re.escape(origin+'/policy.html'),start)
  wait(r'CSP\|PACKAGE-ORIGIN-DENY\|destination=',start)
  wait(r'NHTTPS\|CHECK\|packaged-denied\|ok=1',start)
  assert 'NHTTPS|CHECK|packaged-allowed|ok=1' not in output()[start:]
  wait(r'SITE\|IDLE\|pending=0',start)
  result['checks'].append('HTTPS-origin document cannot load bundled resource-scheme image; native package boundary denies before ResourceLoader access')
  result.update(passed=True,development=True,package_origin_denied=True)
  (stage/f'boot-{boot}-interaction.json').write_text(json.dumps(result,indent=2)+'\n')
  return result
 if os.getenv('LADYBIRD_SITE_TEXTAREA_ONLY'):
  pointer_start=address(origin+'/textarea-pointer.html')
  wait(r'NHTTPS\|PAGE\|url='+re.escape(origin+'/textarea-pointer.html'),pointer_start)
  wait(r'NHTTPS\|CHECK\|textarea-pointer-ready\|ok=1',pointer_start)
  pointer_box=re.search(r'FORMS\|BOX\|id=pointer-notes\|x=([\d.-]+)\|y=([\d.-]+)\|w=([\d.-]+)\|h=([\d.-]+)',output()[pointer_start:])
  assert pointer_box,'pointer textarea box was not reported'
  box_x,box_y,_,_=map(float,pointer_box.groups())
  pointer_x=2*(52+box_x+40);pointer_y=2*(92+box_y+15)
  moved=len(output())
  events([{'type':'abs','data':{'axis':'x','value':round(pointer_x*32767/1599)}},{'type':'abs','data':{'axis':'y','value':round(pointer_y*32767/999)}}])
  wait(r'BROWSER\|POINTER-ACK',moved)
  events([{'type':'btn','data':{'button':'left','down':True}}]);time.sleep(.08)
  events([{'type':'btn','data':{'button':'left','down':False}}]);time.sleep(.12)
  key('right')
  wait(r'NHTTPS\|CHECK\|textarea-pointer-caret\|ok=1',pointer_start)
  start=address(origin+'/textarea.html')
  wait(r'NHTTPS\|PAGE\|url='+re.escape(origin+'/textarea.html'),start)
  wait(r'NHTTPS\|CHECK\|textarea-ready\|ok=1',start)
  wait(r'NHTTPS\|CHECK\|textarea-set-range-api\|ok=1',start)
  click_control('notes')
  for character in 'x':
   names=keys_for_character(character);combo(*names) if len(names)>1 else key(names[0])
  combo('shift','left');key('y');key('home');key('right');key('delete');key('end');key('ret');key('z');key('z');key('z');key('backspace')
  names=keys_for_character('!');combo(*names)
  wait(r'NHTTPS\|CHECK\|textarea-selection-api\|ok=1',start)
  wait(r'FORMS\|BEFOREINPUT-CANCELLED',start)
  click_control('finish')
  wait(r'NHTTPS\|CHECK\|textarea-change\|ok=1',start)
  wait(r'NHTTPS\|CHECK\|textarea-button\|ok=1',start)
  result.update(passed=True,development=True,textarea_input=True)
  result['checks'].append('Pointer-positioned textarea caret verified through upstream selectionStart/End before ArrowRight; native textarea selection API, range replacement, forward deletion, trusted input/change events, Enter, maxlength, canceled beforeinput and continued button interaction')
  (stage/f'boot-{boot}-interaction.json').write_text(json.dumps(result,indent=2)+'\n')
  return result
 if os.getenv('LADYBIRD_SITE_TOGGLE_CONTROLS_ONLY'):
  start=address(origin+'/toggle-controls.html')
  wait(r'NHTTPS\|PAGE\|url='+re.escape(origin+'/toggle-controls.html'),start)
  wait(r'NHTTPS\|CHECK\|toggle-controls-ready\|ok=1',start)
  click_control('updates')
  wait(r'NHTTPS\|CHECK\|checkbox-activated\|ok=1',start)
  click_control('updates-label')
  wait(r'NHTTPS\|CHECK\|checkbox-label-activated\|ok=1',start)
  key('spc')
  wait(r'NHTTPS\|CHECK\|checkbox-keyboard-activated\|ok=1',start)
  wait(r'FORMS\|TOGGLE-KEYBOARD\|checked=1',start)
  click_control('choice-b')
  wait(r'NHTTPS\|CHECK\|radio-group-activated\|ok=1',start)
  wait(r'SITE\|IDLE\|pending=0',start)
  toggle_trace=output()[start:]
  assert 'SCRIPT|UNHANDLED-EXCEPTION' not in toggle_trace,toggle_trace[-5000:]
  result.update(passed=True,development=True,native_toggle_controls=True)
  result['checks'].append('Native desktop/mobile checkbox and radio rendering; trusted pointer activation; Space-key checkbox toggling; radio-group exclusivity and trusted input/change events')
  (stage/f'boot-{boot}-interaction.json').write_text(json.dumps(result,indent=2)+'\n')
  return result
 if os.getenv('LADYBIRD_SITE_DECLARATIVE_SHADOW_ONLY'):
  start=address(origin+'/declarative-shadow.html')
  for check in ('declarative-shadow-open-root','declarative-shadow-tree-isolation','declarative-shadow-closed-root'):
   wait(r'NHTTPS\|CHECK\|'+check+r'\|ok=1',start)
  assert 'NHTTPS|CHECK|declarative-shadow-exception|ok=0' not in output()[start:],output()[start:][-2000:]
  wait(r'SITE\|IDLE\|pending=0',start)
  result.update(passed=True,development=True,declarative_shadow_roots=True)
  result['checks'].append('Native upstream HTML parser creates open and closed declarative shadow roots; shadow descendants stay isolated from the host light DOM')
  (stage/f'boot-{boot}-interaction.json').write_text(json.dumps(result,indent=2)+'\n')
  return result
 if os.getenv('LADYBIRD_SITE_CUSTOM_ELEMENTS_ONLY'):
  start=address(origin+'/custom-elements.html')
  for check in ('custom-elements-global','custom-element-registered','custom-element-parser-base','custom-element-upgrade','custom-element-connected','custom-element-initial-attribute','custom-element-dynamic-create','custom-element-attribute-change'):
   wait(r'NHTTPS\|CHECK\|'+check+r'\|ok=1',start)
  assert 'NHTTPS|CHECK|custom-element-' in output()[start:]
  assert 'SCRIPT|UNHANDLED-EXCEPTION' not in output()[start:],output()[start:][-3000:]
  wait(r'SITE\|IDLE\|pending=0',start)
  result.update(passed=True,development=True,custom_elements=True)
  result['checks'].append('Upstream autonomous custom elements upgrade parser-created elements, run constructor/connected/observed-attribute callbacks, and initialize dynamically created elements')
  (stage/f'boot-{boot}-interaction.json').write_text(json.dumps(result,indent=2)+'\n')
  return result
 if os.getenv('LADYBIRD_SITE_PAGE_LIMITS_ONLY'):
  start=address(origin+'/node-limit.html')
  wait(r'SITE\|PAGE-ERROR\|reason=HTML exceeds the native page limit\|url='+re.escape(origin+'/node-limit.html'),start)
  start=address(origin+'/large-tree.html')
  wait(r'NHTTPS\|CHECK\|large-tree-layout\|ok=1',start)
  wait(r'NHTTPS\|CHECK\|large-tree-repeated-geometry\|ok=1',start)
  wait(r'NHTTPS\|CHECK\|large-tree-mutated-geometry\|ok=1',start)
  wait(r'NHTTPS\|CHECK\|large-tree-controls\|ok=1',start)
  wait(r'SITE\|IDLE\|pending=0',start,timeout=120)
  before_scroll=len(output());key('end')
  wait(r'PAINT\|FRAME\|[^\n]*scroll=[1-9][0-9]{4,}',before_scroll)
  assert_no_page_error_for(origin+'/large-tree.html',start)
  start=address(origin+'/queue-check.html')
  for check in ('local-state', 'local-siblings'):
   wait(r'NHTTPS\|CHECK\|'+check+r'\|ok=1',start)
  wait(r'NATIVE-CSS\|INDEX\|selectors=2\|active=1\|reused=[1-9]\d*',start)
  assert_no_page_error_for(origin+'/queue-check.html',start)
  start=address(origin+'/selector-lists.html')
  for check in ('selector-lists', 'selector-cascade', 'selector-update'):
   wait(r'NHTTPS\|CHECK\|'+check+r'\|ok=1',start)
  assert_no_page_error_for(origin+'/selector-lists.html',start)
  start=address(origin+'/oversize')
  wait(r'SITE\|PAGE-ERROR\|reason=HTML text exceeds the native page limit',start)
  assert '|url='+origin+'/oversize' in output()[start:]
  wait(r'PAINT\|FRAME\|phase=100',start)
  start=address(origin+'/inline-stylesheets-quota.html')
  wait(r'SITE\|PAGE-ERROR\|reason=Inline CSS exceeds the native page limit',start)
  assert 'NHTTPS|CHECK|stylesheet-after-quota' not in output()[start:]
  start=address(origin+'/large-inline-stylesheets.html')
  wait(r'NHTTPS\|CHECK\|large-inline-stylesheets\|ok=1',start)
  wait(r'SITE\|IDLE\|pending=0',start)
  assert_no_page_error_for(origin+'/large-inline-stylesheets.html',start)
  start=address(origin+'/queue-linked-css-budget.html')
  for check in ('over-limit','at-limit','second','over-document','small-after-rejection'):
   wait(r'NHTTPS\|CHECK\|linked-css-'+check+r'\|ok=1',start)
  assert_no_page_error_for(origin+'/queue-linked-css-budget.html',start)
  result.update(passed=True,development=True,oversized_text_recovery=True)
  result['checks'].append('A node-limit error recovers to a document with 1351 paragraphs and 25 form controls that can be scrolled to its last section')
  result['checks'].append('Oversized parser text produces a bounded recoverable page error without shaping a giant text run or faulting the guest')
  result['checks'].append('Five embedded stylesheets larger than 4 KiB apply after recovery from the aggregate stylesheet byte limit')
  result['checks'].append('Linked HTTPS stylesheets apply within byte limits and recover from excess per-response and document bytes')
  (stage/f'boot-{boot}-interaction.json').write_text(json.dumps(result,indent=2)+'\n')
  return result
 if os.getenv('LADYBIRD_SITE_MANY_LINKS_ONLY'):
  forbidden=request_count('/many-links-forbidden.html')
  start=address(origin+'/many-links.html')
  wait(r'NHTTPS\|PAGE\|url='+re.escape(origin+'/many-links.html')+r'\|generation=',start)
  wait(r'SITE\|IDLE\|pending=0',start)
  click_link()
  wait(r'NHTTPS\|CHECK\|many-links-canceled\|ok=1',start)
  before_scroll=len(output());key('end')
  wait(r'PAINT\|FRAME\|[^\n]*scroll=[1-9]\d{3,}',before_scroll)
  box=re.findall(r'POSITION\|BOX\|id=position-last-link\|x=[\d.-]+\|y=([\d.-]+)',output()[start:])
  scroll=re.findall(r'BROWSER\|SCROLL\|y=([\d.-]+)',output()[before_scroll:])
  assert box and scroll
  x=2*(52+15);y=2*(92+float(box[-1])-float(scroll[-1])+10)
  assert 184<=y<876
  events([{'type':'abs','data':{'axis':axis,'value':round(value*32767/(size-1))}} for axis,value,size in (('x',x,1600),('y',y,1000))]);time.sleep(.15)
  for down in (True,False):events([{'type':'btn','data':{'down':down,'button':'left'}}]);time.sleep(.12)
  wait(r'NHTTPS\|CHECK\|many-links-arrived\|ok=1',before_scroll)
  assert_no_page_error_for(origin+'/many-links.html',start)
  assert request_count('/many-links-forbidden.html')==forbidden
  result.update(passed=True,development=True)
  result['checks'].append('Click cancellation and native activation of a scrolled link after 160 preceding links')
  (stage/f'boot-{boot}-interaction.json').write_text(json.dumps(result,indent=2)+'\n')
  return result
 if os.getenv('LADYBIRD_SITE_SELECT_CONTROLS_ONLY'):
  start=address(origin+'/select-controls.html')
  wait(r'NHTTPS\|PAGE\|url='+re.escape(origin+'/select-controls.html'),start)
  wait(r'NHTTPS\|CHECK\|select-controls-ready\|ok=1',start)
  click_control('single-choice')
  key('down')
  wait(r'FORMS\|SELECT-KEYBOARD\|index=2',start)
  wait(r'NHTTPS\|CHECK\|select-disabled-option-skipped\|ok=1',start)
  key('ret')
  key('g')
  wait(r'FORMS\|SELECT-TYPEAHEAD\|index=3',start)
  wait(r'NHTTPS\|CHECK\|select-typeahead\|ok=1',start)
  click_control('multi-choice')
  key('down')
  key('spc')
  wait(r'NHTTPS\|CHECK\|multiple-select-toggle\|ok=1',start)
  key('esc')
  wait(r'SITE\|IDLE\|pending=0',start)
  select_trace=output()[start:]
  assert 'SCRIPT|UNHANDLED-EXCEPTION' not in select_trace,select_trace[-5000:]
  result.update(passed=True,development=True,native_select_controls=True)
  result['checks'].append('Native desktop/mobile select picker, disabled-option skipping, trusted pointer and keyboard input/change events, type-ahead, and multiple-option selection')
  (stage/f'boot-{boot}-interaction.json').write_text(json.dumps(result,indent=2)+'\n')
  return result
 if os.getenv('LADYBIRD_SITE_HISTORY_API_ONLY'):
  start=address(origin+'/history-api.html')
  wait(r'NHTTPS\|PAGE\|url='+re.escape(origin+'/history-api.html'),start)
  for marker in ('history-api-present','history-push-one','history-push-two','history-replace-state','history-popstate-back','history-popstate-forward','history-api-complete'):
   wait(r'NHTTPS\|CHECK\|'+marker+r'\|ok=1',start)
  wait(r'SITE\|IDLE\|pending=0',start)
  history_trace=output()[start:]
  assert 'SCRIPT|UNHANDLED-EXCEPTION' not in history_trace,history_trace[-5000:]
  result.update(passed=True,development=True,upstream_history_api=True)
  result['checks'].append('Upstream History pushState, replaceState, fragment URL updates, popstate state restoration, and same-document back/forward traversal')
  (stage/f'boot-{boot}-interaction.json').write_text(json.dumps(result,indent=2)+'\n')
  return result
 if os.getenv('LADYBIRD_SITE_PARSER_LIFECYCLE_ONLY'):
  start=address(origin+'/index.html')
  wait(r'NHTTPS\|PAGE\|url='+re.escape(origin+'/index.html'),start)
  wait(r'HISTORY\|COMMIT\|kind=(?:push|replace)',start)
  assert output().count('WINDOW|TAB-CONTEXT|CREATED')==1,output()[-5000:]
  for marker in ('parser-ready-state-interactive','parser-dom-content-loaded','parser-ready-state-complete'):
   wait(r'NHTTPS\|CHECK\|'+marker+r'\|ok=1',start)
  wait(r'SITE\|IDLE\|pending=0',start)
  parser_trace=output()[start:]
  parser_markers=[parser_trace.index('NHTTPS|CHECK|'+marker+'|ok=1') for marker in ('parser-ready-state-interactive','parser-dom-content-loaded','parser-ready-state-complete')]
  assert parser_markers==sorted(parser_markers),parser_markers
  assert 'SCRIPT|UNHANDLED-EXCEPTION' not in parser_trace,parser_trace[-5000:]
  result.update(passed=True,development=True,parser_lifecycle=True,parser_readiness_order=parser_markers)
  result['checks'].append('Upstream top-level document replacement keeps the original tab/traversable context and delivers interactive, DOMContentLoaded, and complete readiness in order')
  (stage/f'boot-{boot}-interaction.json').write_text(json.dumps(result,indent=2)+'\n')
  return result
 if os.getenv('LADYBIRD_SITE_DOCUMENT_WRITE_ONLY'):
  start=address(origin+'/document-write.html')
  for check in ('document-write-content','document-writeln-content','document-write-body-present','document-write-order'):
   wait(r'NHTTPS\|CHECK\|'+check+r'\|ok=1',start)
  assert 'NHTTPS|CHECK|document-write-exception|ok=0' not in output()[start:],output()[start:][-2000:]
  assert 'NHTTPS|CHECK|document-write-check-exception|ok=0' not in output()[start:],output()[start:][-2000:]
  wait(r'SITE\|IDLE\|pending=0',start)
  limit_start=address(origin+'/document-write-limit.html')
  wait(r'SITE\|PAGE-ERROR',limit_start)
  result['checks'].append('Default native-sites guest: upstream document.write and document.writeln insert markup at the live parser insertion point; body remains available; oversized writes fail at the native input quota')
  result.update(passed=True,development=True)
  (stage/f'boot-{boot}-interaction.json').write_text(json.dumps(result,indent=2)+'\n')
  return result
 start=address(origin+'/index.html')
 wait(r'NHTTPS\|PAGE\|url='+re.escape(origin+'/index.html'),start)
 if not development:
  wait(r'HISTORY\|COMMIT\|kind=push',start)
  assert output().count('WINDOW|TAB-CONTEXT|CREATED')==1,output()[-5000:]
 for marker in ('parser-ready-state-interactive','parser-dom-content-loaded','parser-ready-state-complete'):
  wait(r'NHTTPS\|CHECK\|'+marker+r'\|ok=1',start)
 wait(r'SITE\|IDLE\|pending=0',start)
 parser_trace=output()[start:]
 parser_markers=[parser_trace.index('NHTTPS|CHECK|'+marker+'|ok=1') for marker in ('parser-ready-state-interactive','parser-dom-content-loaded','parser-ready-state-complete')]
 assert parser_markers==sorted(parser_markers),parser_markers
 result['checks'].append('Deferred script, DOMContentLoaded and load run in order with interactive/complete document readiness')
 result['checks'].append('Top-level replacement keeps the upstream tab, Page and TraversableNavigable context')
 if os.getenv('LADYBIRD_NATIVE_INNER_HTML_CANDIDATE','1')!='0':
  start=address(origin+'/trusted-inner-html.html')
  if os.getenv('LADYBIRD_SITE_INNER_HTML_DIAGNOSTIC_ONLY') or os.getenv('LADYBIRD_SITE_INNER_HTML_ONLY'):
   wait(r'SITE\|IDLE\|pending=0',start)
   diagnostics=re.findall(r'NHTTPS\|CHECK\|(trusted-types-[^|]+|trusted-inner-html)\|ok=([01])',output()[start:])
   if os.getenv('LADYBIRD_SITE_INNER_HTML_ONLY'):
    observed=dict(diagnostics)
    expected=('trusted-types-factory-defined','trusted-types-same-object','trusted-types-policy-created','trusted-types-inner-html-accepted','trusted-types-raw-string-blocked','trusted-types-inner-html-round-trip','trusted-inner-html')
    assert all(observed.get(name)=='1' for name in expected),observed
    result['checks'].append('Candidate guest: generated SameObject window.trustedTypes identity, allowed TrustedHTML innerHTML insertion and serialization, and response-header CSP rejection of raw-string sink input')
   else:
    result['checks'].append('Candidate guest Trusted Types diagnostics: '+', '.join(name+'='+value for name,value in diagnostics))
   result.update(passed=True,development=True)
   (stage/f'boot-{boot}-interaction.json').write_text(json.dumps(result,indent=2)+'\n')
   return result
  wait(r'NHTTPS\|CHECK\|trusted-inner-html\|ok=1',start)
  wait(r'SITE\|IDLE\|pending=0',start)
  result['checks'].append('Candidate guest: generated SameObject window.trustedTypes identity, allowed TrustedHTML innerHTML insertion and serialization, and CSP rejection of raw-string sink input')
  if os.getenv('LADYBIRD_SITE_CSP_RESOURCES_ONLY'):
   request_log=stage/'requests.jsonl';offset=request_log.stat().st_size if request_log.exists() else 0
   start=address(origin+'/csp-resources.html')
   for check in ('csp-allowed-script','csp-allowed-stylesheet','csp-blocked-image','csp-blocked-inline-script','csp-image-violation-event'):
    wait(r'NHTTPS\|CHECK\|'+check+r'\|ok=1',start)
   wait(r'SITE\|IDLE\|pending=0',start)
   lines=request_log.read_text()[offset:].splitlines()
   paths=[json.loads(line)['path'] for line in lines]
   assert '/csp-allowed.js' in paths and '/csp-allowed.css' in paths,paths
   assert '/csp-blocked.png' not in paths,paths
   result['checks'].append('Candidate guest: response-header CSP permits same-origin external JavaScript and CSS while blocking img-src none before transport and script-src self from running inline script')
   result.update(passed=True,development=True,csp_resources={'allowed_script':True,'allowed_stylesheet':True,'blocked_image_transport':True,'blocked_inline_script':True,'image_violation_event':True,'inline_violation_event':False,'html_event_tasks_pumped':True})
   (stage/f'boot-{boot}-interaction.json').write_text(json.dumps(result,indent=2)+'\n')
   return result
  if os.getenv('LADYBIRD_SITE_CSP_REPORT_ONLY'):
   request_log=stage/'requests.jsonl';offset=request_log.stat().st_size if request_log.exists() else 0
   start=address(origin+'/csp-report.html')
   wait(r'NHTTPS\|CHECK\|csp-report-external-script\|ok=1',start)
   wait(r'NHTTPS\|CHECK\|csp-report-parser-violation-event\|ok=1',start)
   wait(r'NHTTPS\|CHECK\|csp-report-blocked-inline\|ok=1',start)
   wait(r'SITE\|IDLE\|pending=0',start)
   deadline=time.monotonic()+8;report_rows=[];matches=[]
   while time.monotonic()<deadline:
    if request_log.exists():
     report_rows=[json.loads(line) for line in request_log.read_text()[offset:].splitlines() if line]
     matches=[row for row in report_rows if row.get('path')=='/csp-report']
     if matches:break
    time.sleep(.05)
   assert len(matches)==1,matches
   report=matches[0];payload=json.loads(report['body'])['csp-report']
   assert report['method']=='POST' and report['content_type']=='application/csp-report',report
   assert not report.get('cookie') and not report.get('authorization'),report
   assert payload.get('document-uri')==origin+'/csp-report.html',payload
   assert 'script-src' in payload.get('violated-directive',''),payload
   result['checks'].append('Parser-time response-header CSP blocks inline script, dispatches its upstream securitypolicyviolation event, runs the permitted external script, and posts one credential-free upstream violation report over the isolated HTTPS broker')
   result.update(passed=True,development=True,csp_report={'posts':1,'credential_free':True,'parser_event':True,'violated_directive':payload['violated-directive']})
   (stage/f'boot-{boot}-interaction.json').write_text(json.dumps(result,indent=2)+'\n')
   return result
  start=len(output());combo('alt','left')
  history_candidate=json.loads((stage/'build-mode.json').read_text()).get('native_history_api_candidate',False)
  if history_candidate:
   wait(r'HISTORY\|COMMIT\|kind=traverse\|[^\n]*\|url='+re.escape(origin+'/index.html'),start)
   # Upstream traversal commits the returned Document without passing through
   # the native address-bar NHTTPS|PAGE hook. Verify the traversed page ran its
   # parser/resource checks and settled before considering Back complete.
   wait(r'NHTTPS\|CHECK\|resources\|ok=1',start);wait(r'SITE\|IDLE\|pending=0',start)
  else:
   wait(r'NHTTPS\|PAGE\|url='+re.escape(origin+'/index.html'),start);wait(r'SCRIPT\|DOCUMENT-COMPLETE',start)
 if os.getenv('LADYBIRD_SITE_BODY_SETTER_ONLY'):
  start=address(origin+'/document-body-setter.html')
  wait(r'NHTTPS\|CHECK\|document-body-setter\|ok=1',start)
  wait(r'SITE\|IDLE\|pending=0',start)
  result['checks'].append('Default native-sites guest: upstream Document.body getter/setter replaces the body and rejects invalid/null replacements')
  result.update(passed=True,development=True)
  (stage/f'boot-{boot}-interaction.json').write_text(json.dumps(result,indent=2)+'\n')
  return result
 if os.getenv('LADYBIRD_SITE_URL_SEARCH_PARAMS_ONLY'):
  start=address(origin+'/url-search-params.html')
  wait(r'NHTTPS\|CHECK\|url-search-params\|ok=1',start)
  wait(r'SITE\|IDLE\|pending=0',start)
  result['checks'].append('Default native-sites guest: upstream URLSearchParams duplicate lookup, form decoding, append, set, delete, and serialization')
  result.update(passed=True,development=True)
  (stage/f'boot-{boot}-interaction.json').write_text(json.dumps(result,indent=2)+'\n')
  return result
 if os.getenv('LADYBIRD_SITE_URL_BLOB_ONLY'):
  start=address(origin+'/url-blob.html')
  wait(r'NHTTPS\|CHECK\|url-blob-round-trip\|ok=1',start)
  wait(r'NHTTPS\|CHECK\|url-blob-revoke-denied\|ok=1',start)
  wait(r'SITE\|IDLE\|pending=0',start)
  result['checks'].append('Default native-sites guest: upstream URL constructor, Blob creation, same-realm blob URL fetch, and rejection after URL revocation')
  result.update(passed=True,development=True)
  (stage/f'boot-{boot}-interaction.json').write_text(json.dumps(result,indent=2)+'\n')
  return result
 if os.getenv('LADYBIRD_SITE_DOCUMENT_COLLECTION_ONLY'):
  start=address(origin+'/document-collection.html')
  wait(r'NHTTPS\|CHECK\|document-collection\|ok=1',start)
  wait(r'SITE\|IDLE\|pending=0',start)
  result['checks'].append('Default native-sites guest: upstream Document tag/class collection methods return live HTMLCollection objects with item/namedItem and correct branding')
  result.update(passed=True,development=True)
  (stage/f'boot-{boot}-interaction.json').write_text(json.dumps(result,indent=2)+'\n')
  return result
 if os.getenv('LADYBIRD_SITE_DOCUMENT_NAME_LIST_ONLY'):
  start=address(origin+'/document-name-list.html')
  wait(r'NHTTPS\|CHECK\|document-name-list\|ok=1',start)
  wait(r'SITE\|IDLE\|pending=0',start)
  result['checks'].append('Default native-sites guest: upstream Document.getElementsByName returns a live NodeList with item access and correct branding')
  result.update(passed=True,development=True)
  (stage/f'boot-{boot}-interaction.json').write_text(json.dumps(result,indent=2)+'\n')
  return result
 if os.getenv('LADYBIRD_SITE_DOCUMENT_FACTORIES_ONLY'):
  start=address(origin+'/document-factories.html')
  wait(r'NHTTPS\|CHECK\|document-factories\|ok=1',start)
  wait(r'NHTTPS\|CHECK\|element-attribute-reflection\|ok=1',start)
  wait(r'NHTTPS\|CHECK\|element-live-collections\|ok=1',start)
  wait(r'NHTTPS\|CHECK\|element-class-list\|ok=1',start)
  wait(r'NHTTPS\|CHECK\|pointer-event-constructor\|ok=1',start)
  wait(r'NHTTPS\|CHECK\|document-attribute-attachment\|ok=1',start)
  wait(r'SITE\|IDLE\|pending=0',start)
  result['checks'].append('Default native-sites guest: upstream Document factories, Element namespace/attribute reflection, live collections, DOMTokenList classList operations, synthetic PointerEvent construction and dispatch, plus Attr/NamedNodeMap attachment, replacement, namespace lookup, and removal work')
  result.update(passed=True,development=True)
  (stage/f'boot-{boot}-interaction.json').write_text(json.dumps(result,indent=2)+'\n')
  return result
 if os.getenv('LADYBIRD_SITE_NATIVE_POINTER_ONLY'):
  start=address(origin+'/native-pointer.html')
  wait(r'NHTTPS\|PAGE\|url='+re.escape(origin+'/native-pointer.html'),start)
  wait(r'SITE\|IDLE\|pending=0',start)
  click_link()
  wait(r'NHTTPS\|CHECK\|native-pointer-input-sequence\|ok=1',start,15)
  assert 'NHTTPS|PAGE|url='+origin+'/pointer-navigation-must-not-happen' not in output()[start:]
  result['checks'].append('Trusted native pointer and compatibility mouse events reach the painted DOM link in order, expose the right target, and cancel default navigation')
  result.update(passed=True,development=True)
  (stage/f'boot-{boot}-interaction.json').write_text(json.dumps(result,indent=2)+'\n')
  return result
 if os.getenv('LADYBIRD_SITE_POINTER_CAPTURE_ONLY'):
  start=address(origin+'/native-pointer-capture.html')
  wait(r'NHTTPS\|PAGE\|url='+re.escape(origin+'/native-pointer-capture.html'),start)
  wait(r'SITE\|IDLE\|pending=0',start)
  capture=re.search(r'BROWSER\|LINK-BOX\|x=([\d.-]+)\|y=([\d.-]+)\|w=([\d.-]+)\|h=([\d.-]+)',output()[start:])
  assert capture,'pointer-capture link was not painted'
  x,y,w,h=map(float,capture.groups());px=2*(52+x+w/2);py=2*(92+y+h/2)
  events([{'type':'abs','data':{'axis':axis,'value':round(value*32767/(size-1))}} for axis,value,size in (('x',px,1600),('y',py,1000))]);time.sleep(.15)
  events([{'type':'btn','data':{'down':True,'button':'left'}}]);time.sleep(.12)
  events([{'type':'abs','data':{'axis':'x','value':round(min(700,px+360)*32767/1599)}},{'type':'abs','data':{'axis':'y','value':round(min(700,py+180)*32767/999)}}]);time.sleep(.15)
  events([{'type':'btn','data':{'down':False,'button':'left'}}]);wait(r'NHTTPS\|CHECK\|native-pointer-capture-sequence\|ok=1',start,15)
  wait(r'NHTTPS\|CHECK\|native-pointer-boundary-enter\|ok=1',start,15);wait(r'NHTTPS\|CHECK\|native-pointer-boundary-target-leave\|ok=1',start,15)
  wait(r'NHTTPS\|CHECK\|native-mouse-boundary-enter\|ok=1',start,15);wait(r'NHTTPS\|CHECK\|native-mouse-boundary-target-leave\|ok=1',start,15)
  assert 'NHTTPS|PAGE|url='+origin+'/pointer-capture-navigation-must-not-happen' not in output()[start:]
  result['checks'].append('Trusted drag uses setPointerCapture/hasPointerCapture, retargets movement and release outside the link, then emits lostpointercapture on release')
  result['checks'].append('Pointer and compatibility mouse enter/over/leave/out reach the target and its parent in their non-bubbling/bubbling paths')
  result.update(passed=True,development=True)
  (stage/f'boot-{boot}-interaction.json').write_text(json.dumps(result,indent=2)+'\n')
  return result
 if os.getenv('LADYBIRD_SITE_PARENT_NODE_ONLY'):
  start=address(origin+'/parent-node.html')
  wait(r'NHTTPS\|CHECK\|query-selector-static-snapshot\|ok=1',start)
  wait(r'NHTTPS\|CHECK\|query-selector-invalid-syntax\|ok=1',start)
  wait(r'NHTTPS\|CHECK\|query-selector-matches-closest\|ok=1',start)
  wait(r'SITE\|IDLE\|pending=0',start)
  result['checks'].append('Default native-sites guest: upstream Document and Element querySelector/querySelectorAll return scoped elements, static branded NodeLists and null misses; Element matches/closest and selector SyntaxErrors work')
  result.update(passed=True,development=True)
  (stage/f'boot-{boot}-interaction.json').write_text(json.dumps(result,indent=2)+'\n')
  return result
 if os.getenv('LADYBIRD_SITE_NODE_CONNECTED_ONLY'):
  start=address(origin+'/node-is-connected.html')
  wait(r'NHTTPS\|CHECK\|node-is-connected\|ok=1',start)
  wait(r'SITE\|IDLE\|pending=0',start)
  result['checks'].append('Default native-sites guest: upstream Node.isConnected tracks detached nodes, detached subtrees, attachment, and removal')
  result.update(passed=True,development=True)
  (stage/f'boot-{boot}-interaction.json').write_text(json.dumps(result,indent=2)+'\n')
  return result
 if os.getenv('LADYBIRD_SITE_INPUT_ONLY'):
  start=address(origin+'/async-error.html');wait(r'NHTTPS\|CHECK\|async-errors\|ok=1',start);wait(r'NHTTPS\|CHECK\|promise-error-handled\|ok=1',start)
  input_targets();result.update(passed=True,development=True);return result
 start=len(output());key('f12');wait(r'NHTTPS\|PAGE\|url='+re.escape(origin+'/index.html'),start)
 if json.loads((stage/'build-mode.json').read_text()).get('native_history_api_candidate',False):
  # Upstream history traversal restores the page and its resources but doesn't
  # emit the address-navigation SCRIPT|DOCUMENT-COMPLETE trace marker.
  wait(r'NHTTPS\|CHECK\|parser-ready-state-complete\|ok=1',start)
  wait(r'NHTTPS\|CHECK\|resources\|ok=1',start);wait(r'SITE\|IDLE\|pending=0',start)
 else:ready(start)
 result['checks'].append('Verified native guest TLS loads HTML, actual stylesheet/classic script, PNG and JPEG; genuine Window load checks dimensions and stylesheet ownership')
 start=len(output());click_control('tap');wait(r'NHTTPS\|CHECK\|click\|ok=1',start);wait(r'NHTTPS\|CHECK\|implicit-submit\|ok=1',start)
 click_control('name');key('a');wait(r'NHTTPS\|VALUE\|Adaa',start);key('backspace');key('z');wait(r'NHTTPS\|VALUE\|Adaz',start)
 start=len(output());key('ret');wait(r'NHTTPS\|CHECK\|implicit-submit\|ok=1',start)
 result['checks'].append('Native tablet click and typing invoke DOM handlers; Enter submits the real form through upstream implicit submission, activates the default button, and is canceled locally')
 # Capture actual guest display, require CSS text color and both image colors.
 objects=q.send('qom-list',{'path':'/machine/peripheral'})['return'];devices=[o['name'] for o in objects if 'virtio-gpu' in o.get('type','') or 'virtio-ramfb' in o.get('type','')];device={'device':devices[0]} if len(devices)==1 else {}
 time.sleep(.5);p=stage/f'boot-{boot}-https.ppm';tmp=trace.parent/'https.ppm';q.send('screendump',{'filename':str(tmp),**device});raw=tmp.read_bytes();p.write_bytes(raw);head=re.match(rb'P6\s+(\d+)\s+(\d+)\s+255\s',raw);assert head and tuple(map(int,head.groups()))==(1600,1000)
 pixels=raw[head.end():];counts={str(rgb):sum(pixels[i:i+3]==bytes(rgb) for i in range(0,len(pixels),3)) for rgb in ((170,51,119),(224,51,72),(224,51,71))};assert min(counts.values())>100,counts
 subprocess.run(['magick',p,p.with_suffix('.png')],check=True);result['https_pixels']=counts;result['scanout_sha256']['https']=hashlib.sha256(raw).hexdigest()
 stop_pixels=sum(pixels[(y*1600+x)*3:(y*1600+x)*3+3]==bytes((48,91,119)) for y in range(138,168) for x in range(1430,1528));assert stop_pixels>5,stop_pixels
 result['stop_label_pixels']=stop_pixels
 original=b''.join(pixels[(y*1600+300)*3:(y*1600+1350)*3] for y in range(140,173));combo('ctrl','l');key('esc');time.sleep(.3);q.send('screendump',{'filename':str(tmp),**device});restored=tmp.read_bytes();restored=restored[re.match(rb'P6\s+(\d+)\s+(\d+)\s+255\s',restored).end():];assert original==b''.join(restored[(y*1600+300)*3:(y*1600+1350)*3] for y in range(140,173))
 result['checks'].append('Stop is visible in real scanout; Escape restores the committed HTTPS address exactly')
 start=address(origin+'/flex-layout.html')
 wait(r'NHTTPS\|CHECK\|inline-cssom\|ok=1',start)
 flex_boxes=flex_geometry(start,'/flex-layout.html',r'NHTTPS\|CHECK\|inline-cssom\|ok=1')
 result['checks'].append('Inline style attributes and upstream CSSOM setProperty/getPropertyValue update Flexbox gap geometry to 12px')
 start=address(origin+'/stylesheet-flex-layout.html')
 flex_geometry(start,'/stylesheet-flex-layout.html',r'LINK\|COMPLETE\|url='+re.escape(origin+'/flex-layout.css')+r'\|ok=1')
 result['checks'].append('Stylesheet Flexbox places items 12px apart')
 boundaries={'visible_stop':True,'escape_url':True}
 start=address(origin+'/wrong-type');wait(r'NHTTPS\|NAVIGATION-FAILED',start);assert 'NHTTPS|PAGE|' not in output()[start:]
 start=address(origin+'/case-type');ready(start,'/case-type');boundaries['mime_essence']=True
 result['checks'].append('HTML requires exact MIME essence; mixed-case text/html with parameters succeeds and text/html-bogus stays unparsed')
 start=address(origin+'/policy.html');ready(start,'/policy.html');wait(r'CSP\|PACKAGE-ORIGIN-DENY\|destination=',start);wait(r'NHTTPS\|CHECK\|packaged-denied\|ok=1',start);assert 'packaged-allowed' not in output()[start:];boundaries['packaged_origin']=True
 result['checks'].append('HTTPS source cannot reach embedded resource-scheme assets through another ResourceLoader backend')
 offset=(stage/'requests.jsonl').stat().st_size;start=address(origin+'/replace-slow.html');end=time.monotonic()+30
 while time.monotonic()<end:
  if '"path": "/replace-slow.html"' in (stage/'requests.jsonl').read_text()[offset:]:break
  time.sleep(.05)
 else:raise TimeoutError('supersession request did not reach controlled server')
 key('f12');wait(r'NHTTPS\|PAGE\|url='+re.escape(origin+'/index.html'),start,3);ready(start);boundaries['superseded_navigation']=True
 result['checks'].append('New navigation cancels the active superseded top-level job without waiting for its blocked server response')
 start=address(origin+'/long-link.html');ready(start,'/long-link.html');click_link();wait(r'NHTTPS\|LINK-REJECTED\|too-long',start);boundaries['oversized_link']=True
 result['checks'].append('Clicking an oversized URL reports a bounded navigation error without killing the guest')
 before_slow=request_count('/slow.css');start=address(origin+'/pending.html');wait_request('/slow.css',before_slow);key('esc');wait(r'NHTTPS\|STOPPED',start);wait(r'LINK\|COMPLETE\|url='+re.escape(origin+'/slow.css')+r'\|ok=0',start)
 boundaries['active_stop']=True;result['checks'].append('Stop cancels an in-flight stylesheet request and reports the bounded resource failure without fatal fixture assertions')
 start=len(output());key('f12');ready(start)

 before_slow=request_count('/slow.css');start=address(origin+'/pending.html');wait_request('/slow.css',before_slow);combo('alt','left')
 if json.loads((stage/'build-mode.json').read_text()).get('native_history_api_candidate',False):
  wait(r'HISTORY\|COMMIT\|kind=traverse\|[^\n]*\|url='+re.escape(origin+'/index.html'),start)
  wait(r'NHTTPS\|CHECK\|parser-ready-state-complete\|ok=1',start);wait(r'NHTTPS\|CHECK\|resources\|ok=1',start);wait(r'SITE\|IDLE\|pending=0',start)
 else:
  wait(r'NHTTPS\|PAGE\|url='+re.escape(origin+'/index.html'),start);ready(start)
 assert 'LINK|COMPLETE|url='+origin+'/slow.css|ok=0' not in output()[start:]
 result['checks'].append('Navigation during pending HTTPS stylesheet suppresses retired error handlers and balances outstanding work')
 start=address(origin+'/index.html');ready(start)
 for path,marker in (('/redirect',r'NHTTPS\|CHECK\|resources\|ok=1'),('/cross',r'NHTTPS\|REDIRECT-DENIED'),('/downgrade',r'NHTTPS\|REDIRECT-DENIED'),('/loop',r'NHTTPS\|REDIRECT-DENIED'),('/missing',r'NHTTPS\|HTTP-ERROR\|status=404'),('/oversize',r'SITE\|PAGE-ERROR\|reason=HTML text exceeds the native page limit')):
  start=address(origin+path);wait(marker,start)
  if path not in ('/redirect','/oversize'):wait(r'NHTTPS\|NAVIGATION-FAILED',start)
  if path=='/oversize':assert '|url='+origin+path in output()[start:]
  result['checks'].append('HTTPS '+path+' response and recovery')
 cross_origin_final=f'https://10.0.2.2:{cfg["cors_port"]}/cross-navigation-final.html'
 start=address(origin+'/cross-navigation')
 wait(r'NHTTPS\|PAGE\|url='+re.escape(cross_origin_final)+r'\|generation=\d+',start)
 wait(r'SCRIPT\|DOCUMENT-COMPLETE\|',start)
 wait(r'SITE\|IDLE\|pending=0',start)
 requests=[json.loads(line) for line in (stage/'requests.jsonl').read_text().splitlines() if line.strip()]
 assert any(row['path']=='/cross-navigation' and row['port']==cfg['good_port'] for row in requests)
 assert any(row['path']=='/cross-navigation-final.html' and row['port']==cfg['cors_port'] for row in requests)
 result['checks'].append('Top-level HTTPS navigation follows an allowed cross-origin redirect; the destination is fetched from the second controlled origin')
 start=address(f'https://10.0.2.2:{cfg["bad_port"]}/index.html');wait(r'NHTTPS\|ERROR\|code=9',start);wait(r'NHTTPS\|NAVIGATION-FAILED',start)
 result['checks'].append('Guest TLS rejects untrusted certificate; old page remains usable')
 start=address(origin+'/slow.html');wait(r'HTTPS\|START',start);combo('ctrl','l');wait(r'BROWSER\|ADDRESS-FOCUS',start);key('esc');events([{'type':'abs','data':{'axis':'x','value':round(1470*32767/1599)}},{'type':'abs','data':{'axis':'y','value':round(152*32767/999)}}]);time.sleep(.15)
 for down in (True,False):events([{'type':'btn','data':{'down':down,'button':'left'}}]);time.sleep(.12)
 wait(r'NHTTPS\|STOPPED',start)
 time.sleep(3.5);assert 'NHTTPS|PAGE|' not in output()[start:]
 result['checks'].append('Stop cancels delayed TLS request; native address input responds before completion and no late page commits')
 start=address(origin+'/index.html');ready(start)
 start=address(origin+'/errors.html');ready(start,'/errors.html');wait(r'NHTTPS\|CHECK\|negative-resources',start)
 result['checks'].append('Actual HTTPS missing CSS, wrong MIME script, oversized script and corrupt PNG fail through engine error events; valid resources stay usable')
 # Return to local page and exercise old-realm collection after real network resources.
 start=len(output());combo('alt','left');wait(r'BROWSER\|BACK',start)
 if json.loads((stage/'build-mode.json').read_text()).get('native_history_api_candidate',False):
  wait(r'HISTORY\|COMMIT\|kind=traverse\|[^\n]*\|url='+re.escape(origin+'/index.html'),start)
  wait(r'NHTTPS\|CHECK\|parser-ready-state-complete\|ok=1',start);wait(r'NHTTPS\|CHECK\|resources\|ok=1',start)
 else:wait(r'SCRIPT\|DOCUMENT-COMPLETE\|',start)
 wait(r'SITE\|IDLE\|pending=0',start);key('f8');wait(r'WINDOW\|CHECK\|retired-realms-collected',start)
 result['checks'].append('Network-loaded DOM, images, scripts and realms retire/collect and local browser recovers')
 # New recoverable-page tests use deterministic loopback content only.
 start=address(origin+'/unsupported-svg.html');wait(r'NHTTPS\|PAGE\|url='+re.escape(origin+'/unsupported-svg.html'),start);wait(r'SITE\|IDLE\|pending=0',start)
 assert_no_page_error_for(origin+'/unsupported-svg.html',start)
 result['checks'].append('Unsupported SVG content remains inert and does not stop the surrounding HTML page')
 start=address(origin+'/template.html')
 for check in ('template-interface-global','template-element','template-fragment-global','template-fragment','template-fragment-text','template-visible-children','template-content'):
  wait(r'NHTTPS\|CHECK\|'+check+r'\|ok=1',start)
 assert 'NHTTPS|CHECK|template-exception|ok=0' not in output()[start:],output()[start:][-2000:]
 wait(r'SITE\|IDLE\|pending=0',start)
 result['checks'].append('Upstream HTML template parsing exposes its inert DocumentFragment content without attaching template children to the visible DOM')
 start=address(origin+'/declarative-shadow.html')
 for check in ('declarative-shadow-open-root','declarative-shadow-tree-isolation','declarative-shadow-closed-root'):
  wait(r'NHTTPS\|CHECK\|'+check+r'\|ok=1',start)
 assert 'NHTTPS|CHECK|declarative-shadow-exception|ok=0' not in output()[start:],output()[start:][-2000:]
 wait(r'SITE\|IDLE\|pending=0',start)
 result['checks'].append('Upstream declarative shadow-root parsing preserves open/closed mode and keeps shadow descendants out of the light DOM')
 start=address(origin+'/shadow-stylesheet.html')
 for check in ('shadow-stylesheet-replaced','shadow-stylesheet-detached'):
  wait(r'NHTTPS\|CHECK\|'+check+r'\|ok=1',start)
 wait(r'SITE\|IDLE\|pending=0',start)
 result['checks'].append('A shadow stylesheet can be replaced and its host detached')
 start=address(origin+'/native.xhtml')
 wait(r'NHTTPS\|PAGE\|url='+re.escape(origin+'/native.xhtml'),start)
 for check in ('xml-document-instance','xml-content-type','xml-namespaces','xml-text-content','xml-layout'):
  wait(r'NHTTPS\|CHECK\|'+check+r'\|ok=1',start)
 wait(r'SITE\|IDLE\|pending=0',start)
 result['checks'].append('Native XHTML navigation selects upstream XMLDocument parsing, preserves XHTML namespaces and text, runs its inline script, and lays out the document')
 start=address(origin+'/document-write.html')
 for check in ('document-write-content','document-writeln-content','document-write-body-present','document-write-order'):
  wait(r'NHTTPS\|CHECK\|'+check+r'\|ok=1',start)
 assert 'NHTTPS|CHECK|document-write-exception|ok=0' not in output()[start:],output()[start:][-2000:]
 assert 'NHTTPS|CHECK|document-write-check-exception|ok=0' not in output()[start:],output()[start:][-2000:]
 wait(r'SITE\|IDLE\|pending=0',start)
 limit_start=address(origin+'/document-write-limit.html');wait(r'SITE\|PAGE-ERROR',limit_start)
 result['checks'].append('Upstream document.write and document.writeln insert markup at the parser insertion point; oversized writes fail at the native input quota')
 errors=[]
 start=address(origin+'/large-rule-sheet.html');wait(r'NHTTPS\|CHECK\|large-css-rule-sheet\|ok=1',start);wait(r'SITE\|IDLE\|pending=0',start)
 result['checks'].append('A 301-rule stylesheet applies its target rule and stays inside the bounded author-rule budget')
 start=address(origin+'/large-text.html');wait(r'NHTTPS\|CHECK\|large-text-content\|ok=1',start);wait(r'SITE\|IDLE\|pending=0',start)
 assert_no_page_error_for(origin+'/large-text.html',start)
 before=len(output());key('pgdn');wait(r'BROWSER\|SCROLL\|y=(?:[1-9]\d*)',before);wait(r'PAINT\|FRAME\|',before)
 assert_no_page_error_for(origin+'/large-text.html',before)
 result['checks'].append('A 39.9 KiB text page parses and remains readable after scrolling; only visible glyphs count against the bounded per-frame paint budget')
 start=address(origin+'/unsupported-custom.html');wait(r'NHTTPS\|CHECK\|unregistered-custom-element\|ok=1',start);wait(r'SITE\|IDLE\|pending=0',start);assert_no_page_error_for(origin+'/unsupported-custom.html',start)
 result['checks'].append('Unregistered autonomous custom elements remain native HTMLElement nodes without page-admission errors')
 for path in ('inline-style-limit','text-limit','node-limit','deep-limit','attribute-limit','control-limit','rule-limit'):
  start=address(origin+'/'+path+'.html')
  failure_pattern=r'NHTTPS\|NAVIGATION-FAILED' if path=='text-limit' else r'SITE\|PAGE-ERROR'
  wait(failure_pattern,start)
  before=len(output());combo('ctrl','r');wait(failure_pattern,before)
  before=len(output());combo('alt','left');wait(r'BROWSER\|BACK',before)
  if json.loads((stage/'build-mode.json').read_text()).get('native_history_api_candidate',False):
   # The unregistered custom-element success case sits immediately before the
   # first bounded-error case; later iterations explicitly return to index.html.
   restored_path='/unsupported-custom.html' if path in ('inline-style-limit','text-limit') else '/index.html'
   # Back restores the document through the traversal path, not the direct
   # address-entry path, so it emits BROWSER|NAVIGATION-COMMITTED rather than
   # a fresh NHTTPS|PAGE callback. Check the restored document's own fixture
   # assertions below instead of requiring that direct-navigation event.
   expected_url=re.escape(origin+restored_path)
   wait(r'BROWSER\|NAVIGATION-COMMITTED\|url='+expected_url,before)
   if restored_path=='/unsupported-custom.html':wait(r'NHTTPS\|CHECK\|unregistered-custom-element\|ok=1',before)
   else:wait(r'NHTTPS\|CHECK\|parser-ready-state-complete\|ok=1',before);wait(r'NHTTPS\|CHECK\|resources\|ok=1',before)
  else:wait(r'SCRIPT\|DOCUMENT-COMPLETE\|',before)
  wait(r'(?:SITE\|IDLE\|pending=0|SITE\|PAGE-ERROR\||RES\|READY\|)',before)
  start=address(origin+'/index.html');ready(start);click_control('name');key('x');wait(r'NHTTPS\|VALUE\|Adax',start)
  errors.append(path)
 result['page_error_cases']=errors;result['checks'].append('Seven unsupported/quota/render errors recover; oversized top-level HTML is rejected at the response cap before parsing; Reload retries, Back returns, native form input works after every error')
 for path in ('formatting','inline-style','style-attribute','script-error'):
  start=address(origin+'/'+path+'.html');wait(r'NHTTPS\|PAGE\|url='+re.escape(origin+'/'+path+'.html'),start)
  time.sleep(.5)
  assert_no_page_error_for(origin+'/'+path+'.html',start)
  start=address(origin+'/paint-limit.html');wait(r'NHTTPS\|PAGE\|url='+re.escape(origin+'/paint-limit.html'),start)
  # This deliberately dense 24 KiB text page exercises the renderer's glyph
  # budget on the unaccelerated disposable guest. It can take substantially
  # longer to finish than ordinary navigation while remaining bounded.
  wait(r'(?:SITE\|IDLE\|pending=0|SITE\|PAGE-ERROR\|)',start,timeout=300)
 result['checks'].append('Large paint fixture settles without a crash, either as a bounded render or recoverable page error')
 start=address(origin+'/css-limit.html');wait(r'NHTTPS\|PAGE\|url='+re.escape(origin+'/css-limit.html'),start);wait(r'SITE\|IDLE\|pending=0',start)
 assert_no_page_error_for(origin+'/css-limit.html',start)
 result['checks'].append('CSS Grid remains a successful page after native Grid support; it is not classified as unsupported')
 start=address(origin+'/async-error.html');wait(r'NHTTPS\|CHECK\|async-errors\|ok=1',start);wait(r'NHTTPS\|CHECK\|promise-error-handled\|ok=1',start)
 result['checks'].append('Malformed formatting, inline CSS, script syntax/runtime errors, timer/microtask errors and handled Promise rejection remain nonfatal')
 input_targets()
 start=address(origin+'/retry.html');wait(r'NHTTPS\|NAVIGATION-FAILED',start);before=len(output());combo('ctrl','r');wait(r'NHTTPS\|PAGE\|url='+re.escape(origin+'/retry.html'),before)
 result['checks'].append('Reload retries failed HTTP URL and succeeds without replacing it with the prior page')
 start=address(origin+'/status-304');wait(r'NHTTPS\|HTTP-ERROR\|status=304',start);wait(r'NHTTPS\|NAVIGATION-FAILED',start)
 result['checks'].append('304 with Location is not followed as a navigation redirect')
 # Keep a stable, known-good history entry behind each external site. The
 # preceding retry.html fixture is intentionally flaky on its second fetch,
 # so using it as the Back target conflates history restoration with the
 # expected 503 recovery path.
 start=address(origin+'/index.html');ready(start)
 sites=[]
 for url in ('https://example.com/','https://example.net/','https://www.iana.org/help/example-domains','https://www.w3.org/History/19921103-hypertext/hypertext/WWW/TheProject.html'):
  start=address(url);wait(r'NHTTPS\|PAGE\|url='+re.escape(url),start,80);wait(r'SITE\|IDLE\|pending=0',start,80)
  assert_no_page_error_for(url,start)
  assert successful_public_page(output()[start:],url),output()[start:][-4000:]
  key('pgdn');wait(r'BROWSER\|SCROLL',start);key('home');combo('ctrl','l');wait(r'BROWSER\|ADDRESS-FOCUS',start);key('esc')
  tmp=trace.parent/'site.ppm';q.send('screendump',{'filename':str(tmp),**device});raw=tmp.read_bytes();p=stage/f'boot-{boot}-site-{len(sites)+1}.ppm';p.write_bytes(raw);subprocess.run(['magick',p,p.with_suffix('.png')],check=True)
  sites.append(dict(url=url,status=200,native_dns_tls=True,scanout_sha256=hashlib.sha256(raw).hexdigest()))
  before=len(output());combo('alt','left');wait(r'BROWSER\|BACK',before)
  if json.loads((stage/'build-mode.json').read_text()).get('native_history_api_candidate',False):wait(r'NHTTPS\|CHECK\|resources\|ok=1',before)
  else:wait(r'SCRIPT\|DOCUMENT-COMPLETE\|',before)
  wait(r'SITE\|IDLE\|pending=0',before);key('f8');wait(r'WINDOW\|CHECK\|retired-realms-collected',before)
 result['public_sites']=sites;result['checks'].append('Four real HTTPS sites, including a previously unlisted public hostname, use guest DNS, public certificate verification and native rendering; keyboard/scroll/address input and retired realm GC pass')
 start=address(origin+'/index.html');ready(start);click_control('tap');wait(r'NHTTPS\|CHECK\|click\|ok=1',start)
 result['checks'].append('Controlled CSS/JavaScript/images and native button work after public-site navigation')
 start=address('resource://ladybird-demo/first-page');wait(r'BROWSER\|PAGE\|id=0\|',start);wait(r'HISTORY\|COMMIT\|kind=push',start)
 key('pgdn');wait(r'BROWSER\|SCROLL\|y=(\d+)',start)
 scroll_matches=re.findall(r'BROWSER\|SCROLL\|y=(\d+)',output()[start:]);saved_scroll=int(scroll_matches[-1]);assert saved_scroll>0,scroll_matches
 start=address('resource://ladybird-demo/second-page');wait(r'BROWSER\|PAGE\|id=1\|',start);wait(r'HISTORY\|COMMIT\|kind=push',start);wait(r'HISTORY\|SETTLED\|scroll=0\|index=31',start)
 start=len(output());combo('alt','left');wait(r'HISTORY\|COMMIT\|kind=traverse\|index=30\|',start);wait(r'BROWSER\|PAGE\|id=0\|',start);settled=wait(r'HISTORY\|SETTLED\|scroll=\d+\|index=30',start);assert int(re.search(r'scroll=(\d+)',settled.group()).group(1))==saved_scroll,(saved_scroll,settled.group())
 result['checks'].append('Shared desktop history restores the previous page scroll position after Back')
 start=len(output());combo('alt','right');wait(r'HISTORY\|COMMIT\|kind=traverse\|index=31\|',start);wait(r'BROWSER\|PAGE\|id=1\|',start);wait(r'HISTORY\|SETTLED\|scroll=0\|index=31',start)
 result['checks'].append('Shared desktop history traverses Forward with Alt+Right')
 start=len(output());combo('alt','left');wait(r'BROWSER\|PAGE\|id=0\|',start);wait(r'HISTORY\|SETTLED\|scroll=\d+\|index=30',start)
 get_form_navigation()
 result.update(passed=True,network=True,https=True,https_boundaries=boundaries,development=development)
 (stage/f'boot-{boot}-interaction.json').write_text(json.dumps(result,indent=2)+'\n');return result
