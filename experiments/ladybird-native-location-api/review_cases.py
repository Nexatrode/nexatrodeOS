# SPDX-License-Identifier: BSD-2-Clause
import json,re,time
import gates
from frame_sync import frame_pattern
from input_keys import keys_for_character

def run(d,passed,result,red=False,resume=False):
 observed={}
 def note(key,ok):
  observed[key]=bool(ok)
  (d.stage/f'boot-{d.boot}-review-observations.json').write_text(json.dumps(observed,indent=2)+'\n')
  print('REVIEW',key,'GREEN' if ok else 'RED',flush=True)
  if not red:assert ok,key
  if ok:passed('review-'+key)
 def frame():
  at=len(d.output());d.keys(['home']);d.wait(frame_pattern(),at)
 def link(name,start,release=True):
  d.wait(r'FRAGMENT\|LINK\|id='+name+r'\|',start)
  row=re.findall(r'FRAGMENT\|LINK\|id='+name+r'\|x=([\d.-]+)\|y=([\d.-]+)\|w=([\d.-]+)\|h=([\d.-]+)',d.output()[start:])[-1]
  x,y,w,h=map(float,row);py=y+h/2-d.scroll();assert 0<=py<346
  at=len(d.output());d.q.send('input-send-event',{'events':[{'type':'abs','data':{'axis':'x','value':round((52+x+w/2)*32767/800)}},{'type':'abs','data':{'axis':'y','value':round((92+py)*32767/500)}}]});d.wait(frame_pattern(),at)
  at=len(d.output());d.q.send('input-send-event',{'events':[{'type':'btn','data':{'down':down,'button':'left'}} for down in ((True,False) if release else (True,))]});return at
 if not resume:
  # Genuine pending main HTML; cancellation must not cancel the current doc's assets.
  page=d.load('/completion-fragments-review.html');gates.arm('/fragments-review-replacement.html')
  try:
   start=d.address('/fragments-review-replacement.html');gates.wait_entered('/fragments-review-replacement.html');frame()
   at=link('fragment-link-one',page);d.settled(at);gates.release('/fragments-review-replacement.html');time.sleep(.5)
   # Draining an ordinary native event ensures a response turn has run.
   frame();text=d.output()[at:]
   note('pending-main',not re.search(r'NHTTPS\|PAGE\|.*url=[^\r\n]*replacement',text) and 'STALE-NAVIGATION-SUPPRESSED' in text)
  finally:gates.release_all()
  page=d.load('/completion-fragments-review.html');at=link('fragment-link-cancel',page);time.sleep(.2);frame()
  note('click-cancel','review-cancel-click|ok=1' in d.output()[at:] and 'FRAGMENT|NAVIGATED' not in d.output()[at:])
  page=d.load('/completion-fragments-review.html');at=link('fragment-link-rewrite',page);d.settled(at)
  note('click-rewrite','review-rewrite-click|ok=1' in d.output()[at:] and 'url=' in d.output()[at:] and '#two' in d.output()[at:])
  # No JS or hashchange DOM mutations: both explicit same-anchor and #top need capture.
  if not red:
   page=d.load('/completion-fragments-review.html');at=link('fragment-link-one',page,False);d.wait(frame_pattern(),at)
   assert 'FRAGMENT|NAVIGATED' not in d.output()[at:]
   at=len(d.output());d.q.send('input-send-event',{'events':[{'type':'abs','data':{'axis':'x','value':200}},{'type':'abs','data':{'axis':'y','value':200}},{'type':'btn','data':{'down':False,'button':'left'}}]});d.wait(frame_pattern(),at)
   assert 'FRAGMENT|NAVIGATED' not in d.output()[at:]
   at=link('fragment-link-retire',page);d.wait(r'BROWSER\|PAGE\|id=0',at);d.settled(at)
   assert 'FRAGMENT|NAVIGATED' not in d.output()[at:]
  page=d.load('/fragments-review-static.html#one');at=len(d.output());d.keys(['pgdn']);d.wait(frame_pattern(),at);at=d.address('/fragments-review-static.html#one');d.settled(at)
  anchor=d.scroll();at=d.address('/fragments-review-static.html#absent');d.settled(at);at=d.address('/fragments-review-static.html#top');d.settled(at)
  note('clean-scroll',anchor<1100 and d.scroll()==0)
  page=d.load('/completion-fragments-review.html');at=d.fclick('review-focus',page);d.wait(r'NHTTPS\|CHECK\|review-sync-target\|ok=[01]',at);d.settled(at)
  note('sync-target','review-sync-target|ok=1' in d.output()[at:])
  if not red:d.fsnapshot('review-target')
 if resume!='end':
  page=d.load('/fragments-review-initial.html#two');note('parser-focus',300<d.scroll()<1300)
  try:
   gates.arm('/fragments-review.png');page=d.address('/fragments-review-held.html');d.wait(r'NHTTPS\|CHECK\|review-ready\|ok=1',page);gates.wait_entered('/fragments-review.png')
   at=d.fclick('review-two',page);d.wait(r'NHTTPS\|CHECK\|review-trusted-hash\|ok=1',at)
   note('activation','HISTORY|COMMIT|kind=push' in d.output()[at:]);gates.release('/fragments-review.png');d.settled(at)
  finally:gates.release_all()
  if not red:
   try:
    gates.arm('/fragments-review.png');at=d.address('/fragments-review-parser.html');d.wait(r'NHTTPS\|CHECK\|review-parser-hashes\|ok=1',at);gates.wait_entered('/fragments-review.png')
    commits=re.findall(r'HISTORY\|COMMIT\|kind=(\w+)[^\n]*',d.output()[at:]);assert commits[-2:]==['replace','replace'],commits
    gates.release('/fragments-review.png');d.settled(at)
   finally:gates.release_all()
  d.load('/fragments-other.html');at=d.address('resource://ladybird-demo/first-page#bottom')
  if red:time.sleep(.3);frame()
  else:d.settled(at)
  packaged_ok='BROWSER|PAGE|id=0' in d.output()[at:] and 'url=resource://ladybird-demo/first-page#bottom' in d.output()[at:]
  if not red:
   at=len(d.output());d.keys(['ctrl','r']);d.settled(at);assert 'url=resource://ladybird-demo/first-page#bottom' in d.output()[at:]
   d.load('/fragments-other.html');at=len(d.output());d.keys(['alt','left']);d.settled(at);assert 'url=resource://ladybird-demo/first-page#bottom' in d.output()[at:]
   d.fsnapshot('review-packaged')
  note('packaged',packaged_ok)
  page=d.load('/fragments-review-static.html#one');at=d.address('/fragments-review-static.html');d.settled(at)
  note('fragment-free','NHTTPS|LOADING' in d.output()[at:] and 'WINDOW|REALM|' in d.output()[at:])
  at=d.load('/fragments-review-redirect#two');note('redirect','#two' in d.output()[at:] and d.scroll()>1000)
 # Literal backslash comes from real Location.hash; transport must not reject it.
 page=d.load('/fragments-review-backslash.html');at=len(d.output());d.keys(['ctrl','r'])
 if red:time.sleep(.2);frame()
 else:d.settled(at)
 note('transport-fragment','NHTTPS|LOADING' in d.output()[at:] and 'unprovided-local-address' not in d.output()[at:])
 # Overcapacity input via real virtual keyboard, in bounded batches (no clipboard).
 page=d.load('/fragments-review-static.html#one');at=len(d.output());d.keys(['ctrl','l']);d.wait(frame_pattern(),d.wait(r'BROWSER\|ADDRESS-FOCUS',at))
 url='https://10.0.2.2:'+str(json.loads((d.stage/'fixture.json').read_text())['good_port'])+'/fragments-review-static.html#'+'x'*2048
 for i in range(0,len(url),8):
  at=len(d.output());events=[]
  for c in url[i:i+8]:
   names=keys_for_character(c)
   events.extend({'type':'key','data':{'down':down,'key':{'type':'qcode','data':n}}} for down,items in ((True,names),(False,names[::-1])) for n in items)
  d.q.send('input-send-event',{'events':events})
  count=sum(len(keys_for_character(c)) for c in url[i:i+8]);cursor=at
  for _ in range(count):cursor=d.wait(frame_pattern().replace(r'PAINT\|FRAME\|',r'PAINT\|FRAME\|phase=100\|'),cursor)
 at=len(d.output());d.keys(['ret']);time.sleep(.2);d.keys(['esc']);frame()
 note('address-overflow','BROWSER|ADDRESS-REJECTED|too-long' in d.output()[at:] and 'FRAGMENT|NAVIGATED' not in d.output()[at:])
 page=d.load('/fragments-review-static.html');at=d.address('/fragments-review-static.html#one');d.settled(at);before=d.scroll();at=len(d.output());d.keys(['pgdn']);d.wait(frame_pattern(),at)
 note('address-focus',d.scroll()>before)
 at=len(d.output());d.keys(['home']);d.wait(r'BROWSER\|SCROLL\|y=0',at);d.wait(frame_pattern(),at)
 page=d.load('/fragments-review-static.html#named-input');named_ok=d.scroll()==0
 if not red:
  at=d.address('/fragments-review-static.html#legacy');d.settled(at);assert d.scroll()>1000
 note('named-anchor',named_ok)
 result['review']=observed
 result['checks'].append('Single-review native navigation regressions: main-load ordering, trusted click cancellation, clean target geometry, focus, activation, packaged URLs, transport and bounded address input')
