# SPDX-License-Identifier: BSD-2-Clause
import hashlib,importlib.util,json,os,re,subprocess,time
from prepare import GLOBALS_SOURCE
from input_keys import keys_for_character
from frame_sync import frame_pattern
spec=importlib.util.spec_from_file_location('inline_scripts_globals_exercise',GLOBALS_SOURCE/'exercise.py');parent=importlib.util.module_from_spec(spec);spec.loader.exec_module(parent)
# The immutable globals acceptance module imports these published key sets.
INLINE_KEYS=parent.INLINE_KEYS;MIXED_KEYS=parent.MIXED_KEYS;ERROR_KEYS=parent.ERROR_KEYS
CORE_KEYS=frozenset('parser-current parser-record nested-current nested-record records-distinct dynamic-once nested-restore reinsert-once empty-later empty-once error-event error-restores ready tagged-immediate named-timer timer-done promise-record promise-done no-load named-click click-done'.split())
def exercise(q,trace,stage,boot,*args):
 phase=os.getenv('LADYBIRD_INLINE_SCRIPTS_PHASE');assert phase in (None,'core','focused','review')
 if phase=='review':
  from review_exercise import exercise as review
  return review(q,trace,stage,boot)
 assert os.getenv('LADYBIRD_GLOBALS_FOCUSED') is None
 result=dict(passed=False,development=True,checks=[],scanout_sha256={}) if phase else parent.exercise(q,trace,stage,boot,*args)
 result['passed']=False;result['inline_scripts']={}
 origin='https://10.0.2.2:'+str(json.loads((stage/'fixture.json').read_text())['good_port'])
 def output():
  text=trace.read_text(errors='replace') if trace.exists() else ''
  assert not any(s in text for s in ('LADYBIRD|FAIL|','MON|ERROR','VMFault','WINDOW|STALE-CALLBACK|FAIL','SCRIPT|OLD-DOCUMENT-EVAL','SCRIPT|JS-ASSERT-ERROR','SCRIPT|UNHANDLED-EXCEPTION')),text[-3500:]
  bad=re.findall(r'NHTTPS\|CHECK\|inline-([^\r\n]*)\|ok=0',text);assert not bad,bad
  return text
 def wait(pattern,start=0):
  end=time.monotonic()+55
  while time.monotonic()<end:
   m=re.search(pattern,output()[start:])
   if m:return start+m.end()
   time.sleep(.04)
  raise TimeoutError(pattern+': '+output()[-2000:])
 def keys(names):q.send('input-send-event',{'events':[{'type':'key','data':{'down':down,'key':{'type':'qcode','data':name}}} for down,items in ((True,names),(False,names[::-1])) for name in items]})
 def address(path):
  start=len(output());keys(['ctrl','l']);cursor=wait(frame_pattern(),wait(r'BROWSER\|ADDRESS-FOCUS',start))
  url=path if '://' in path else origin+path
  for char in url:
   names=keys_for_character(char);keys(names)
   for _ in names:cursor=wait(frame_pattern().replace(r'PAINT\|FRAME\|',r'PAINT\|FRAME\|phase=100\|'),cursor)
  keys(['ret']);return start
 def load(path):
  start=address(path);end=wait(r'HISTORY\|SETTLED[^\r\n]*\n',start);wait(frame_pattern(),end);return start
 def snapshot(name):
  path=stage/f'boot-{boot}-{name}.ppm';q.send('screendump',{'filename':str(path)});raw=path.read_bytes();assert re.match(rb'P6\s+1600\s+1000\s+255\s',raw)
  result['scanout_sha256'][name]=hashlib.sha256(raw).hexdigest();subprocess.run(['magick',str(path),str(path.with_suffix('.png'))],check=True,timeout=20)
 wait(r'BROWSER\|READY\|interactive-local-forms');wait(r'HISTORY\|SETTLED[^\r\n]*\n')
 start=load('/inline-scripts.html');wait(r'NHTTPS\|CHECK\|inline-timer-done\|ok=1',start);wait(r'NHTTPS\|CHECK\|inline-promise-done\|ok=1',start);wait(r'NHTTPS\|CHECK\|inline-no-load\|ok=1',start)
 box=re.findall(r'FORMS\|BOX\|id=probe\|x=([\d.-]+)\|y=([\d.-]+)\|w=([\d.-]+)\|h=([\d.-]+)',output()[start:]);assert box
 x,y,w,h=map(float,box[-1]);cursor=len(output());q.send('input-send-event',{'events':[{'type':'abs','data':{'axis':'x','value':round((52+x+w/2)*32767/800)}},{'type':'abs','data':{'axis':'y','value':round((92+y+h/2)*32767/500)}}]});wait(frame_pattern(),cursor)
 cursor=len(output());q.send('input-send-event',{'events':[{'type':'btn','data':{'down':down,'button':'left'}} for down in (True,False)]});end=wait(r'NHTTPS\|CHECK\|inline-click-done\|ok=1',cursor);wait(frame_pattern(),end)
 seen=set(re.findall(r'NHTTPS\|CHECK\|inline-([^\r\n|]+)\|ok=1',output()[start:]));assert CORE_KEYS<=seen,CORE_KEYS-seen
 result['inline_scripts'].update({name:True for name in CORE_KEYS});snapshot('inline-scripts');result['checks'].append('Actual parser/dynamic/nested ClassicScript identity, currentScript, errors and directly registered named callbacks')
 if phase!='core':
  start=load('/inline-external.html');wait(r'NHTTPS\|CHECK\|inline-external-done\|ok=1',start)
  for name in ('before-external','external-current','external-named-timer','cross-record-call'):assert 'NHTTPS|CHECK|inline-'+name+'|ok=1' in output()[start:];result['inline_scripts'][name]=True
  box=re.findall(r'FORMS\|BOX\|id=probe\|x=([\d.-]+)\|y=([\d.-]+)\|w=([\d.-]+)\|h=([\d.-]+)',output()[start:]);assert box
  x,y,w,h=map(float,box[-1]);cursor=len(output());q.send('input-send-event',{'events':[{'type':'abs','data':{'axis':'x','value':round((52+x+w/2)*32767/800)}},{'type':'abs','data':{'axis':'y','value':round((92+y+h/2)*32767/500)}}]});wait(frame_pattern(),cursor)
  cursor=len(output());q.send('input-send-event',{'events':[{'type':'btn','data':{'down':down,'button':'left'}} for down in (True,False)]});wait(r'NHTTPS\|CHECK\|inline-external-click-done\|ok=1',cursor);result['inline_scripts']['external-named-click']=True
  snapshot('inline-external');result['checks'].append('Inline/external named functions preserve actual host Script identity')
  start=load('/inline-inert.html');wait(r'NHTTPS\|CHECK\|inline-inert-done\|ok=1',start)
  for name in ('inert-types','inert-cleared'):assert 'NHTTPS|CHECK|inline-'+name+'|ok=1' in output()[start:];result['inline_scripts'][name]=True
  for path,flag in (('/inline-bytes-16384.html','byte-boundary'),('/inline-count-15.html','count-boundary')):
   start=load(path);wait(r'NHTTPS\|CHECK\|inline-'+flag+r'\|ok=1',start);result['inline_scripts'][flag]=True
  for path,reason in (('/inline-bytes-16385.html','Inline script exceeds the native source limit'),('/inline-utf8-over.html','Inline script exceeds the native source limit'),('/inline-count-16.html','Too many inline scripts in this document'),('/inline-recursive.html','Too many inline scripts in this document')):
   start=address(path);wait(r'SITE\|PAGE-ERROR\|reason='+reason,start);end=wait(r'HISTORY\|SETTLED[^\r\n]*\n',start);wait(frame_pattern(),end);snapshot(path[1:-5]);load('/inline-inert.html');result['inline_scripts'][path[1:-5]]=True
  result['checks'].append('MIME/nomodule inertness and exact UTF8/admission/recursive limits recover to a valid next page')
  start=load('/inline-navigate.html');wait(r'NHTTPS\|CHECK\|inline-navigation-ready\|ok=1',start)
  cursor=len(output());keys(['alt','f3']);wait(r'INLINE\|NAVIGATION-PROBE\|armed',cursor)
  box=re.findall(r'FORMS\|BOX\|id=probe\|x=([\d.-]+)\|y=([\d.-]+)\|w=([\d.-]+)\|h=([\d.-]+)',output()[start:]);assert box
  x,y,w,h=map(float,box[-1]);cursor=len(output());q.send('input-send-event',{'events':[{'type':'abs','data':{'axis':'x','value':round((52+x+w/2)*32767/800)}},{'type':'abs','data':{'axis':'y','value':round((92+y+h/2)*32767/500)}}]});wait(frame_pattern(),cursor)
  cursor=len(output());q.send('input-send-event',{'events':[{'type':'btn','data':{'down':down,'button':'left'}} for down in (True,False)]})
  wait(r'INLINE\|CHECK\|error-navigation-restored-old-currentScript-and-released-probe',cursor);wait(r'NHTTPS\|CHECK\|inline-navigation-callback-finished\|ok=1',cursor)
  end=wait(r'HISTORY\|SETTLED[^\r\n]*\n',cursor);wait(r'RES\|READY',cursor);wait(frame_pattern(),end);snapshot('inline-error-navigation')
  result['inline_scripts']['error-navigation']=True;result['checks'].append('Actual native navigation inside inline Window ErrorEvent cancels old listeners/timers and restores old currentScript')
  from review_exercise import exercise as review
  observed=review(q,trace,stage,boot);assert observed['passed'];result['inline_review']=observed['inline_review'];result['parser_tail_pixels']=observed['parser_tail_pixels'];result['prepared_units']=observed['prepared_units'];result['scanout_sha256'].update(observed['scanout_sha256']);result['checks'].extend(observed['checks'])
 start=load('resource://ladybird-demo/first-page');keys(['f8']);wait(r'WINDOW\|CHECK\|retired-realms-collected',start);wait(r'SCRIPT\|CHECK\|retired-sessions-collected',start)
 result['inline_scripts']['retired-realms']=True;result['checks'].append('Actual inline/external script records and retired Window realms collected')
 result['passed']=True;return result
