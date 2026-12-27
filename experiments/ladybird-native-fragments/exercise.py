# SPDX-License-Identifier: BSD-2-Clause
import importlib.util,os,re,json
from prepare import COMPLETION_SOURCE,ROOT,SELECTION_SOURCE
from driver import Driver
from frame_sync import frame_pattern
spec=importlib.util.spec_from_file_location('fragments_completion_exercise',COMPLETION_SOURCE/'exercise.py');parent=importlib.util.module_from_spec(spec);spec.loader.exec_module(parent)
INLINE_KEYS=parent.INLINE_KEYS;MIXED_KEYS=parent.MIXED_KEYS;ERROR_KEYS=parent.ERROR_KEYS

def exercise(q,trace,stage,boot,*args):
 phase=os.getenv('LADYBIRD_FRAGMENTS_FOCUSED');assert phase in (None,'core','lifecycle','review-red','review','review-tail','review-end','completion','retire-stress','input-check','fragment-cases','history-focus')
 if phase=='history-focus':
  import sys
  sys.path.insert(0,str(SELECTION_SOURCE))
  spec=importlib.util.spec_from_file_location('fragments_selection_focus_exercise',SELECTION_SOURCE/'exercise.py')
  module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
  old=os.environ.get('LADYBIRD_SELECTION_PHASE');os.environ['LADYBIRD_SELECTION_PHASE']='history-focus'
  try:return module.exercise(q,trace,stage,boot,*args)
  finally:
   if old is None:os.environ.pop('LADYBIRD_SELECTION_PHASE',None)
   else:os.environ['LADYBIRD_SELECTION_PHASE']=old
 if phase=='input-check':
  assert os.getenv('LADYBIRD_INLINE_REVIEW_CASE')=='depth-stylesheet'
  spec=importlib.util.spec_from_file_location('fragments_original_inline_input',ROOT/'experiments/ladybird-native-inline-style/exercise.py')
  module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
  result=module.exercise(q,trace,stage,boot,*args)
  d=Driver(q,trace,stage,boot,result)
  from review_cases import run as review_run
  review_run(d,lambda *keys:None,result,resume='end')
  from retirement_stress import run as retirement_run
  retirement_run(d,result)
  result['passed']=True;return result
 if phase=='completion':
  assert os.getenv('LADYBIRD_COMPLETION_FOCUSED') is not None
  return parent.exercise(q,trace,stage,boot,*args)
 result=dict(passed=False,development=True,checks=[],scanout_sha256={}) if phase else parent.exercise(q,trace,stage,boot,*args)
 result['passed']=False;result['fragments']={};d=Driver(q,trace,stage,boot,result)
 d.wait(r'BROWSER\|READY\|interactive-local-forms');d.settled(0)
 if phase=='retire-stress':
  from retirement_stress import run
  run(d,result);result['passed']=True;return result
 if phase=='fragment-cases':
  from fragment_cases import run
  run(d,lambda *keys:result['fragments'].update({key:True for key in keys}),result)
  result['passed']=True;return result
 if phase in ('review-red','review','review-tail','review-end'):
  from review_cases import run
  run(d,lambda *keys:None,result,red=phase=='review-red',resume='end' if phase=='review-end' else phase=='review-tail');result['passed']=True;return result
 def passed(*keys):
  for key in keys:result['fragments'][key]=True
  (stage/f'boot-{boot}-fragment-observations.json').write_text(json.dumps(result,indent=2)+'\n')
 def action(name,page_start):
  start=d.fclick('hash-'+name,page_start)
  d.fcheck('sync',start);d.fcheck('microtask-before-event',start);d.fcheck('event',start);d.settled(start)
  assert not any(m in d.output()[start:] for m in ('NHTTPS|LOADING','WINDOW|REALM|','COMPLETE|START|'))
  d.fcheck('state-preserved',start);return start
 before_requests=d.requests('/fragments-core.html')
 page=d.load('/fragments-core.html');d.fcheck('location',page);d.fcheck('constructor',page)
 passed('location')
 start=d.flink('fragment-link-one',page);d.fcheck('event',start);d.settled(start);assert d.scroll()>500
 assert 'NHTTPS|LOADING' not in d.output()[start:];d.fsnapshot('links');passed('links')
 cursor=len(d.output());d.keys(['alt','left']);d.settled(cursor);assert d.scroll()==0
 start=action('two',page);assert d.scroll()>700;pixels=d.fsnapshot('hash-two');assert sum(pixels[i:i+3]==b'\x00\xaa\x99' for i in range(0,len(pixels),3))>500,'actual target style was not painted'
 passed('hash-event','hash-order','no-reload','state-preserved')
 # Save a non-anchor scroll offset. Traversal must restore it, not re-scroll
 # to the fragment and not create another Window/document.
 cursor=len(d.output());d.keys(['pgdn']);d.wait(frame_pattern(),cursor);saved=d.scroll()
 cursor=len(d.output());d.keys(['alt','left']);d.settled(cursor);assert d.scroll()==0,d.scroll()
 assert 'NHTTPS|LOADING' not in d.output()[cursor:];d.fsnapshot('back')
 cursor=len(d.output());d.keys(['alt','right']);d.settled(cursor);assert abs(d.scroll()-saved)<1,(d.scroll(),saved)
 assert 'NHTTPS|LOADING' not in d.output()[cursor:];d.fsnapshot('forward');passed('back-scroll','forward-scroll')
 start=d.fclick('hash-same',page);d.fcheck('same-noop',start);passed('same-hash-noop')
 action('empty',page);assert d.scroll()==0;passed('hash-empty')
 action('top',page);assert d.scroll()==0;passed('top')
 action('missing',page);assert d.scroll()==d.last_click_scroll,(d.scroll(),d.last_click_scroll);d.fsnapshot('missing');passed('missing')
 action('unicode',page);assert d.scroll()>1000;d.fsnapshot('unicode');passed('unicode')
 start=d.fclick('hash-bounds',page);d.fcheck('bounds',start);passed('bounds')
 start=d.fclick('hash-reentrant',page);end=d.fcheck('reentrant-returned',start);d.fcheck('change',end);d.settled(start);d.fsnapshot('reentrant');passed('reentrant')
 assert d.requests('/fragments-core.html')==before_requests+1,'same-document actions caused an actual TLS refetch'
 result['checks'].append('Actual Location/hash, queued trusted HashChangeEvent/Promise order, bounded URL mutation and reentrant callbacks preserve Document state')
 result['checks'].append('Live same-document Back/Forward restore actual non-anchor scroll offsets without refetch or realm replacement')
 # A different document ensures this is initial fragment loading, not another
 # same-document address change.
 d.load('/fragments-other.html');page=d.load('/fragments-core.html#two');d.fcheck('location',page)
 assert d.scroll()>700 and 'NHTTPS|PAGE|' in d.output()[page:];d.fsnapshot('initial');passed('initial')
 cursor=len(d.output());d.keys(['ctrl','r']);d.settled(cursor)
 assert 'NHTTPS|PAGE|' in d.output()[cursor:];d.fsnapshot('reload');passed('reload-replacement')
 if phase!='core':
  from fragment_cases import run
  run(d,passed,result)
  from review_cases import run as review_run
  review_run(d,passed,result)
 start=d.load('resource://ladybird-demo/first-page');d.keys(['f8']);d.wait(r'WINDOW\|CHECK\|retired-realms-collected',start);passed('retired-realms')
 result['passed']=True;return result
