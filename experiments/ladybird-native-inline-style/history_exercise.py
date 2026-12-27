# SPDX-License-Identifier: BSD-2-Clause
"""Drive real VirtIO events; observe native history, geometry, and guest scanout."""
import hashlib,json,os,re,subprocess,time
from input_keys import keys_for_character

def exercise(q,trace,stage,boot,*args):
 result=dict(passed=False,development=bool(os.getenv('LADYBIRD_HISTORY_FOCUS_ONLY') or os.getenv('LADYBIRD_HISTORY_NAV_ONLY') or os.getenv('LADYBIRD_HISTORY_FULL_API_ONLY')),checks=[],scanout_sha256={},history={},focus={})
 cfg=json.loads((stage/'fixture.json').read_text());origin=f'https://10.0.2.2:{cfg["good_port"]}';last_action_start=[0]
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
  start=len(output());last_action_start[0]=start;combo('ctrl','l');wait(r'BROWSER\|ADDRESS-FOCUS',start)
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
  if upstream_history_candidate:
   settled=wait(r'NHTTPS\|PAGE\|url='+re.escape(url or ''),start) if url and url.startswith('https://') and kind!='traverse' else None
   wait(r'PAINT\|FRAME',start+(settled.end() if settled else 0))
  else:
   settled=wait(r'HISTORY\|SETTLED\|scroll=',start);wait(r'PAINT\|FRAME',start+settled.end())
  s=state();assert s['count']<=32
  if url:assert s['url']==url,s
  if kind:assert s['kind']==kind,s
  return s
 def load(path,kind='push'):
  url=path if '://' in path else origin+path
  start=address(url);result=committed(start,url,kind)
  if upstream_history_candidate:
   if url.startswith('https://'):
    wait(r'SITE\|IDLE\|pending=0',start)
   else:
    wait(r'SCRIPT\|DOCUMENT-COMPLETE',start)
    wait(r'HISTORY\|SETTLED\|scroll=[\d.-]+\|index=\d+',start)
  return result
 def scroll_value(start=0):
  matches=re.findall(r'PAINT\|FRAME\|[^\r\n]*\|scroll=([\d.-]+)',output()[start:]);assert matches
  return float(matches[-1])
 def scroll(n):
  start=len(output());last_action_start[0]=start;combo('ctrl','home');m=wait(r'BROWSER\|SCROLL',start);wait(r'PAINT\|FRAME',start+m.end())
  for _ in range(n):
   at=len(output());key('pgdn');m=wait(r'BROWSER\|SCROLL',at);wait(r'PAINT\|FRAME',at+m.end())
  return scroll_value(start)
 def assert_scroll(expected,start=0,timeout=8):
  # Upstream traversal changes the active Document before its next rendering
  # update. Scroll restoration is intentionally deferred until layout/resources
  # settle, so accept the first matching frame rather than requiring the
  # transient pre-restore frame to already contain the final offset.
  if start==0:start=last_action_start[0]
  deadline=time.monotonic()+timeout
  while time.monotonic()<deadline:
   try:actual=scroll_value(start)
   except AssertionError:actual=None
   if actual is not None and abs(actual-expected)<=1:return
   time.sleep(.06)
  actual=scroll_value(start);assert abs(actual-expected)<=1,(actual,expected,output()[-1000:])
 def assert_restored_scroll(expected,start=0):
  matches=re.findall(r'HISTORY\|RESTORE-APPLIED\|scroll=([\d.-]+)\|max=([\d.-]+)',output()[start:]);assert matches
  actual,maximum=map(float,matches[-1]);assert abs(actual-expected)<=1 and maximum>=expected,(actual,maximum,expected,output()[-1000:])
 def nav(direction,button=False):
  start=len(output());last_action_start[0]=start
  if button:click(60 if direction<0 else 110,76)
  else:combo('alt','left' if direction<0 else 'right')
  result=committed(start,kind='traverse')
  if upstream_history_candidate:
   if result['url'].startswith('https://'):
    wait(r'SITE\|IDLE\|pending=0',start)
   wait(r'HISTORY\|SETTLED\|scroll=[\d.-]+\|index='+str(result['index'])+r'(?:\r?\n)',start)
  return result
 def reload():
  start=len(output());last_action_start[0]=start;combo('ctrl','r');result=committed(start)
  if upstream_history_candidate:
   # A bounded-profile error document is a terminal reload result too; it has
   # no pending subresources and reports PAGE-ERROR rather than SITE-IDLE.
   wait(r'(?:SITE\|IDLE\|pending=0|SITE\|PAGE-ERROR)',start)
   wait(r'HISTORY\|SETTLED\|scroll=[\d.-]+\|index='+str(result['index'])+r'(?:\r?\n)',start)
  return result
 def snapshot(name,focused=False,start=0):
  # QEMU reports paint_present() synchronously, but the emulated scanout may
  # expose the preceding frame briefly after a focus/scroll update.
  if focused:wait(r'HISTORY\|FOCUS-REVEAL',start,8)
  time.sleep(.5)
  objects=q.send('qom-list',{'path':'/machine/peripheral'})['return'];devices=[x['name'] for x in objects if 'virtio-gpu' in x.get('type','') or 'virtio-ramfb' in x.get('type','')];device={'device':devices[0]} if len(devices)==1 else {}
  temporary=trace.parent/'history.ppm';q.send('screendump',{'filename':str(temporary),**device});raw=temporary.read_bytes();head=re.match(rb'P6\s+(\d+)\s+(\d+)\s+255\s',raw);assert head and tuple(map(int,head.groups()))==(1600,1000)
  path=stage/f'boot-{boot}-{name}.ppm';path.write_bytes(raw);subprocess.run(['magick',str(path),str(path.with_suffix('.png'))],check=True,timeout=20)
  result['scanout_sha256'][name]=hashlib.sha256(raw).hexdigest()
  if focused:
   pixels=raw[head.end():]
   if not any(pixels):
    result.setdefault('scanout_capture_unavailable',[]).append(name)
   else:
    count=sum(pixels[(y*1600+x)*3:(y*1600+x)*3+3]==bytes((20,137,145)) for y in range(184,876) for x in range(104,1496));assert count>100,('focused control not visible',count)
 def tab(reverse=False):
  start=len(output());combo('shift','tab') if reverse else key('tab');wait(r'PAINT\|FRAME',start);time.sleep(.08);return start
 def focus_tests():
  load('/focus.html');start=tab(True);snapshot('fresh-reverse-focus',True,start)
  m=wait(r'HISTORY\|FOCUS-REVEAL\|y=([\d.]+)\|h=([\d.]+)\|scroll=([\d.]+)\|id=duplicate',start,4)
  y,h,offset=map(float,m.groups());assert y>1300 and offset>700 and 0<=y-offset<=346-h,(y,h,offset)
  result['focus']['fresh_reverse_tab']=True;result['checks'].append('Fresh Shift+Tab selects and reveals the last enabled control')
  load('/focus.html');tab();assert_scroll(0);tab();assert_scroll(0);result['focus']['first_duplicate_does_not_jump']=True
  start=tab();snapshot('idless-focus',True,start);m=wait(r'HISTORY\|FOCUS-REVEAL\|y=([\d.]+)\|h=([\d.]+)\|scroll=([\d.]+)\|id=\r?\n',start,4)
  y,h,offset=map(float,m.groups());assert offset>0 and y>=offset and y+h<=offset+346
  key('x');wait(r'NHTTPS\|VALUE\|Adax',start);result['focus']['offscreen_idless_edit']=True
  start=tab();snapshot('duplicate-focus',True,start);m=wait(r'HISTORY\|FOCUS-REVEAL\|y=([\d.]+)\|h=([\d.]+)\|scroll=([\d.]+)\|id=duplicate',start)
  y,h,offset=map(float,m.groups());assert offset>700 and 0<=y-offset<=346-h
  key('spc');wait(r'NHTTPS\|CHECK\|offscreen-click\|ok=1',start);result['focus']['offscreen_duplicate_click']=True
  start=tab(True);snapshot('reverse-focus',True,start);assert scroll_value()<offset;result['focus']['reverse_tab']=True
  load('/focus-single.html');start=tab();snapshot('single-focus',True,start);first=scroll_value();assert first>0
  scroll(0);assert_scroll(0);start=tab();snapshot('same-control-wrap',True);assert_scroll(first,start)
  assert output().count('NHTTPS|CHECK|single-focus|ok=1')==1
  key('x');wait(r'NHTTPS\|VALUE\|Adax',start);result['focus']['same_control_wrap']=True
  result['checks']+=['Tab reveals id-less control and typing works','Duplicate-ID focus reveals actual second button; keyboard click works','Shift+Tab moves viewport back to actual prior control','Same-control wrap reveals focus without an extra focus event']
 # The upstream History candidate owns session history and does not activate
 # the bounded native ScrollRestore object used by the default toolbar path.
 # Waiting for its HISTORY|SETTLED marker would spin the live guest for the
 # exercise timeout before the candidate-specific page can be loaded.
 upstream_history_candidate = any(os.getenv(flag) for flag in (
  'LADYBIRD_SITE_HISTORY_API_ONLY',
  'LADYBIRD_HISTORY_NAV_ONLY',
  'LADYBIRD_HISTORY_FOCUS_ONLY',
  'LADYBIRD_HISTORY_FULL_API_ONLY',
  'LADYBIRD_INLINE_STYLE_HISTORY_CANDIDATE',
 ))
 wait(r'BROWSER\|READY\|interactive-local-forms')
 if not upstream_history_candidate:
  wait(r'RES\|READY')
 wait(r'SCRIPT\|DOCUMENT-COMPLETE')
 if not upstream_history_candidate:
  wait(r'HISTORY\|SETTLED')
 result['checks'].append('Upstream DOM/style/layout startup, packaged resources and native UI boot')
 if os.getenv('LADYBIRD_SITE_HISTORY_API_ONLY'):
  start=address(origin+'/history-api.html')
  wait(r'NHTTPS\|PAGE\|url='+re.escape(origin+'/history-api.html'),start)
  for marker in ('history-api-present','history-push-one','history-push-two','history-replace-state','history-popstate-back','history-popstate-forward','history-api-complete'):
   wait(r'NHTTPS\|CHECK\|'+marker+r'\|ok=1',start)
  wait(r'SITE\|IDLE\|pending=0',start)
  history_trace=output()[start:]
  assert 'SCRIPT|UNHANDLED-EXCEPTION' not in history_trace,history_trace[-5000:]
  result.update(passed=True,development=True,upstream_history_api=True)
  result['checks'].append('Upstream History pushState, replaceState, fragment URL updates, popstate state restoration, and same-document back/forward traversal')
  (stage/f'boot-{boot}-interaction.json').write_text(json.dumps(result,indent=2)+'\n')
  return result
 if os.getenv('LADYBIRD_HISTORY_FOCUS_ONLY'):
  if upstream_history_candidate:load('/index.html','replace')
  focus_tests();result['passed']=True;return result
 if os.getenv('LADYBIRD_HISTORY_NAV_ONLY'):
  load('/history-a.html');load('/slow.html');load('/history-c.html');assert state()['count']==(3 if upstream_history_candidate else 4),state();wanted=scroll(2);assert wanted>0,wanted
  start=len(output());combo('alt','left');wait(r'HTTPS\|START',start);combo('alt','right');committed(start,origin+'/history-c.html','traverse');wait(r'SITE\|IDLE\|pending=0',start);wait(r'HISTORY\|RESTORE-APPLIED\|scroll='+re.escape(str(int(wanted)))+r'\|max=\d+(?:\r?\n)',start);assert_restored_scroll(wanted,start)
  result['checks'].append('Upstream Back/Forward, queued rapid reverse traversal, and viewport restoration')
  manual_start=len(output());manual=load('/history-manual.html');wait(r'NHTTPS\|CHECK\|history-scroll-restoration-manual\|ok=1',manual_start)
  manual_scroll=scroll(2);assert manual_scroll>0,manual_scroll
  load('/history-c.html');auto_scroll=scroll(1);assert auto_scroll>0,auto_scroll
  start=len(output());combo('alt','left');committed(start,origin+'/history-manual.html','traverse');wait(r'HISTORY\|RESTORE-MODE\|mode=manual\|',start);wait(r'PAINT\|FRAME\|[^\r\n]*\|scroll=0(?:\r?\n)',start);assert_scroll(0,start)
  start=len(output());combo('alt','right');committed(start,origin+'/history-c.html','traverse');wait(r'HISTORY\|RESTORE-MODE\|mode=auto\|',start);wait(r'HISTORY\|RESTORE-APPLIED\|scroll='+re.escape(str(int(auto_scroll)))+r'\|max=\d+(?:\r?\n)',start);assert_restored_scroll(auto_scroll,start)
  result['checks'].append('Upstream History scrollRestoration manual suppresses viewport restore; auto preserves it')
  result['passed']=True;return result
 start=len(output());key('f12');first_kind='replace' if upstream_history_candidate else None;committed(start,origin+'/index.html',first_kind);wait(r'NHTTPS\|CHECK\|resources\|ok=1',start);wait(r'IMAGE\|DECODE\|mime=image/png',start);wait(r'IMAGE\|DECODE\|mime=image/jpeg',start)
 snapshot('https-controls');result['checks'].append('Native verified TLS, CSS/classic JS/PNG/JPEG load through unchanged engine')
 if upstream_history_candidate:
  initial_web_entry=state();start=len(output());click(60,76);wait(r'HISTORY\|BOUNDARY\|direction=-1',start);assert state()==initial_web_entry
  result['history']['first_web_navigation_replaces_native_start']=True
  result['checks'].append('First real HTTPS page replaces the synthetic unpopulated start entry')
 else:
  prior=nav(-1,True);assert prior['url']=='resource://ladybird-demo/first-page'
  fwd=nav(1,True);assert fwd['url']==origin+'/index.html';result['history']['packaged_https']=True;result['checks'].append('Visible Back/Forward traverse packaged and HTTPS entries')
 a=load('/history-a.html')
 a_scroll=scroll(2);b=load('/history-b.html');b_scroll=scroll(3);c=load('/history-c.html');c_scroll=scroll(1)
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
 load('/history-c.html');old=state();start=len(output());combo('alt','left');wait(r'NHTTPS\|(?:NAVIGATION-FAILED|UPSTREAM-TRAVERSAL-FAILED)',start);assert state()==old
 s=reload();assert s['kind']=='traverse' and s['index']==retry['index'] and s['count']==old['count'];nav(1)
 result['history']['failed_traversal_retry']=True;result['checks'].append('Failed traversal keeps committed index; Reload retries that target without duplicating entries')
 d=load('/history-delayed.html');desired=scroll(3);load('/history-b.html');start=len(output());combo('alt','left');s=committed(start,origin+'/history-delayed.html','traverse');assert_scroll(desired,timeout=15);assert re.search(r'HISTORY\|COMMIT\|[^\r\n]*\|scroll=0\|',output()[start:])
 result['history']['delayed_layout_restore']=True;result['checks'].append('Saved scroll survives short initial layout until delayed stylesheet supplies final height')
 load('/history-b.html');start=len(output());combo('alt','left');wait(r'HISTORY\|COMMIT\|[^\r\n]*history-delayed.html',start);wait(r'HISTORY\|COMMIT\|[^\r\n]*\|scroll=0\|',start);key('home');idle=wait(r'SITE\|IDLE\|pending=0',start);wait(r'PAINT\|FRAME',start+idle.end());assert_scroll(0)
 result['history']['manual_override']=True;result['checks'].append('Manual Home cancels restoration before delayed layout; no later snap back')
 load('/history-a.html');saved=scroll(2);local=load('resource://ladybird-demo/first-page');local_scroll=scroll(1);nav(-1);assert_scroll(saved);nav(1);assert_scroll(local_scroll)
 result['history']['packaged_scroll']=True;result['checks'].append('Packaged and HTTPS pages share independent scroll history')
 load('/history-a.html')
 for _ in range(34):
  old=state();suffix=old['url'].split('/')[-1][8:9];target={'a':'b','b':'c','c':'a'}[suffix]
  # Exercise the bounded push path through normal top-level address-bar
  # navigation. Native pointer geometry is tested separately; this loop is
  # specifically checking eviction under repeated page commits.
  load('/history-'+target+'.html')
 assert state()['count']==32 and state()['index']==31
 result['history']['bounded_eviction']=True;result['checks'].append('34 repeated top-level HTTPS navigations evict oldest entries at the 32-entry bound')
 old=state();start=address(origin+'/redirect');s=committed(start,origin+'/index.html','push');assert s['count']==32 and s['index']==31;result['history']['redirect_single_entry']=True;result['checks'].append('Redirect commits only the final URL as one bounded entry')
 start=address(origin+'/too-many-links.html');wait(r'SITE\|PAGE-ERROR',start);s=committed(start,origin+'/too-many-links.html','push');count=s['count'];s=reload();assert s['kind']=='replace' and s['count']==count;nav(-1)
 result['history']['safe_error_entry']=True;result['checks'].append('Safe error document commits once and Reload replaces it without duplicates')
 focus_tests()
 start=len(output());load('resource://ladybird-demo/first-page');key('f8');wait(r'WINDOW\|CHECK\|retired-realms-collected',start);wait(r'SCRIPT\|CHECK\|retired-sessions-collected',start)
 result['history']['cleanup']=True;result['checks'].append('Old documents/realms/scripts/images collect after history and focus transitions')
 result['passed']=True;(stage/f'boot-{boot}-interaction.json').write_text(json.dumps(result,indent=2)+'\n');return result
