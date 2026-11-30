# SPDX-License-Identifier: BSD-2-Clause
import importlib.util
from prepare import BLOCKING_SOURCE
spec=importlib.util.spec_from_file_location('completion_blocking_gated',BLOCKING_SOURCE/'gated_exercise.py')
parent=importlib.util.module_from_spec(spec);spec.loader.exec_module(parent)
def exercise(*args):return parent.exercise(*args)

def completion(q,trace,stage,boot,result,phase):
 import gates,json,re,time
 from driver import Driver
 from frame_sync import frame_pattern
 d=Driver(q,trace,stage,boot,result)
 def passed(name):
  result['completion'][name]=True
  (stage/f'boot-{boot}-completion-observations.json').write_text(json.dumps(result,indent=2)+'\n')
 try:
  if phase in (None,'waits'):
   path='/completion-dcl.png';gates.arm(path);start=d.address('/completion-dcl-image.html')
   d.ccheck('dcl-image-created',start);gates.wait_entered(path)
   # An actual held network response, not a timer, establishes the pending state.
   assert 'NHTTPS|CHECK|completion-load-after-image' not in d.output()[start:]
   assert 'HISTORY|SETTLED' not in d.output()[start:]
   d.cgc();result['completion_input_ms']=d.cclick('alive',start);d.csnapshot('dcl-image-pending')
   gates.release(path);d.ccheck('load-after-image',start);d.ccheck('dcl-image-done',start);d.idle(start);d.csnapshot('dcl-image-complete')
   result['completion']['dcl-resource-wait']=True;result['completion']['pending-input-gc']=True
   result['checks'].append('DCL-created image delays real upstream load; input and forced GC work while its TLS response is held')
   resources=('/completion-wait.css','/completion-defer.js','/completion-async.js','/completion-wait.jpg')
   for path in resources:gates.arm(path)
   start=d.address('/completion-phases.html');d.ccheck('phases-interactive',start)
   for index,path in enumerate(resources):
    gates.wait_entered(path);d.cgc()
    assert 'NHTTPS|CHECK|completion-phases-loaded' not in d.output()[start:]
    assert 'HISTORY|SETTLED' not in d.output()[start:]
    if index<2:assert 'NHTTPS|CHECK|completion-phases-dcl' not in d.output()[start:]
    if index==2:d.ccheck('phases-dcl',start)
    if index==3:
     d.ccheck('async-ready',start);d.cclick('alive',start);d.csnapshot('phases-pending')
    gates.release(path)
   for label in ('deferred-ready','async-ready','phases-loaded','phases-order','phases-done'):d.ccheck(label,start)
   d.idle(start);d.csnapshot('phases-complete')
   for name in ('stylesheet-before-defer','defer-before-dcl','asap-before-load','image-before-load','phase-promise-order'):passed(name)
   result['checks'].append('Real EndState waits for held stylesheet, deferred classic, ASAP classic and JPEG with Promise checkpoints and interactive input')
  if phase in (None,'stop'):
   path='/completion-stop.png';gates.arm(path);start=d.address('/completion-stop.html');d.ccheck('stop-dcl',start);gates.wait_entered(path);d.cgc();d.cclick('alive',start)
   cursor=len(d.output());d.keys(['esc']);d.wait(r'NHTTPS\|STOPPED',cursor)
   for label in ('stop-load','stop-show','stop-state','stop-done'):d.ccheck(label,start)
   d.wait(frame_pattern(),d.ccheck('stop-done',start));d.csnapshot('stopped')
   segment=d.output()[start:]
   for label in ('stop-dcl','stop-load','stop-show'):assert segment.count('NHTTPS|CHECK|completion-'+label+'|ok=1')==1
   gates.release(path);cursor=d.load('/completion-core.html');d.ccheck('probe-done',cursor)
   assert d.output()[start:].count('NHTTPS|CHECK|completion-stop-load|ok=1')==1
   passed('stop-held-completion');result['checks'].append('Native Escape cancels held image completion, finishes events once and preserves the usable partial page')
  if phase in (None,'stop','reentrant-stop'):
   phases=('interactive',) if phase=='reentrant-stop' else ('interactive','defer','dcl','complete','load','pageshow','defer-micro','dcl-micro')
   for point in phases:
    start=d.address('/completion-stop-'+point+'.html')
    d.ccheck('callback-trigger',start);d.ccheck('callback-returned',start)
    done=d.ccheck('callback-done',start);d.wait(frame_pattern(),done);d.csnapshot('stop-'+point)
    segment=d.output()[start:]
    for label in ('callback-dcl-once','callback-load-once','callback-show-once'):assert segment.count('NHTTPS|CHECK|completion-'+label+'|ok=1')==1
    assert 'NHTTPS|STOPPED' in segment
    d.ccheck('callback-stop-state',start);passed('stop-callback-'+point)
    cursor=d.load('/completion-core.html');d.ccheck('probe-done',cursor)
   result['checks'].append('Synchronous native Stop inside actual readiness, deferred-script, DCL, load and pageshow callbacks does not restart completion')
  if phase in (None,'navigation'):
   for point in ('interactive','defer','dcl','complete','load','pageshow','defer-micro','dcl-micro'):
    start=d.address('/completion-navigate-'+point+'.html')
    action=d.wait(r'COMPLETE\|ACTION\|name=navigate[^\r\n]*\n',start)
    d.ccheck('callback-returned',start);d.wait(r'BROWSER\|PAGE\|id=0',action);d.settled(action);d.csnapshot('navigate-'+point)
    tail=d.output()[action:]
    assert not re.search(r'NHTTPS\|CHECK\|completion-(?:old-event|callback-(?:dcl|load|show)-once)',tail),tail[-3000:]
    if point!='interactive':assert 'COMPLETE|CANCELED|timer-stopped' in tail
    cursor=len(d.output());d.keys(['f8']);d.wait(r'WINDOW\|CHECK\|retired-realms-collected',cursor)
    passed('navigate-callback-'+point)
   result['checks'].append('Synchronous native navigation in every completion phase retires old EndState, timers, queued events and actual realms')
   # Give each history entry its own delayed asset, so both Back and Forward
   # must preserve a real positive scroll offset while completion is pending.
   def finished_stop(start):
    done=d.ccheck('stop-done',start);d.wait(frame_pattern(),done)
   def scroll(pages):
    value=0
    for _ in range(pages):
     cursor=len(d.output());d.keys(['pgdn']);end=d.wait(r'BROWSER\|SCROLL\|y=(\d+)',cursor);d.wait(frame_pattern(),end)
     value=int(re.findall(r'BROWSER\|SCROLL\|y=(\d+)',d.output()[cursor:])[-1])
    assert value>0;return value
   start=d.load('/completion-long.html');finished_stop(start);back_scroll=scroll(1)
   start=d.load('/completion-long-b.html');finished_stop(start);forward_scroll=scroll(2)
   for direction,path,wanted,label in ((['alt','left'],'/completion-stop.png',back_scroll,'back'),(['alt','right'],'/completion-forward.png',forward_scroll,'forward')):
    gates.arm(path);start=len(d.output());d.keys(direction);d.ccheck('stop-dcl',start);gates.wait_entered(path);d.cgc()
    assert 'HISTORY|SETTLED' not in d.output()[start:]
    d.csnapshot(label+'-pending');gates.release(path)
    d.settled(start);finished_stop(start)
    restored=re.findall(r'HISTORY\|SETTLED\|scroll=(\d+)',d.output()[start:]);assert restored and int(restored[-1])==wanted,(label,wanted,restored)
    d.csnapshot(label+'-restored');passed('held-'+label+'-scroll')
   path='/completion-forward.png';gates.arm(path);start=len(d.output());d.keys(['ctrl','r']);d.ccheck('stop-dcl',start);gates.wait_entered(path)
   cursor=len(d.output());d.keys(['ctrl','r']);d.wait(r'COMPLETE\|CANCELED\|timer-stopped',cursor);d.ccheck('stop-dcl',cursor);d.cgc()
   assert 'NHTTPS|CHECK|completion-stop-load' not in d.output()[start:]
   gates.release(path);d.settled(cursor);finished_stop(cursor);d.csnapshot('reloaded')
   segment=d.output()[start:]
   assert segment.count('NHTTPS|CHECK|completion-stop-dcl|ok=1')==2
   assert segment.count('NHTTPS|CHECK|completion-stop-load|ok=1')==1
   passed('reload-held-completion');result['checks'].append('Held Back/Forward restore genuine positive scroll only after completion; repeated Reload retires the old pending lifecycle')
  if phase in (None,'review'):
   from stop_review_exercise import run
   run(q,trace,stage,boot,result)
 finally:gates.release_all()
