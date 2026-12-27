# SPDX-License-Identifier: BSD-2-Clause
"""Real held TLS/layout, history capacity and lifecycle adversarial cases."""
import re
import gates
from frame_sync import frame_pattern

def history_check(d,name,start):
 return d.wait(r'NHTTPS\|CHECK\|'+re.escape(name)+r'\|ok=1',start)

def run(d,passed,result):
 # Exercise stateful History APIs before navigation and the deliberate
 # 32-entry capacity stress fill the bounded session history.
 page=d.load('/fragments-core.html');start=d.fclick('history-reject',page);history_check(d,'history-reject-atomic',start)
 start=d.fclick('history-push',page);history_check(d,'history-push-state',start);history_check(d,'history-undefined-state',start)
 start=d.fclick('history-replace',page);history_check(d,'history-replace-state',start)
 start=d.fclick('history-push-two',page);history_check(d,'history-push-two-state',start)
 d.stage.joinpath(f'fragment-history-back-{d.boot}').write_text('ready');cursor=len(d.output());d.keys(['alt','left'])
 history_check(d,'history-popstate-event',cursor);history_check(d,'history-popstate-order',cursor);history_check(d,'history-hash-order',cursor);d.settled(cursor)
 assert 'HISTORY|API-COMMIT|kind=push' in d.output()[start:]
 d.stage.joinpath(f'fragment-history-forward-{d.boot}').write_text('ready');cursor=len(d.output());d.keys(['alt','right'])
 history_check(d,'history-popstate-event',cursor);history_check(d,'history-popstate-order',cursor);history_check(d,'history-hash-order',cursor);d.settled(cursor)
 d.fsnapshot('history-state-traversal');passed('history-state-traversal')
 result['checks'].append('History API clones state, keeps push/replace atomic, restores state on same-document Back/Forward, and dispatches popstate before hashchange')
 page=d.load('/fragments-hidden.html')
 start=d.fclick('hash-hidden',page);d.fcheck('sync',start);d.fcheck('event',start);d.settled(start)
 assert d.scroll()==d.last_click_scroll;d.fsnapshot('hidden');passed('hidden-target')
 page=d.load('/fragments-mutate.html')
 start=d.fclick('hash-mutate',page);d.fcheck('event',start);d.settled(start)
 assert d.scroll()>1800;d.fsnapshot('mutated');passed('mutated-target')
 request_count=d.requests('/fragments-core.html')
 page=d.load('/fragments-capacity.html')
 start=d.fclick('hash-capacity',page);end=d.fcheck('capacity-done',start);d.wait(frame_pattern(),end)
 rows=re.findall(r'HISTORY\|COMMIT\|kind=push\|index=(\d+)\|count=(\d+)',d.output()[start:])
 assert len(rows)==36 and rows[-1]==('31','32'),rows
 assert 'NHTTPS|LOADING' not in d.output()[start:] and d.requests('/fragments-core.html')==request_count;passed('capacity')
 result['checks'].append('Hidden and mutated real DOM targets settle correctly;36 real hash changes keep history bounded and preserve event order')
 # A reload creates a new identity even at the exact same base URL. Back to
 # an earlier same-URL entry must fetch rather than reuse the replacement.
 d.load('/fragments-other.html');page=d.load('/fragments-core.html')
 start=d.flink('fragment-link-one',page);d.settled(start)
 start=d.fclick('hash-two',page);d.settled(start)
 cursor=len(d.output());d.keys(['ctrl','r']);d.settled(cursor);assert 'NHTTPS|PAGE|' in d.output()[cursor:]
 cursor=len(d.output());d.keys(['alt','left']);d.settled(cursor)
 assert 'NHTTPS|LOADING' in d.output()[cursor:] and 'WINDOW|REALM|' in d.output()[cursor:]
 d.fsnapshot('reload-back');passed('reload-history-identity')
 result['checks'].append('Reloaded same-URL documents never inherit the earlier live document identity during Back traversal')
 try:
  d.load('/fragments-other.html');gates.arm('/fragments-delay.css');gates.arm('/fragments-delay.png')
  start=d.address('/fragments-delay.html#two');gates.wait_entered('/fragments-delay.css')
  gates.release('/fragments-delay.css');d.fcheck('ready',start);gates.wait_entered('/fragments-delay.png');d.cgc()
  # Location changes during loading replace history but must keep the admitted
  # image request and upstream completion alive for this very same Document.
  cursor=d.fclick('hash-empty',start);d.fcheck('event',cursor)
  cursor=d.fclick('hash-two',start);d.fcheck('event',cursor);d.wait(frame_pattern(),cursor)
  assert 'NHTTPS|LOADING' not in d.output()[cursor:];d.fsnapshot('delayed-pending')
  cursor=len(d.output());gates.release('/fragments-delay.png');d.fcheck('load-once',start);d.settled(cursor)
  rows=re.findall(r'FRAGMENT\|VIEWPORT\|found=1\|y=([\d.-]+)\|scroll=([\d.-]+)\|max=([\d.-]+)',d.output()[cursor:]);assert rows
  y,scroll,maximum=map(float,rows[-1]);assert abs(d.scroll()-min(y,maximum))<1,(d.scroll(),y,maximum)
  d.fsnapshot('delayed-complete');passed('delayed-layout')
  d.load('/fragments-other.html');gates.arm('/fragments-delay.png');start=d.address('/fragments-delay.html#two')
  d.fcheck('ready',start);gates.wait_entered('/fragments-delay.png')
  cursor=len(d.output());d.keys(['home']);end=d.wait(r'BROWSER\|SCROLL\|y=0',cursor);d.wait(frame_pattern(),end);d.cgc()
  d.fsnapshot('user-canceled');cursor=len(d.output());gates.release('/fragments-delay.png');d.fcheck('load-once',start);d.settled(cursor)
  assert d.scroll()==0,d.scroll();passed('user-scroll-cancel')
  d.load('/fragments-other.html');gates.arm('/fragments-delay.png');start=d.address('/fragments-delay.html#two')
  d.fcheck('ready',start);gates.wait_entered('/fragments-delay.png');d.cgc()
  cursor=len(d.output());d.keys(['esc']);d.wait(r'NHTTPS\|STOPPED',cursor);gates.release('/fragments-delay.png')
  d.fcheck('load-once',start);end=d.wait(r'COMPLETE\|DONE\|showing=1\|loaded=1',start);d.wait(frame_pattern(),end)
  d.fsnapshot('stop-held');passed('stop-held')
  result['checks'].append('Actual held CSS/image requests survive same-page changes; layout settlement honors target geometry and explicit user scrolling; Stop completes once')
 finally:gates.release_all()
 # Existing narrowly scoped completion control invokes real native navigation
 # from inside hashchange. No new fixture authority is introduced.
 page=d.load('/completion-fragments-retire.html');cursor=d.fclick('hash-retire',page)
 returned=d.fcheck('retire-returned',cursor);page_end=d.wait(r'BROWSER\|PAGE\|id=0',cursor);d.settled(max(returned,page_end))
 assert 'NHTTPS|CHECK|fragment-change|' not in d.output()[returned:]
 cursor=len(d.output());d.keys(['f8']);d.wait(r'WINDOW\|CHECK\|retired-realms-collected',cursor);passed('retired-hashchange')
 result['checks'].append('Replacement from a real hashchange handler suppresses the second queued old event, Promise and timer; retired realms actually collect')
