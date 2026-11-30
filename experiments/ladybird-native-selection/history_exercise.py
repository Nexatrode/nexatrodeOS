# SPDX-License-Identifier: BSD-2-Clause
"""Drive real VirtIO events; observe native history, geometry, and guest scanout."""
import hashlib,json,os,re,subprocess,time
from input_keys import keys_for_character
from frame_sync import frame_pattern

def exercise(q,trace,stage,boot,*args):
 result=dict(passed=False,development=bool(os.getenv('LADYBIRD_HISTORY_FOCUS_ONLY') or os.getenv('LADYBIRD_HISTORY_NAV_ONLY')),checks=[],scanout_sha256={},history={},focus={})
 cfg=json.loads((stage/'fixture.json').read_text());origin=f'https://10.0.2.2:{cfg["good_port"]}'
 def output():
  text=trace.read_text(errors='replace') if trace.exists() else ''
  assert not any(s in text for s in ('LADYBIRD|FAIL|','MON|ERROR','VMFault','WINDOW|STALE-CALLBACK|FAIL','SCRIPT|OLD-DOCUMENT-EVAL','SCRIPT|JS-ASSERT-ERROR')),text[-5500:]
  return text
 def wait(pattern,start=0,timeout=55):
  end=time.monotonic()+timeout
  while time.monotonic()<end:
   m=re.search(pattern,output()[start:])
   if m:return m
   time.sleep(.06)
  raise TimeoutError(pattern+': '+output()[-5000:])
 def events(items):q.send('input-send-event',{'events':items})
 def key(name):events([{'type':'key','data':{'down':v,'key':{'type':'qcode','data':name}}} for v in (True,False)])
 def combo(*names):events([{'type':'key','data':{'down':v,'key':{'type':'qcode','data':name}}} for v,ns in ((True,names),(False,names[::-1])) for name in ns])
 def click(x,y):
  events([{'type':'abs','data':{'axis':axis,'value':round(value*32767/(size-1))}} for axis,value,size in (('x',x*2,1600),('y',y*2,1000))]);time.sleep(.08)
  for down in (True,False):events([{'type':'btn','data':{'down':down,'button':'left'}}]);time.sleep(.06)
 def address(url):
  start=len(output());combo('ctrl','l');wait(r'BROWSER\|ADDRESS-FOCUS',start)
  for c in url:
   names=keys_for_character(c)
   if len(names)>1:combo(*names)
   else:key(names[0])
   time.sleep(.015)
  key('ret');return start
 commit_re=r'HISTORY\|COMMIT\|kind=(\w+)\|index=(\d+)\|count=(\d+)\|wanted=([\d.-]+)\|scroll=([\d.-]+)\|url=([^\r\n]+)'
 def state():
  matches=list(re.finditer(commit_re,output()));assert matches
  m=matches[-1];return dict(kind=m[1],index=int(m[2]),count=int(m[3]),wanted=float(m[4]),scroll=float(m[5]),url=m[6])
 def committed(start,url=None,kind=None):
  wait(commit_re,start)
  if url:wait(r'HISTORY\|COMMIT\|[^\r\n]*\|url='+re.escape(url)+r'(?:\r?\n)',start)
  settled=wait(r'HISTORY\|SETTLED\|scroll=',start);wait(frame_pattern(),start+settled.end())
  s=state();assert s['count']<=32
  if url:assert s['url']==url,s
  if kind:assert s['kind']==kind,s
  return s
 def load(path,kind='push'):
  url=path if '://' in path else origin+path
  return committed(address(url),url,kind)
 def scroll_value(start=0):
  matches=re.findall(frame_pattern(),output()[start:]);assert matches
  return float(matches[-1])
 def scroll(n):
  def step(name):
   start=len(output());key(name);m=wait(r'BROWSER\|SCROLL\|y=([\d.-]+)\r?\n',start)
   wanted=float(m[1]);wait(frame_pattern(wanted),start+m.end());return wanted
  if n:
   wanted=step('home')
  else:
   wanted=-1
   for _ in range(16):
    wanted=step('pgup')
    if wanted==0:break
   assert wanted==0,'bounded PageUp did not reach page start'
  for _ in range(n):wanted=step('pgdn')
  return wanted
 def assert_scroll(expected,start=0):
  actual=scroll_value(start);assert abs(actual-expected)<=1,(actual,expected,output()[-1000:])
 def nav(direction,button=False):
  start=len(output())
  if button:click(60 if direction<0 else 110,76)
  else:combo('alt','left' if direction<0 else 'right')
  return committed(start,kind='traverse')
 def reload():
  start=len(output());combo('ctrl','r');return committed(start)
 def snapshot(name,focused=False):
  objects=q.send('qom-list',{'path':'/machine/peripheral'})['return'];devices=[x['name'] for x in objects if 'virtio-gpu' in x.get('type','') or 'virtio-ramfb' in x.get('type','')];device={'device':devices[0]} if len(devices)==1 else {}
  temporary=trace.parent/'history.ppm';q.send('screendump',{'filename':str(temporary),**device});raw=temporary.read_bytes();head=re.match(rb'P6\s+(\d+)\s+(\d+)\s+255\s',raw);assert head and tuple(map(int,head.groups()))==(1600,1000)
  path=stage/f'boot-{boot}-{name}.ppm';path.write_bytes(raw);subprocess.run(['magick',str(path),str(path.with_suffix('.png'))],check=True,timeout=20)
  result['scanout_sha256'][name]=hashlib.sha256(raw).hexdigest()
  if focused:
   pixels=raw[head.end():];count=sum(pixels[(y*1600+x)*3:(y*1600+x)*3+3]==bytes((20,137,145)) for y in range(184,876) for x in range(104,1496));assert count>100,('focused control not visible',count)
 def tab(reverse=False):
  start=len(output());combo('shift','tab') if reverse else key('tab');wait(frame_pattern(),start);time.sleep(.08);return start
 def focus_tests():
  load('/focus.html');start=tab(True);snapshot('fresh-reverse-focus',True)
  m=wait(r'HISTORY\|FOCUS-REVEAL\|y=([\d.]+)\|h=([\d.]+)\|scroll=([\d.]+)\|id=duplicate',start,4)
  y,h,offset=map(float,m.groups());assert y>1300 and offset>700 and 0<=y-offset<=346-h,(y,h,offset)
  result['focus']['fresh_reverse_tab']=True;result['checks'].append('Fresh Shift+Tab selects and reveals the last enabled control')
  load('/focus.html');tab();assert_scroll(0);tab();assert_scroll(0);result['focus']['first_duplicate_does_not_jump']=True
  start=tab();snapshot('idless-focus',True);m=wait(r'HISTORY\|FOCUS-REVEAL\|y=([\d.]+)\|h=([\d.]+)\|scroll=([\d.]+)\|id=\r?\n',start,4)
  y,h,offset=map(float,m.groups());assert offset>0 and y>=offset and y+h<=offset+346
  key('x');wait(r'NHTTPS\|VALUE\|Adax',start);result['focus']['offscreen_idless_edit']=True
  start=tab();snapshot('duplicate-focus',True);m=wait(r'HISTORY\|FOCUS-REVEAL\|y=([\d.]+)\|h=([\d.]+)\|scroll=([\d.]+)\|id=duplicate',start)
  y,h,offset=map(float,m.groups());assert offset>700 and 0<=y-offset<=346-h
  key('spc');wait(r'NHTTPS\|CHECK\|offscreen-click\|ok=1',start);result['focus']['offscreen_duplicate_click']=True
  tab(True);snapshot('reverse-focus',True);assert scroll_value()<offset;result['focus']['reverse_tab']=True
  load('/focus-single.html');start=tab();snapshot('single-focus',True);first=scroll_value();assert first>0
  scroll(0);assert_scroll(0);start=tab();snapshot('same-control-wrap',True);assert_scroll(first,start)
  assert output().count('NHTTPS|CHECK|single-focus|ok=1')==1
  key('x');wait(r'NHTTPS\|VALUE\|Adax',start);result['focus']['same_control_wrap']=True
  result['checks']+=['Tab reveals id-less control and typing works','Duplicate-ID focus reveals actual second button; keyboard click works','Shift+Tab moves viewport back to actual prior control','Same-control wrap reveals focus without an extra focus event']
 wait(r'BROWSER\|READY\|interactive-local-forms');wait(r'RES\|READY');wait(r'SCRIPT\|DOCUMENT-COMPLETE');wait(r'HISTORY\|SETTLED')
 result['checks'].append('Upstream DOM/style/layout startup, packaged resources and native UI boot')
 if os.getenv('LADYBIRD_HISTORY_FOCUS_ONLY'):
  focus_tests();result['passed']=True;return result
 if os.getenv('LADYBIRD_HISTORY_NAV_ONLY'):
  load('/history-a.html');load('/slow.html');load('/history-c.html');wanted=scroll(2)
  start=len(output());combo('alt','left');wait(r'HTTPS\|START',start);combo('alt','right');committed(start,origin+'/history-c.html','traverse');assert_scroll(wanted)
  result['passed']=True;return result
 start=len(output());key('f12');committed(start,origin+'/index.html');wait(r'NHTTPS\|CHECK\|resources\|ok=1',start);wait(r'IMAGE\|DECODE\|mime=image/png',start);wait(r'IMAGE\|DECODE\|mime=image/jpeg',start)
 snapshot('https-controls');result['checks'].append('Native verified TLS, CSS/classic JS/PNG/JPEG load through unchanged engine')
 prior=nav(-1,True);assert prior['url']=='resource://ladybird-demo/first-page'
 fwd=nav(1,True);assert fwd['url']==origin+'/index.html';result['history']['packaged_https']=True;result['checks'].append('Visible Back/Forward traverse packaged and HTTPS entries')
 a=load('/history-a.html');a_scroll=scroll(2);b=load('/history-b.html');b_scroll=scroll(3);c=load('/history-c.html');c_scroll=scroll(1)
 s=nav(-1,True);assert s['url']==b['url'];assert_scroll(b_scroll)
 s=nav(-1);assert s['url']==a['url'];assert_scroll(a_scroll)
 s=nav(1,True);assert s['url']==b['url'];assert_scroll(b_scroll)
 s=nav(1);assert s['url']==c['url'];assert_scroll(c_scroll);snapshot('history-restored')
 result['history']['three_offsets']=True;result['checks'].append('Three HTTPS documents restore independent offsets through buttons and Alt arrows')
 old=state();s=reload();assert s['kind']=='replace' and (s['index'],s['count'])==(old['index'],old['count']);assert_scroll(c_scroll)
 nav(-1);old=state();s=reload();assert (s['index'],s['count'])==(old['index'],old['count']);assert_scroll(b_scroll);nav(1);assert_scroll(c_scroll)
 result['history']['reload_preserves_forward']=True;result['checks'].append('Reload preserves current offset and Forward branch without adding an entry')
 nav(-1);nav(-1);old=state();new=load('/history-c.html');assert new['count']==old['index']+2
 start=len(output());click(110,76);wait(r'HISTORY\|BOUNDARY',start);assert 'HISTORY|COMMIT' not in output()[start:]
 result['history']['truncate_forward']=True;result['checks'].append('New navigation after Back truncates Forward; boundary button does not navigate')
 load('/history-a.html');old=state();load('/history-b.html');nav(-1);old=state()
 start=address(origin+'/missing');wait(r'NHTTPS\|NAVIGATION-FAILED',start);assert state()==old
 s=nav(1);assert s['url']==origin+'/history-b.html';result['history']['failed_push_keeps_branch']=True;result['checks'].append('Failed new HTTP load preserves displayed entry and existing Forward branch')
 before=state();start=address(origin+'/slow.html');wait(r'HTTPS\|START',start);click(60,76);wait(r'HISTORY\|PENDING-PUSH-CANCELED',start);time.sleep(3.2);assert state()==before
 result['history']['back_cancels_pending_push']=True;result['checks'].append('Back cancels uncommitted slow Push without changing history')
 start=address(origin+'/slow.html');wait(r'HTTPS\|START',start);click(735,76);wait(r'NHTTPS\|STOPPED',start);time.sleep(3.2);assert state()==before
 result['history']['stop_no_commit']=True;result['checks'].append('Visible Stop cancels delayed navigation with no late commit')
 a=load('/history-a.html');load('/slow.html');c=load('/history-c.html');current_scroll=scroll(1)
 start=len(output());combo('alt','left');wait(r'HTTPS\|START',start);combo('alt','left');s=committed(start,origin+'/history-a.html','traverse');assert s['index']==a['index'];time.sleep(3.2);assert state()['url']==a['url']
 result['history']['rapid_back']=True;result['checks'].append('Repeated Back supersedes pending traversal using its target index')
 nav(1);nav(1);current_scroll=scroll(2);start=len(output());combo('alt','left');wait(r'HTTPS\|START',start);combo('alt','right');s=committed(start,origin+'/history-c.html','traverse');assert_scroll(current_scroll)
 result['history']['reverse_pending_traversal']=True;result['checks'].append('Forward reverses pending Back and preserves the displayed page offset')
 start=address(origin+'/retry.html');wait(r'NHTTPS\|NAVIGATION-FAILED',start);s=reload();assert s['url']==origin+'/retry.html' and s['kind']=='push';retry=s
 load('/history-c.html');old=state();start=len(output());combo('alt','left');wait(r'NHTTPS\|NAVIGATION-FAILED',start);assert state()==old
 s=reload();assert s['kind']=='traverse' and s['index']==retry['index'] and s['count']==old['count'];nav(1)
 result['history']['failed_traversal_retry']=True;result['checks'].append('Failed traversal keeps committed index; Reload retries that target without duplicating entries')
 d=load('/history-delayed.html');desired=scroll(3);load('/history-b.html');start=len(output());combo('alt','left');s=committed(start,origin+'/history-delayed.html','traverse');assert_scroll(desired);assert re.search(r'HISTORY\|COMMIT\|[^\r\n]*\|scroll=0\|',output()[start:])
 result['history']['delayed_layout_restore']=True;result['checks'].append('Saved scroll survives short initial layout until delayed stylesheet supplies final height')
 load('/history-b.html');start=len(output());combo('alt','left');wait(r'HISTORY\|COMMIT\|[^\r\n]*history-delayed.html',start);wait(r'HISTORY\|COMMIT\|[^\r\n]*\|scroll=0\|',start);key('home');idle=wait(r'SITE\|IDLE\|pending=0',start);wait(frame_pattern(),start+idle.end());assert_scroll(0)
 result['history']['manual_override']=True;result['checks'].append('Manual Home cancels restoration before delayed layout; no later snap back')
 load('/history-a.html');saved=scroll(2);local=load('resource://ladybird-demo/first-page');local_scroll=scroll(1);nav(-1);assert_scroll(saved);nav(1);assert_scroll(local_scroll)
 result['history']['packaged_scroll']=True;result['checks'].append('Packaged and HTTPS pages share independent scroll history')
 load('/history-a.html')
 for _ in range(34):
  old=state();suffix=old['url'].split('/')[-1][8:9];target={'a':'b','b':'c','c':'a'}[suffix]
  start=len(output());tail=output().split('PAINT|CAPTURE|')[-1];match=re.search(r'BROWSER\|LINK-BOX\|x=([\d.]+)\|y=([\d.]+)\|w=([\d.]+)\|h=([\d.]+)',tail);assert match
  x,y,w,h=map(float,match.groups());click(52+x+w/2,92+y+h/2);committed(start,origin+'/history-'+target+'.html','push')
 assert state()['count']==32 and state()['index']==31
 result['history']['bounded_eviction']=True;result['checks'].append('34 native hyperlink navigations evict oldest entries at the 32-entry bound')
 old=state();start=address(origin+'/redirect');s=committed(start,origin+'/index.html','push');assert s['count']==32 and s['index']==31;result['history']['redirect_single_entry']=True;result['checks'].append('Redirect commits only the final URL as one bounded entry')
 start=address(origin+'/unsupported-svg.html');wait(r'SITE\|PAGE-ERROR',start);s=committed(start,origin+'/unsupported-svg.html','push');count=s['count'];s=reload();assert s['kind']=='replace' and s['count']==count;nav(-1)
 result['history']['safe_error_entry']=True;result['checks'].append('Safe error document commits once and Reload replaces it without duplicates')
 focus_tests()
 start=len(output());load('resource://ladybird-demo/first-page');key('f8');wait(r'WINDOW\|CHECK\|retired-realms-collected',start);wait(r'SCRIPT\|CHECK\|retired-sessions-collected',start)
 result['history']['cleanup']=True;result['checks'].append('Old documents/realms/scripts/images collect after history and focus transitions')
 result['passed']=True;(stage/f'boot-{boot}-interaction.json').write_text(json.dumps(result,indent=2)+'\n');return result
