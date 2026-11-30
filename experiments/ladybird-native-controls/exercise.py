# SPDX-License-Identifier: BSD-2-Clause
"""Actual native control layout, glyph scanouts and VirtIO input."""
import hashlib,importlib.util,json,os,re,subprocess,time
from prepare import FLEX_SOURCE
from frame_sync import frame_pattern
from input_keys import keys_for_character
spec=importlib.util.spec_from_file_location('controls_parent_exercise',FLEX_SOURCE/'exercise.py');parent=importlib.util.module_from_spec(spec);spec.loader.exec_module(parent)
def exercise(q,trace,stage,boot,*args):
 red=os.getenv('LADYBIRD_CONTROLS_EXPECT_RED');case=os.getenv('LADYBIRD_CONTROLS_CASE');assert case in (None,'limits','huge','font-large','work');short=bool(red or case or os.getenv('LADYBIRD_CONTROLS_ONLY'))
 result=dict(passed=False,development=True,checks=[],scanout_sha256={}) if short else parent.exercise(q,trace,stage,boot,*args)
 result['passed']=False;result['controls']={};origin='https://10.0.2.2:'+str(json.loads((stage/'fixture.json').read_text())['good_port'])
 def output():
  text=trace.read_text(errors='replace') if trace.exists() else ''
  if red!='type':assert not any(x in text for x in ('LADYBIRD|FAIL|','MON|ERROR','VMFault','SCRIPT|JS-ASSERT-ERROR','WINDOW|STALE-CALLBACK|FAIL','SCRIPT|OLD-DOCUMENT-EVAL')),text[-3500:]
  assert not re.search(r'NHTTPS\|CHECK\|controls-[^\r\n]*\|ok=0',text),text[-3500:]
  return text
 def wait(pattern,start=0,timeout=55):
  end=time.monotonic()+timeout
  while time.monotonic()<end:
   m=re.search(pattern,output()[start:])
   if m:return m
   time.sleep(.06)
  raise TimeoutError(pattern+': '+output()[-3500:])
 def keys(names):q.send('input-send-event',{'events':[{'type':'key','data':{'down':down,'key':{'type':'qcode','data':name}}} for down,items in ((True,names),(False,names[::-1])) for name in items]})
 def address(name):
  start=len(output());keys(['ctrl','l']);wait(r'BROWSER\|ADDRESS-FOCUS',start)
  for c in origin+'/controls-'+name+'.html':keys(keys_for_character(c));time.sleep(.015)
  keys(['ret']);return start
 def settled(start):
  m=wait(r'HISTORY\|SETTLED\|[^\r\n]*\n',start);wait(frame_pattern(),start+m.end())
 def load(name):
  start=address(name);settled(start);return start
 def box(name,start):
  pattern=r'FORMS\|BOX\|id='+re.escape(name)+r'\|x=([\d.-]+)\|y=([\d.-]+)\|w=([\d.-]+)\|h=([\d.-]+)\n';wait(pattern,start);return tuple(map(float,re.findall(pattern,output()[start:])[-1]))
 def metrics(name,start):
  pattern=r'CONTROL\|METRICS\|id='+re.escape(name)+r'\|([^\r\n]*)\n';wait(pattern,start);parts=re.findall(pattern,output()[start:])[-1].split('|');return {k:(v if k=='color' else float(v)) for k,v in (p.split('=',1) for p in parts)}
 def snapshot(name):
  objects=q.send('qom-list',{'path':'/machine/peripheral'})['return'];devices=[x['name'] for x in objects if 'virtio-gpu' in x.get('type','') or 'virtio-ramfb' in x.get('type','')];device={'device':devices[0]} if len(devices)==1 else {}
  tmp=trace.parent/'controls.ppm';q.send('screendump',{'filename':str(tmp),**device});raw=tmp.read_bytes();head=re.match(rb'P6\s+(\d+)\s+(\d+)\s+255\s',raw);assert head and tuple(map(int,head.groups()))==(1600,1000)
  path=stage/f'boot-{boot}-{name}.ppm';path.write_bytes(raw);subprocess.run(['magick',str(path),str(path.with_suffix('.png'))],check=True,timeout=20);result['scanout_sha256'][name]=hashlib.sha256(raw).hexdigest();return raw[head.end():]
 def near(actual,expected):assert abs(actual-expected)<=1,(actual,expected)
 def pixel(pixels,x,y):
  px=round((52+x)*2);py=round((92+y)*2);assert 104<=px<1496 and 184<=py<876,(px,py);return pixels[(py*1600+px)*3:(py*1600+px)*3+3]
 def ink(pixels,m,color):
  count=0
  for py in range(max(184,round((92+m['cy'])*2)),min(876,round((92+m['cy']+m['ch'])*2))):
   for px in range(max(104,round((52+m['cx'])*2)),min(1496,round((52+m['cx']+m['cw'])*2))):count+=pixels[(py*1600+px)*3:(py*1600+px)*3+3]==bytes.fromhex(color)
  return count
 def ink_height(pixels,m,color):
  rows=[]
  for py in range(max(184,round((92+m['cy'])*2)),min(876,round((92+m['cy']+m['ch'])*2))):
   if any(pixels[(py*1600+px)*3:(py*1600+px)*3+3]==bytes.fromhex(color) for px in range(max(104,round((52+m['cx'])*2)),min(1496,round((52+m['cx']+m['cw'])*2)))):rows.append(py)
  assert rows,'visible value ink absent';return max(rows)-min(rows)+1
 def click(name,start):
  x,y,w,h=box(name,start);assert 0<=y and y+h<=346,(name,y,h);before=len(output())
  q.send('input-send-event',{'events':[{'type':'abs','data':{'axis':axis,'value':round(value*32767/(size-1))}} for axis,value,size in (('x',(52+x+min(w/2,40))*2,1600),('y',(92+y+min(h/2,16))*2,1000))]});time.sleep(.07)
  for down in (True,False):q.send('input-send-event',{'events':[{'type':'btn','data':{'down':down,'button':'left'}}]});time.sleep(.06)
  done=wait(r'FORMS\|CLICK\r?\n',before);wait(frame_pattern(),before+done.end())
  return before
 def huge_test():
  start=load('huge');wait(r'NHTTPS\|CHECK\|controls-huge-size\|ok=1',start);m=metrics('control-field',start);assert m['cw']>100000;m_pixels=snapshot('controls-huge');assert pixel(m_pixels,m['cx']+200,m['cy']+m['ch']/2)==bytes.fromhex('ffffff'),'huge field background missing in visible viewport'
  before=click('control-action',start);mark=wait(r'NHTTPS\|CHECK\|controls-huge-reset\|ok=1',before);wait(frame_pattern(),before+mark.end());m=metrics('control-field',before);near(m['cw'],10*m['zero']);snapshot('controls-huge-reset');result['controls']['huge_size']=True;result['checks'].append('Maximum upstream size stays bounded in memory, clipped visibly and returns to normal through a real click')
 def limits_test():
  start=load('limits');a=metrics('control-min',start);b=metrics('control-max',start);near(a['ch'],32);near(b['ch'],24);snapshot('controls-limits');result['controls']['min_max_constraints']=True;result['checks'].append('Real replaced-element sizing respects author min/max height over automatic font-derived dimensions')
 def work_test():
  start=load('work');wait(r'NHTTPS\|CHECK\|controls-raster-ready\|ok=1',start);m=metrics('control-work',start);near(m['cw'],12);near(m['ch'],16);pixels=snapshot('controls-work');assert ink(pixels,m,'cc2244')>0
  start=len(output());keys(['f1']);match=wait(r'CONTROL\|RASTER-WORK\|calls=(\d+)\|culled=(\d+)\|bitmaps=(\d+)\|bitmap_pixels=(\d+)\|pixels=(\d+)\r?\n',start);calls,culled,bitmaps,bitmap_pixels,visited=map(int,match.groups())
  assert bitmaps<=128 and bitmap_pixels<=1000000 and visited<=100000,(calls,culled,bitmaps,bitmap_pixels,visited)
  result['raster_work']=dict(calls=calls,culled=culled,bitmaps=bitmaps,bitmap_pixels=bitmap_pixels,pixels=visited);result['controls']['raster_work_bounded']=True;result['checks'].append('4097 varied characters at96px in12x16 content preserve visible ink with bounded real raster work')
 wait(r'HISTORY\|SETTLED')
 if case:
  if case=='font-large':
   for size in (0,1000):
    start=load('font-'+str(size));wait(r'SITE\|PAGE-ERROR',start);load('default');result['checks'].append('Provider-bound font safely errors and next page recovers')
  elif case=='work':work_test()
  else:limits_test() if case=='limits' else huge_test()
  result['passed']=True;return result
 if red=='type':
  start=address('unsupported');wait(r'(?:MON\|ERROR|ASSERTION FAILED|VERIFY_NOT_REACHED)',start);raise AssertionError('Expected RED: dynamic unsupported input type traps the old native handler')
 start=load('default');x,y,w,h=box('control-field',start)
 if red:
  snapshot('controls-default-red');assert h>0,('Expected RED: default input has zero height',w,h)
  raise AssertionError('Baseline did not reproduce expected zero-height field')
 m=metrics('control-field',start);assert m['zero']>0 and m['font']>0;near(m['cw'],20*m['zero']);near(m['ch'],m['line']+2);near(w,m['cw']+2);near(h,m['ch']+2)
 pixels=snapshot('controls-default');count=ink(pixels,m,'23374f')
 assert count>20,('default input glyphs invisible',count)
 default_ink_height=ink_height(pixels,m,'23374f')
 bx,by,bw,bh=box('control-action',start);assert bw>20 and bh>16
 assert pixel(pixels,x+w-3,y+h/2)==bytes.fromhex('ffffff');assert pixel(pixels,bx+bw-3,by+bh/2)==bytes.fromhex('e8eef6')
 result['controls']['default_intrinsic']=True;result['controls']['default_value_visible']=True;result['controls']['default_button_surface']=True;result['checks'].append('Unstyled native input uses20 zero-glyph advances and real line height; value and button visible')
 before=click('control-field',start);keys(['x']);wait(r'NHTTPS\|CHECK\|controls-typed\|ok=1',before);result['controls']['native_typing']=True
 before=click('control-action',start);wait(r'NHTTPS\|CHECK\|controls-clicked\|ok=1',before);result['controls']['native_button']=True;result['checks'].append('Real VirtIO editing and pointer activation on naturally sized controls')
 start=load('sizes')
 for name,n in [('small',10),('normal',20),('large',30)]:
  m=metrics('control-'+name,start);near(m['cw'],n*m['zero']);near(m['ch'],m['line']+2)
 snapshot('controls-sizes');result['controls']['size_attributes']=True;result['checks'].append('Upstream size10/default20/size30 produce actual font-derived widths')
 start=load('api');wait(r'NHTTPS\|CHECK\|controls-size-api\|ok=1',start);m=metrics('control-field',start);near(m['cw'],30*m['zero']);pixels=snapshot('controls-api');api_ink_height=ink_height(pixels,m,'23374f');result['controls']['size_api']=True;result['controls']['dynamic_size']=True
 before=click('control-action',start);mark=wait(r'NHTTPS\|CHECK\|controls-font-mutated\|ok=1',before);wait(frame_pattern(),before+mark.end());m=metrics('control-field',before);near(m['font'],32);near(m['line'],48);near(m['ch'],50);near(m['cw'],30*m['zero']);pixels=snapshot('controls-font-mutated');assert ink(pixels,m,'23374f')>30;assert ink_height(pixels,m,'23374f')>1.5*api_ink_height;result['controls']['font_mutation']=True;result['checks'].append('Real WebIDL size reflection/errors and invalid attributes; dynamic size/font/lineHeight reflow without reload')
 start=load('author');a=metrics('control-content',start);b=metrics('control-border',start)
 for m in (a,b):
  near(m['cw'],160);near(m['ch'],40);near(m['w'],180);near(m['h'],52);near(m['font'],20);near(m['line'],28);assert m['color']=='ff772211'
 for name,m in [('control-content',a),('control-border',b)]:
  x,y,w,h=box(name,start);near(m['cx']-x,10);near(m['cy']-y,6)
 pixels=snapshot('controls-author');assert ink(pixels,a,'772211')>20 and ink(pixels,b,'772211')>20;result['controls']['author_box_model']=True;result['controls']['author_text_color']=True;result['checks'].append('Author widths/heights/padding/borders/box sizing/font/color override real UA defaults')
 start=load('clip');wait(r'NHTTPS\|CHECK\|controls-long-value\|ok=1',start);m=metrics('control-field',start);pixels=snapshot('controls-clip');points=[(px,py) for py in range(184,876) for px in range(104,1496) if pixels[(py*1600+px)*3:(py*1600+px)*3+3]==bytes.fromhex('cc2244')];assert points
 x1=(52+m['cx'])*2;y1=(92+m['cy'])*2;x2=x1+m['cw']*2;y2=y1+m['ch']*2
 assert all(x1-1<=x<x2+1 and y1-1<=y<y2+1 for x,y in points),'value ink outside the actual content box';result['controls']['value_clipped']=True;result['controls']['long_value_preserved']=True;result['checks'].append('4097-unit DOM value remains intact while bounded real shaping stays clipped to content/viewport')
 start=load('disabled');m=metrics('control-disabled',start);assert m['color']=='ff778491';before=len(output());keys(['tab']);wait(r'NHTTPS\|CHECK\|controls-readonly-focus\|ok=1',before);keys(['x']);wait(r'NHTTPS\|CHECK\|controls-readonly-preserved\|ok=1',before);keys(['tab']);keys(['spc']);wait(r'NHTTPS\|CHECK\|controls-enabled-click\|ok=1',before);snapshot('controls-disabled');result['controls']['disabled_readonly']=True;result['checks'].append('Disabled control skipped by Tab; readonly value retained; enabled button receives keyboard activation')
 start=load('flex');fx,fy,fw,fh=box('control-field',start);bx,by,bw,bh=box('control-action',start);near(bx-fx-fw,12);near(by,fy);assert fw>0 and fh>16;before=click('control-action',start);wait(r'NHTTPS\|CHECK\|controls-flex-click\|ok=1',before);snapshot('controls-flex');result['controls']['flex_controls']=True;result['checks'].append('Unstyled intrinsic controls participate in real flex layout and native clicks')
 limits_test()
 for size in (4,96):
  start=load('font-'+str(size));m=metrics('control-field',start);near(m['font'],size);assert m['ch']>=16;pixels=snapshot('controls-font-'+str(size))
  if size==96:assert ink_height(pixels,m,'23374f')>4*default_ink_height
 for size in (0,3,97,1000):
  start=load('font-'+str(size));wait(r'SITE\|PAGE-ERROR\|reason=(?:Control font exceeds native raster limit|Font size exceeds native provider limit)',start);snapshot('controls-font-'+str(size)+'-error');load('default')
 result['controls']['font_bounds']=True;result['checks'].append('Native raster font boundaries4/96 work and unsupported0/3/97/1000 safely recover')
 work_test()
 start=load('unsupported');wait(r'SITE\|PAGE-ERROR\|reason=This input type is not supported yet',start);snapshot('controls-unsupported-error');start=load('default');assert box('control-field',start)[3]>0;result['controls']['unsupported_recovery']=True;result['checks'].append('Dynamic unprovided input type safely errors and the next page recovers')
 huge_test()
 start=load('hidden');assert not re.search(r'FORMS\|BOX\|id=control-(hidden|contents)\|',output()[start:]);assert box('control-field',start)[3]>0;snapshot('controls-hidden');result['controls']['hidden_controls']=True
 load('default');start=len(output());keys(['alt','left']);settled(start);assert box('control-field',start)[3]>0;start=len(output());keys(['alt','right']);settled(start);assert box('control-field',start)[3]>0
 start=len(output());keys(['ctrl','l']);wait(r'BROWSER\|ADDRESS-FOCUS',start)
 for c in 'resource://ladybird-demo/first-page':keys(keys_for_character(c));time.sleep(.015)
 keys(['ret']);settled(start);start=len(output());keys(['f8']);wait(r'WINDOW\|CHECK\|retired-realms-collected',start);wait(r'SCRIPT\|CHECK\|retired-sessions-collected',start);result['controls']['navigation_cleanup']=True;result['checks'].append('Hidden/unboxed controls stay outside input; Back/Forward and retired-document collection survive native widgets')
 result['passed']=True;return result
