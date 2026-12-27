# SPDX-License-Identifier: BSD-2-Clause
"""Actual VirtIO interaction, real declaration objects and native scanout."""
import hashlib,importlib.util,json,os,re,subprocess,time
from prepare import HISTORY_SOURCE
import history_exercise as history
from frame_sync import frame_pattern
from input_keys import keys_for_character

def exercise(q,trace,stage,boot,*args):
 review_case=os.getenv('LADYBIRD_INLINE_REVIEW_CASE');short=bool(os.getenv('LADYBIRD_INLINE_ONLY') or review_case)
 result=dict(passed=False,development=short,checks=[],scanout_sha256={},history={},focus={}) if short else history.exercise(q,trace,stage,boot,*args)
 result['passed']=False;result['inline_style']={}
 cfg=json.loads((stage/'fixture.json').read_text());origin=f'https://10.0.2.2:{cfg["good_port"]}'
 def output():
  text=trace.read_text(errors='replace') if trace.exists() else ''
  assert not any(x in text for x in ('LADYBIRD|FAIL|','MON|ERROR','VMFault','WINDOW|STALE-CALLBACK|FAIL','SCRIPT|OLD-DOCUMENT-EVAL','SCRIPT|JS-ASSERT-ERROR')),text[-3000:]
  failed_inline=re.findall(r'NHTTPS\|CHECK\|(inline-[^|\r\n]+)\|ok=0',text)
  assert set(failed_inline)<={'inline-sink-guard'},(failed_inline,text[-3000:])
  return text
 def wait(pattern,start=0,timeout=55):
  end=time.monotonic()+timeout
  while time.monotonic()<end:
   m=re.search(pattern,output()[start:])
   if m:return m
   time.sleep(.06)
  raise TimeoutError(pattern+': '+output()[-3500:])
 def keys(names):q.send('input-send-event',{'events':[{'type':'key','data':{'down':down,'key':{'type':'qcode','data':name}}} for down,items in ((True,names),(False,names[::-1])) for name in items]})
 def address(path):
  start=len(output());keys(['ctrl','l']);wait(r'BROWSER\|ADDRESS-FOCUS',start)
  for c in path if '://' in path else origin+path:keys(keys_for_character(c));time.sleep(.015)
  keys(['ret']);return start
 def settled(start):
  m=wait(r'HISTORY\|SETTLED\|',start);wait(frame_pattern(),start+m.end())
 def load(path):
  start=address(path);settled(start);return start
 def click_control(name):
  boxes=re.findall(r'FORMS\|BOX\|id='+re.escape(name)+r'\|x=([\d.-]+)\|y=([\d.-]+)\|w=([\d.-]+)\|h=([\d.-]+)',output());assert boxes,name
  x,y,w,h=map(float,boxes[-1]);assert y+h<=346,(name,y,h)
  x=52+x+min(w/2,40);y=92+y+h/2;start=len(output())
  q.send('input-send-event',{'events':[{'type':'abs','data':{'axis':axis,'value':round(value*32767/(size-1))}} for axis,value,size in (('x',x*2,1600),('y',y*2,1000))]});time.sleep(.07)
  for down in (True,False):q.send('input-send-event',{'events':[{'type':'btn','data':{'down':down,'button':'left'}}]});time.sleep(.06)
  return start
 def snapshot(name,rgb=None,width=None,height=None,absent=False):
  objects=q.send('qom-list',{'path':'/machine/peripheral'})['return'];devices=[x['name'] for x in objects if 'virtio-gpu' in x.get('type','') or 'virtio-ramfb' in x.get('type','')];device={'device':devices[0]} if len(devices)==1 else {}
  temporary=trace.parent/'inline.ppm';q.send('screendump',{'filename':str(temporary),**device});raw=temporary.read_bytes();head=re.match(rb'P6\s+(\d+)\s+(\d+)\s+255\s',raw);assert head and tuple(map(int,head.groups()))==(1600,1000)
  path=stage/f'boot-{boot}-{name}.ppm';path.write_bytes(raw);subprocess.run(['magick',str(path),str(path.with_suffix('.png'))],check=True,timeout=20);result['scanout_sha256'][name]=hashlib.sha256(raw).hexdigest()
  if rgb is not None:
   pixels=raw[head.end():];color=bytes.fromhex(rgb);points=[(x,y) for y in range(184,876) for x in range(104,1496) if pixels[(y*1600+x)*3:(y*1600+x)*3+3]==color]
   if absent:assert not points,(name,len(points))
   else:
    assert points,(name,'no expected color');actual=(max(x for x,y in points)-min(x for x,y in points)+1,max(y for x,y in points)-min(y for x,y in points)+1)
    assert abs(actual[0]-width*2)<=1 and abs(actual[1]-height*2)<=1,(name,actual,width,height)
    assert len(points)>width*height*2,(name,'expected rectangle mostly missing',len(points))
 def geometry(start,width,height,background,color):
  m=wait(r'INLINE\|BOX\|w='+str(width)+r'\|h='+str(height)+r'\|background=ff'+background+r'\|color=ff'+color,start)
  wait(r'INLINE\|CHILD\|color=ff'+color,start)
  wait(frame_pattern(),start+m.end())
 def phase(label,width=None,height=None,background=None,color=None,absent=False,unchanged=False):
  start=click_control('action');m=wait(r'NHTTPS\|CHECK\|inline-'+label+r'\|ok=1',start)
  if not absent and not unchanged:geometry(start,width,height,background,color)
  else:wait(frame_pattern(),start+m.end())
  snapshot('inline-'+label,background,width,height,absent)
  result['inline_style'][label]=True
 def review_tests(only=None):
  cases=[only] if only else ['box','roundtrip','depth-attribute','depth-css-text','depth-value','depth-stylesheet','depth-literals']
  for case in cases:
   start=load('/review-'+case+'.html')
   if case=='box':
    wait(r'NHTTPS\|CHECK\|inline-review-box-attribute\|ok=1',start);geometry(start,100,46,'123abc','ffffff');snapshot('inline-box-attribute','123abc',100,46)
    start=click_control('action');wait(r'NHTTPS\|CHECK\|inline-review-box-updated\|ok=1',start);geometry(start,100,51,'123abc','ffffff');snapshot('inline-box-updated','123abc',100,51)
    start=click_control('action');wait(r'NHTTPS\|CHECK\|inline-review-box-css-text\|ok=1',start);geometry(start,110,55,'123abc','ffffff');snapshot('inline-box-css-text','123abc',110,55)
    result['inline_style']['box_model_routes']=True;result['checks'].append('Attribute, CSSOM setters/named accessors and cssText share real padding/border box geometry')
   elif case=='roundtrip':
    wait(r'NHTTPS\|CHECK\|inline-review-roundtrip\|ok=1',start);geometry(start,118,54,'225588','ffffff');snapshot('inline-roundtrip','225588',118,54);result['inline_style']['shorthand_roundtrip']=True;result['checks'].append('Upstream serialized margins, padding and borders round-trip with values and priorities')
   elif case=='depth-literals':
    wait(r'NHTTPS\|CHECK\|inline-review-depth-literals\|ok=1',start);assert 'SITE|PAGE-ERROR' not in output()[start:];snapshot('inline-depth-literals','cc3344',120,80);result['inline_style']['depth_literals']=True;result['checks'].append('CSS strings/comments containing parentheses remain valid under component-depth guard')
   else:
    wait(r'SITE\|PAGE-ERROR\|reason=CSS nesting exceeds native limit',start);snapshot('inline-'+case)
    recovery=load('/inline-static.html');wait(r'NHTTPS\|CHECK\|inline-static\|ok=1',recovery)
    result['inline_style'][case.replace('-','_')]=True;result['checks'].append('Recoverable CSS component-depth rejection: '+case)
 wait(r'HISTORY\|SETTLED')
 if review_case:
  review_tests(review_case);result['passed']=True;return result
 start=load('/inline-static.html')
 assert 'SITE|PAGE-ERROR' not in output()[start:],output()[-2000:]
 wait(r'NHTTPS\|CHECK\|inline-static\|ok=1',start);snapshot('inline-static','cc3344',220,80);result['inline_style']['static_attribute']=True;result['checks'].append('Static upstream inline style paints real dimensions and color')
 start=load('/inline.html');wait(r'NHTTPS\|CHECK\|inline-ready\|ok=1',start);geometry(start,180,80,'cc3344','ffffff');snapshot('inline-initial','cc3344',180,80);result['inline_style']['initial_cascade_identity']=True
 phase('named',180,100,'229966','2233cc')
 phase('important',260,100,'229966','2233cc')
 phase('custom-property',42,100,'229966','2233cc')
 assert 'NHTTPS|CHECK|inline-null-clears|ok=1' in output();result['inline_style']['legacy_null_conversion']=True
 assert 'inline-probe.png' not in '\n'.join(line for line in output().splitlines() if line.startswith(('HTTPS|START','NHTTPS|COMPLETE','IMAGE|FETCH','LINK|'))),'unprovided CSS image attempted a fetch'
 assert not any(json.loads(line)['path'].split('?',1)[0]=='/inline-probe.png' for line in (stage/'requests.jsonl').read_text().splitlines()),'ignored CSS resource reached the server'
 phase('putforwards',180,60,'8844bb','ffffff')
 start=click_control('action');m=wait(r'NHTTPS\|CHECK\|inline-removed\|ok=1',start);wait(frame_pattern(),start+m.end());result['inline_style']['removed_attribute']=True
 phase('hidden',background='112233',absent=True)
 assert 'NHTTPS|CHECK|inline-sink-guard|ok=1' in output();result['inline_style']['attribute_sink_guard']=True
 phase('replaced',180,90,'2266cc','eecc11')
 start=click_control('detach');m=wait(r'NHTTPS\|CHECK\|inline-detached\|ok=1',start);wait(frame_pattern(),start+m.end());snapshot('inline-detached','2266cc',absent=True);result['inline_style']['detached_declaration']=True
 start=click_control('detach');wait(r'NHTTPS\|CHECK\|inline-reattached\|ok=1',start);geometry(start,210,72,'cc8800','11aa44');snapshot('inline-reattached','cc8800',210,72);result['inline_style']['reattached_declaration']=True
 result['checks']+=['SameObject and generated CSSOM APIs update the real declaration and serialized attribute','Native cascade respects author and inline important priorities','Invalid priority/value and unsupported resource-bearing declarations are ignored without fetch','Bounded inline custom properties resolve var() through upstream CSSOM and computed style','PutForwards cssText, attribute removal/replacement and display:none refresh actual geometry','Detached declaration survives changes and reattaches with inherited color and size']
 start=load('/inline-limit-4096.html');wait(r'NHTTPS\|CHECK\|inline-boundary\|ok=1',start);assert 'SITE|PAGE-ERROR' not in output()[start:];snapshot('inline-boundary','cc3344',120,80);result['inline_style']['exact_text_bound']=True
 for suffix in ('4097','css-text','value','name','storage'):
  start=load('/inline-limit-'+suffix+'.html');wait(r'SITE\|PAGE-ERROR\|reason=Inline',start);wait(r'HISTORY\|COMMIT',start)
  snapshot('inline-limit-'+suffix)
  recovery=load('/inline.html');wait(r'NHTTPS\|CHECK\|inline-ready\|ok=1',recovery);geometry(recovery,180,80,'cc3344','ffffff');result['inline_style']['limit_'+suffix]=True
 result['checks'].append('Exact inline text limit works; oversize attribute/cssText/value/name/serialized storage recover as safe page errors')
 # Exercise history after mutable styles and collect the retired actual declarations.
 start=load('/inline.html');wait(r'NHTTPS\|CHECK\|inline-ready\|ok=1',start)
 start=click_control('action');wait(r'NHTTPS\|CHECK\|inline-named\|ok=1',start)
 start=load('/history-a.html');wait(r'SITE\|IDLE\|pending=0',start)
 result['inline_style']['history_after_mutation']=True
 review_tests()
 load('resource://ladybird-demo/first-page');start=len(output());keys(['f8']);wait(r'WINDOW\|CHECK\|retired-realms-collected',start);wait(r'SCRIPT\|CHECK\|retired-sessions-collected',start);result['inline_style']['retired_gc']=True;result['checks'].append('Back/Forward recovers and retired actual DOM/inline style ownership is garbage collected')
 result['passed']=True;return result
