# SPDX-License-Identifier: BSD-2-Clause
import hashlib,importlib.util,json,os,re,subprocess,time
from prepare import SELECTION_SOURCE
from input_keys import keys_for_character
from frame_sync import frame_pattern
spec=importlib.util.spec_from_file_location('globals_selection_exercise',SELECTION_SOURCE/'exercise.py');parent=importlib.util.module_from_spec(spec);spec.loader.exec_module(parent)
INLINE_KEYS=frozenset('fresh direct named-now arrow-now nested-now named-realm named-var named-let named-const window-var window-lexical named-write write-shared write-window named-timer arrow-timer named-promise arrow-promise named-click arrow-click nested-click ready timer-done promise-done click-done'.split())
MIXED_KEYS=frozenset('mixed-inline mixed-external mixed-realm mixed-write mixed-timer mixed-done'.split())
ERROR_KEYS=frozenset('error-recovery errors-done'.split())

def validate_script_errors(text,complete=False):
 route=re.search(r'^NHTTPS\|COMPLETE\|[^\r\n]*globals-errors\.html$',text,re.M)
 if not route:
  assert not complete
  return
 suffix=text[route.end():]
 done=re.search(r'^NHTTPS\|CHECK\|globals-errors-done\|ok=1$',suffix,re.M)
 page=re.search(r'^NHTTPS\|PAGE\|url=[^\r\n]*globals-errors\.html$',suffix,re.M)
 next_navigation=re.search(r'^NHTTPS\|COMPLETE\|',suffix,re.M)
 boundaries=[match.start() for match in (done,page,next_navigation) if match]
 end=min(boundaries) if boundaries else len(suffix)
 if done and (not page or done.start()<page.start()):
  end=done.end()
 segment=suffix[:end]
 generic=[match.start() for match in re.finditer(r'^SCRIPT\|UNHANDLED-EXCEPTION$',segment,re.M)]
 classic=[(match.start(),match.group(1)) for match in re.finditer(r'^SITE\|SCRIPT-ERROR\|(syntax|exception)$',segment,re.M)]
 assert not (generic and classic),(generic,classic)
 errors=generic or [position for position,_ in classic]
 assert len(errors)<=2,errors
 if complete:
  assert done is not None
  assert len(errors)==2,errors
  if classic:
   assert sorted(kind for _,kind in classic)==['exception','syntax'],classic
  assert 'NHTTPS|CHECK|globals-errors-done|ok=1' in segment

def exercise(q,trace,stage,boot,*args):
 focused=os.getenv('LADYBIRD_GLOBALS_FOCUSED');assert focused in (None,'1')
 assert os.getenv('LADYBIRD_SELECTION_PHASE') is None
 result=dict(passed=False,development=True,checks=[],scanout_sha256={}) if focused else parent.exercise(q,trace,stage,boot,*args)
 result['passed']=False;result['globals']={};result['globals_checks']={}
 origin='https://10.0.2.2:'+str(json.loads((stage/'fixture.json').read_text())['good_port'])
 def output():
  text=trace.read_text(errors='replace') if trace.exists() else ''
  assert not any(s in text for s in ('LADYBIRD|FAIL|','MON|ERROR','VMFault','WINDOW|STALE-CALLBACK|FAIL','SCRIPT|OLD-DOCUMENT-EVAL','SCRIPT|JS-ASSERT-ERROR')),text[-3000:]
  validate_script_errors(text)
  bad=re.findall(r'NHTTPS\|CHECK\|globals-([^\r\n]*)\|ok=0',text);assert not bad,bad
  return text
 def wait(pattern,start=0):
  end=time.monotonic()+55
  while time.monotonic()<end:
   m=re.search(pattern,output()[start:])
   if m:return start+m.end()
   time.sleep(.04)
  raise TimeoutError(pattern+': '+output()[-2000:])
 def keys(names):q.send('input-send-event',{'events':[{'type':'key','data':{'down':down,'key':{'type':'qcode','data':name}}} for down,items in ((True,names),(False,names[::-1])) for name in items]})
 def load(path):
  start=len(output());keys(['ctrl','l']);cursor=wait(frame_pattern(),wait(r'BROWSER\|ADDRESS-FOCUS',start))
  url=path if '://' in path else origin+path
  for char in url:
   names=keys_for_character(char);keys(names)
   for _ in names:cursor=wait(frame_pattern().replace(r'PAINT\|FRAME\|',r'PAINT\|FRAME\|phase=100\|'),cursor)
  keys(['ret']);cursor=wait(r'HISTORY\|SETTLED[^\r\n]*\n',start);wait(frame_pattern(),cursor);return start
 def snapshot(label):
  path=stage/f'boot-{boot}-{label}.ppm';q.send('screendump',{'filename':str(path)});raw=path.read_bytes();head=re.match(rb'P6\s+(\d+)\s+(\d+)\s+255\s',raw);assert head and tuple(map(int,head.groups()))==(1600,1000)
  result['scanout_sha256'][label]=hashlib.sha256(raw).hexdigest();subprocess.run(['magick',str(path),str(path.with_suffix('.png'))],check=True,timeout=20)
 def require(start,required,label):
  seen=set(re.findall(r'NHTTPS\|CHECK\|globals-([^\r\n|]+)\|ok=1',output()[start:]));assert required<=seen,required-seen;result['globals_checks'][label]=sorted(seen)
 wait(r'BROWSER\|READY\|interactive-local-forms');wait(r'HISTORY\|SETTLED[^\r\n]*\n')
 for trial,path in enumerate(('/globals-inline.html','/globals-mixed.html','/globals-errors.html','/globals-inline.html')):
  start=load(path)
  if path=='/globals-inline.html':
   wait(r'NHTTPS\|CHECK\|globals-timer-done\|ok=1',start);wait(r'NHTTPS\|CHECK\|globals-promise-done\|ok=1',start)
   box=re.findall(r'FORMS\|BOX\|id=probe\|x=([\d.-]+)\|y=([\d.-]+)\|w=([\d.-]+)\|h=([\d.-]+)',output()[start:]);assert box
   x,y,w,h=map(float,box[-1]);cursor=len(output());q.send('input-send-event',{'events':[{'type':'abs','data':{'axis':'x','value':round((52+x+w/2)*32767/800)}},{'type':'abs','data':{'axis':'y','value':round((92+y+h/2)*32767/500)}}]});wait(frame_pattern(),cursor)
   cursor=len(output());q.send('input-send-event',{'events':[{'type':'btn','data':{'down':down,'button':'left'}} for down in (True,False)]});cursor=wait(r'NHTTPS\|CHECK\|globals-click-done\|ok=1',cursor);wait(frame_pattern(),cursor)
   required=INLINE_KEYS
  elif path=='/globals-mixed.html':wait(r'NHTTPS\|CHECK\|globals-mixed-done\|ok=1',start);required=MIXED_KEYS
  else:
   wait(r'NHTTPS\|CHECK\|globals-errors-done\|ok=1',start);validate_script_errors(output(),complete=True);required=ERROR_KEYS
  label='globals-'+str(trial);require(start,required,label);snapshot(label);result['checks'].append('Genuine Window global ownership: '+path)
 start=load('resource://ladybird-demo/first-page');keys(['f8']);wait(r'WINDOW\|CHECK\|retired-realms-collected',start);wait(r'SCRIPT\|CHECK\|retired-sessions-collected',start)
 result['globals'].update(inline=True,mixed_classics=True,error_unwind=True,fresh_navigation=True,retired_realms_collected=True)
 result['checks'].append('Pending named-function timers retired and actual old Window realms collected')
 result['passed']=True;return result
