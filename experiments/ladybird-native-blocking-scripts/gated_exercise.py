# SPDX-License-Identifier: BSD-2-Clause
"""Hold real HTTPS responses while exercising the live native parser."""
import json
import gates
from driver import Driver
from frame_sync import frame_pattern

def exercise(q,trace,stage,boot,result,phase):
 d=Driver(q,trace,stage,boot,result)
 def save():(stage/f'boot-{boot}-blocking-observations.json').write_text(json.dumps(result,indent=2)+'\n')
 def passed(name):result['blocking'][name]=True;save()
 def hold(page,resource):
  gates.arm(resource);start=d.address('/blocking-'+page+'.html')
  d.wait(r'BLOCK\|PAUSED\|',start);gates.wait_entered(resource)
  end=d.wait(r'NHTTPS\|PAGE\|',start);d.wait(frame_pattern(),end)
  assert 'HISTORY|SETTLED' not in d.output()[start:]
  d.gc();return start
 try:
  if phase in (None,'packaged','packaged-stop'):
   start=len(d.output());d.keys(['alt','f7']);end=d.wait(r'BLOCK\|LOCAL-STOP\|relayout-complete',start);d.wait(frame_pattern(),end)
   segment=d.output()[start:];assert 'BLOCK|PAUSED|' in segment and 'BLOCK|CANCELED|' in segment and 'NHTTPS|STOPPED' in segment
   assert 'BLOCK|PACKAGED|complete' not in segment
   d.snapshot('packaged-stopped');cursor=d.load('/blocking-core.html');d.check('core-done',cursor)
   passed('packaged-stop-relayout');result['checks'].append('Native local early pause, actual Stop, forced GC and invalidated-layout redraw; valid navigation afterward')
  if phase in (None,'packaged'):
   start=len(d.output());d.keys(['alt','f6']);d.wait(r'BLOCK\|PACKAGED\|complete',start);d.settled(start)
   segment=d.output()[start:];assert 'BLOCK|PAUSED|' in segment and segment.count('HISTORY|COMMIT|')==1 and segment.count('BLOCK|PACKAGED|complete')==1
   d.snapshot('packaged-complete');passed('packaged-blocking-eof');result['checks'].append('Ordinary packaged script pauses local parser and local setup/history finish once after EOF')
  if phase in (None,'gates','order'):
   path='/blocking-order-a.js';start=hold('order',path)
   assert 'NHTTPS|CHECK|blocking-a|' not in d.output()[start:]
   result['blocking_input_ms']=d.click('alive',start);d.snapshot('ordered-pending');save()
   gates.release(path)
   for label in ('a','micro','middle','b','dcl','order-all','order-done','named-timer'):d.check(label,start)
   d.idle(start);pixels=d.snapshot('ordered-complete')
   ink=sum(pixels[i:i+3]==bytes.fromhex('39a85a') for i in range(0,len(pixels),3))
   assert ink>1000,ink
   result['blocking_eof_style_pixels']=ink
   for name in ('ordered-blockers','microtask-before-tail','named-record-timer','responsive-pending-input','pending-forced-gc','eof-styles'):passed(name)
   result['checks'].append('Held native parser: input and GC before release; ordered classics, Promise, timer, readiness and actual EOF style pixels')
  if phase in (None,'gates','style'):
   path='/blocking-style.css';start=hold('style',path)
   assert 'NHTTPS|CHECK|blocking-style-ready|' not in d.output()[start:]
   d.click('alive',start);d.snapshot('style-pending');gates.release(path)
   d.check('style-ready',start);d.check('style-done',start);d.idle(start);d.snapshot('style-complete')
   passed('stylesheet-inline-wait');result['checks'].append('Inline classic waits on actual upstream blocking stylesheet set; pending input and forced GC')
  if phase in (None,'gates','head'):
   path='/blocking-head.js';start=hold('head',path)
   d.snapshot('head-pending');cursor=len(d.output());d.keys(['ctrl','l']);d.wait(r'BROWSER\|ADDRESS-FOCUS',cursor);d.keys(['esc'])
   gates.release(path);d.check('head-before-body',start);d.check('head-done',start);d.settled(start);d.snapshot('head-complete')
   passed('head-before-body');result['checks'].append('No-body head blocker keeps chrome and GC usable; parser later creates body')
  if phase in (None,'gates','errors'):
   start=d.load('/blocking-errors.html');d.check('errors-done',start);d.snapshot('resource-errors')
   passed('failed-blockers-resume');result['checks'].append('Bad MIME, missing external and thrown classic all resume actual parser and reach load')
  if phase in (None,'gates','stop'):
   path='/blocking-stop.js';start=hold('stop',path);cursor=len(d.output());d.keys(['esc']);d.wait(r'NHTTPS\|STOPPED',cursor)
   assert 'BLOCK|CANCELED|' in d.output()[cursor:]
   d.click('alive',start);d.snapshot('stopped');gates.release(path)
   cursor=d.load('/blocking-core.html');d.check('core-done',cursor)
   assert 'blocking-stop-script-executed' not in d.output()[start:] and 'blocking-stop-tail-executed' not in d.output()[start:]
   passed('stop-pending-parser');result['checks'].append('Stop cancels held parser, preserves partial-page input and suppresses stopped external/tail')
  if phase in (None,'lifecycle','reload'):
   path='/blocking-core.js';start=hold('core',path);cursor=len(d.output());d.keys(['ctrl','r'])
   d.wait(r'BLOCK\|CANCELED\|',cursor,timeout=3)
   d.wait(r'BLOCK\|PAUSED\|',cursor);d.wait(r'NHTTPS\|PAGE\|',cursor)
   assert 'NHTTPS|CHECK|blocking-before-tail|' not in d.output()[start:]
   gates.release(path);d.check('core-done',cursor);d.settled(cursor);d.snapshot('reloaded')
   segment=d.output()[start:]
   assert segment.count('NHTTPS|CHECK|blocking-before-tail|ok=1')==1
   assert segment.count('BLOCK|FRONTEND-EOF|')==1
   passed('reload-pending-parser');result['checks'].append('Reload aborts old held parser before new HTML is fetched; only replacement external and EOF run')
  if phase in (None,'lifecycle','navigation'):
   path='/blocking-navigation.js';start=hold('navigation',path)
   cursor=d.load('resource://ladybird-demo/first-page');assert 'BLOCK|CANCELED|' in d.output()[start:cursor+1000] or 'BLOCK|CANCELED|' in d.output()[start:]
   gates.release(path)
   cursor=d.load('/blocking-core.html');d.check('core-done',cursor)
   assert 'blocking-navigation-script-executed' not in d.output()[start:] and 'blocking-navigation-tail-executed' not in d.output()[start:]
   passed('navigation-pending-parser');result['checks'].append('Local navigation retires held parser and late completion cannot execute old external/tail')
  if phase in (None,'lifecycle','reentrant'):
   cursor=len(d.output());d.keys(['alt','f4']);d.wait(r'INLINE\|PARSE-NAVIGATION-PROBE\|armed',cursor)
   start=d.load('/blocking-reentrant.html');d.wait(r'INLINE\|CHECK\|error-navigation-restored-old-currentScript-and-released-probe',start)
   segment=d.output()[start:];assert 'BLOCK|CANCELED|' in segment and 'url=resource://ladybird-demo/first-page' in segment
   d.snapshot('reentrant-navigation');passed('reentrant-error-navigation');result['checks'].append('External classic ErrorEvent navigates synchronously; old parser/tail and currentScript unwind safely')
  if phase in (None,'lifecycle','quota'):
   for name,reason in (('node','HTML exceeds the native page limit'),('byte','HTML text exceeds the native page limit')):
    path='/blocking-quota.js';start=hold(name+'-quota',path);gates.release(path)
    d.check('quota-ran',start);d.wait(r'SITE\|PAGE-ERROR\|reason='+reason,start);d.settled(start);d.snapshot(name+'-quota')
    assert 'blocking-quota-tail-executed' not in d.output()[start:]
    cursor=d.load('/blocking-core.html');d.check('core-done',cursor);passed(name+'-quota-across-resume')
   result['checks'].append('Native node and UTF-8 text quotas accumulate across waits and recover to a valid subsequent document')
 finally:
  gates.release_all();save()
