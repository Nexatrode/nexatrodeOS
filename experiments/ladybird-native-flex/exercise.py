# SPDX-License-Identifier: BSD-2-Clause
"""Real guest geometry, actual2x GPU scanouts and VirtIO input."""
import hashlib,importlib.util,json,os,re,subprocess,time
from prepare import INLINE_SOURCE
from frame_sync import frame_pattern
from input_keys import keys_for_character
spec=importlib.util.spec_from_file_location('flex_parent_exercise',INLINE_SOURCE/'exercise.py');parent=importlib.util.module_from_spec(spec);spec.loader.exec_module(parent)
def exercise(q,trace,stage,boot,*args):
 review_only=bool(os.getenv('LADYBIRD_FLEX_REVIEW_ONLY'))
 short=bool(os.getenv('LADYBIRD_FLEX_ONLY') or os.getenv('LADYBIRD_FLEX_EXPECT_RED') or review_only)
 result=dict(passed=False,development=True,checks=[],scanout_sha256={}) if short else parent.exercise(q,trace,stage,boot,*args)
 result['passed']=False;result['flex']={}
 origin='https://10.0.2.2:'+str(json.loads((stage/'fixture.json').read_text())['good_port'])
 def output():
  text=trace.read_text(errors='replace') if trace.exists() else ''
  assert not any(x in text for x in ('LADYBIRD|FAIL|','MON|ERROR','VMFault','WINDOW|STALE-CALLBACK|FAIL','SCRIPT|OLD-DOCUMENT-EVAL','SCRIPT|JS-ASSERT-ERROR')),text[-3500:]
  assert not re.search(r'NHTTPS\|CHECK\|flex-[^\r\n]*\|ok=0',text),text[-3500:]
  return text
 def wait(pattern,start=0,timeout=55):
  end=time.monotonic()+timeout
  while time.monotonic()<end:
   found=re.search(pattern,output()[start:])
   if found:return found
   time.sleep(.06)
  raise TimeoutError(pattern+': '+output()[-3500:])
 def keys(names):q.send('input-send-event',{'events':[{'type':'key','data':{'down':down,'key':{'type':'qcode','data':name}}} for down,items in ((True,names),(False,names[::-1])) for name in items]})
 def settled(start):
  m=wait(r'HISTORY\|SETTLED\|[^\r\n]*\n',start);wait(frame_pattern(),start+m.end())
 def load(name):
  start=len(output());keys(['ctrl','l']);wait(r'BROWSER\|ADDRESS-FOCUS',start)
  for c in origin+'/flex-'+name+'.html':keys(keys_for_character(c));time.sleep(.015)
  keys(['ret']);settled(start);return start
 def box(name,start):
  prefix='FLEX' if name.startswith(('flex','item')) else 'FORMS'
  pattern=prefix+r'\|BOX\|id='+re.escape(name)+r'\|x=([\d.-]+)\|y=([\d.-]+)\|w=([\d.-]+)\|h=([\d.-]+)\n'
  wait(pattern,start);return tuple(map(float,re.findall(pattern,output()[start:])[-1]))
 def geometry(start,name,dx,dy,w,h,root='flex-root'):
  x,y,bw,bh=box(name,start);rx,ry,rw,rh=box(root,start)
  actual=(x-rx,y-ry,bw,bh);expected=(dx,dy,w,h)
  assert all(abs(a-b)<=1 for a,b in zip(actual,expected)),(name,actual,expected)
  return x,y,bw,bh
 def snapshot(name,rect=None,color='dd5533',interior=0):
  objects=q.send('qom-list',{'path':'/machine/peripheral'})['return'];devices=[x['name'] for x in objects if 'virtio-gpu' in x.get('type','') or 'virtio-ramfb' in x.get('type','')];device={'device':devices[0]} if len(devices)==1 else {}
  tmp=trace.parent/'flex.ppm';q.send('screendump',{'filename':str(tmp),**device});raw=tmp.read_bytes();head=re.match(rb'P6\s+(\d+)\s+(\d+)\s+255\s',raw);assert head and tuple(map(int,head.groups()))==(1600,1000)
  path=stage/f'boot-{boot}-{name}.ppm';path.write_bytes(raw);subprocess.run(['magick',str(path),str(path.with_suffix('.png'))],check=True,timeout=20);result['scanout_sha256'][name]=hashlib.sha256(raw).hexdigest()
  if rect:
   x,y,w,h=rect;pixels=raw[head.end():];c=bytes.fromhex(color)
   # Independent interior samples require the actual scanout at the used box location.
   for fx,fy in ((.25,.25),(.75,.25),(.25,.75),(.75,.75)):
    px=round((52+x+interior+(w-2*interior)*fx)*2);py=round((92+y+interior+(h-2*interior)*fy)*2)
    assert pixels[(py*1600+px)*3:(py*1600+px)*3+3]==c,(name,px,py)
   # Empty fixtures paint one distinct rectangle for each item. Check its full extent.
   points=[(px,py) for py in range(184,876) for px in range(104,1496) if pixels[(py*1600+px)*3:(py*1600+px)*3+3]==c]
   assert points,name
   extents=(min(px for px,py in points),min(py for px,py in points),max(px for px,py in points)+1,max(py for px,py in points)+1)
   want=((52+x+interior)*2,(92+y+interior)*2,(52+x+w-interior)*2,(92+y+h-interior)*2)
   assert all(abs(a-b)<=2 for a,b in zip(extents,want)),(name,extents,want)
 def click(name,start):
  x,y,w,h=box(name,start);before=len(output());assert y+h<=346
  q.send('input-send-event',{'events':[{'type':'abs','data':{'axis':axis,'value':round(value*32767/(size-1))}} for axis,value,size in (('x',(52+x+w/2)*2,1600),('y',(92+y+h/2)*2,1000))]});time.sleep(.07)
  for down in (True,False):q.send('input-send-event',{'events':[{'type':'btn','data':{'down':down,'button':'left'}}]});time.sleep(.06)
  return before
 def overlap():
  start=load('overlap');geometry(start,'flex-front',40,0,100,40);geometry(start,'flex-back',0,0,100,40)
  failures=[]
  try:snapshot('flex-overlap',box('flex-front',start))
  except AssertionError as error:failures.append('wrong top pixels: '+str(error))
  before=len(output());keys(['tab']);wait(r'NHTTPS\|CHECK\|flex-focus-front\|ok=1',before)
  before=click('flex-front',start)
  try:wait(r'NHTTPS\|CHECK\|flex-overlap-front\|ok=1',before,timeout=4)
  except TimeoutError:failures.append('overlap press/release failed to click front control')
  assert not failures,'; '.join(failures)
  before=click('action',start);m=wait(r'NHTTPS\|CHECK\|flex-overlap-tie\|ok=1',before);wait(frame_pattern(),before+m.end())
  rect=geometry(before,'flex-back',40,0,100,40);geometry(before,'flex-front',0,0,100,40);snapshot('flex-overlap-tie',rect,color='22aa77')
  before=click('flex-back',before);wait(r'NHTTPS\|CHECK\|flex-overlap-back\|ok=1',before)
  result['flex']['overlap_paint_and_click']=True;result['flex']['dom_tab_order']=True;result['checks'].append('Stable order-modified flex painting, matching frontmost press/release and DOM-order Tab')
 wait(r'HISTORY\|SETTLED')
 if os.getenv('LADYBIRD_FLEX_EXPECT_RED'):
  start=load('row');wait(r'SITE\|PAGE-ERROR\|reason=This CSS display mode is not supported yet',start)
  raise AssertionError('Expected RED: current native CSS host rejects display:flex')
 if review_only:
  overlap();result['passed']=True;return result
 cases={
  'row':((0,0,80,30),(90,0,60,40)),
  'column':((0,0,80,30),(0,40,60,40)),
  'row-reverse':((220,0,80,30),(150,0,60,40)),
  'column-reverse':((0,110,80,30),(0,60,60,40)),
  'grow':((0,0,116.67,40),(116.67,0,183.33,40)),
  'shrink':((0,0,60,40),(60,0,60,40)),
  'align':((75,45,80,30),(165,40,60,40)),
  'order':((70,0,80,40),(0,0,60,40)),
  'minmax':((0,0,100,40),(100,0,200,40)),
  'border':((0,0,80,40),(90,0,60,40)),
  'inline':((0,0,80,30),(90,0,60,40)),
  'intrinsic':((0,0,80,30),(90,0,60,40)),
  'percentage':((0,0,150,40),(150,0,75,40)),
 }
 for name,(a,b) in cases.items():
  start=load(name);wait(r'NHTTPS\|CHECK\|flex-ready\|ok=1',start);rect=geometry(start,'item-a',*a);geometry(start,'item-b',*b);snapshot('flex-'+name,rect,interior=2 if name=='border' else 0);result['flex'][name]=True;result['checks'].append('Real upstream flex geometry and pixels: '+name)
  if name=='intrinsic':
   x,y,w,h=box('flex-root',start);assert abs(w-150)<=1 and abs(h-40)<=1,('intrinsic container',w,h)
 overlap()
 start=load('wrap');rect=geometry(start,'item-a',0,0,80,40);geometry(start,'item-b',90,0,80,40);geometry(start,'item-c',0,50,80,40);snapshot('flex-wrap',rect)
 before=click('action',start);m=wait(r'NHTTPS\|CHECK\|flex-rewrap\|ok=1',before);wait(frame_pattern(),before+m.end());geometry(before,'item-c',180,0,80,40);rect=geometry(before,'item-a',0,0,80,40);snapshot('flex-rewrap',rect);result['flex']['wrap_rewrap']=True;result['checks'].append('Changing real container width rewraps upstream flex items')
 start=load('nested');geometry(start,'flex-inner',0,0,120,90);geometry(start,'item-c',130,0,50,50);rect=geometry(start,'item-a',0,0,80,30);geometry(start,'item-b',0,40,60,40);snapshot('flex-nested',rect);result['flex']['nested']=True;result['checks'].append('Nested upstream row/column flex contexts')
 start=load('image');wait(r'IMAGE\|DECODE\|mime=image/png',start);wait(r'NHTTPS\|CHECK\|flex-image\|ok=1',start);geometry(start,'item-a',0,0,80,40);rect=geometry(start,'item-b',90,0,60,40);snapshot('flex-image',rect,color='22aa77');result['flex']['replaced_image']=True;result['checks'].append('Decoded replaced PNG participates in real flex layout')
 start=load('text');x,y,w,h=box('item-a',start);rx,ry,rw,rh=box('flex-root',start);assert x-rx>0 and abs(w-80)<=1 and abs(h-30)<=1;assert re.search(r'PAINT\|CAPTURE\|[^\n]*glyphs=[1-9]',output()[start:]);snapshot('flex-text',(x,y,w,h));result['flex']['anonymous_text']=True;result['checks'].append('Anonymous flex text item retains real glyphs and subsequent box placement')
 start=load('api');wait(r'NHTTPS\|CHECK\|flex-api\|ok=1',start);geometry(start,'item-b',90,0,60,40)
 before=click('action',start);m=wait(r'NHTTPS\|CHECK\|flex-api-mutated\|ok=1',before);wait(frame_pattern(),before+m.end());geometry(before,'item-b',0,45,60,40);rect=geometry(before,'item-a',0,0,80,30);snapshot('flex-cssom',rect);result['flex']['cssom']=True;result['checks'].append('Generated named/generic CSSOM and reparsed serialization update real flex layout')
 start=load('controls');click('flex-input',start)
 for char in 'flex':keys([char]);time.sleep(.07)
 wait(r'NHTTPS\|CHECK\|flex-typed\|ok=1',start);before=click('flex-button',start);wait(r'NHTTPS\|CHECK\|flex-clicked\|ok=1',before);snapshot('flex-controls');result['flex']['native_controls']=True;result['checks'].append('Real keyboard editing and pointer button dispatch inside flex')
 start=load('depth-8');assert 'SITE|PAGE-ERROR' not in output()[start:];rect=box('item-a',start);snapshot('flex-depth-8',rect);result['flex']['depth_boundary']=True
 start=load('depth-9');wait(r'SITE\|PAGE-ERROR\|reason=Flex nesting exceeds native limit',start);snapshot('flex-depth-9');start=load('row');geometry(start,'item-a',0,0,80,30);result['flex']['depth_recovery']=True;result['checks'].append('Eight nested flex contexts work; nine safely fail and valid navigation recovers')
 start=load('unsupported');wait(r'SITE\|PAGE-ERROR\|reason=This CSS display mode is not supported yet',start);snapshot('flex-unsupported');start=load('column');geometry(start,'item-b',0,40,60,40);result['flex']['unsupported_recovery']=True
 load('row');start=len(output());keys(['alt','left']);settled(start);geometry(start,'item-b',0,40,60,40);start=len(output());keys(['alt','right']);settled(start);rect=geometry(start,'item-b',90,0,60,40);snapshot('flex-history',rect,color='22aa77');result['flex']['history']=True;result['checks'].append('Back/Forward reconstructs flex geometry after safe errors')
 start=len(output());keys(['ctrl','l']);wait(r'BROWSER\|ADDRESS-FOCUS',start)
 for c in 'resource://ladybird-demo/first-page':keys(keys_for_character(c));time.sleep(.015)
 keys(['ret']);settled(start);start=len(output());keys(['f8']);wait(r'WINDOW\|CHECK\|retired-realms-collected',start);wait(r'SCRIPT\|CHECK\|retired-sessions-collected',start);result['flex']['retired_gc']=True;result['checks'].append('Retired flex document/script realms are collected after navigation')
 result['passed']=True;return result
