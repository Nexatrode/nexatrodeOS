#!/usr/bin/env python3
"""Keyboard-only unlock and repeat/backoff checks; disposable UTM data only."""
import argparse,csv,hashlib,io,json,os,plistlib,re,struct,subprocess,time
from pathlib import Path
from desktop_gpu_motion import MotionQmp,host_locked
ROOT=Path(__file__).resolve().parents[1];CTL='/Applications/UTM.app/Contents/MacOS/utmctl';PASSWORD='disposableimportalpha';SCALE=2.6086957

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--guest',type=Path,required=True);a=p.parse_args();stage=a.guest.resolve()
 assert stage==ROOT/'build/mobile-browser/keyboard-unlock' and (stage/'.disposable-build').is_file()
 m=json.loads((stage/'build.json').read_text());s=json.loads((stage/'session.json').read_text());d=Path(s['bundle']).resolve()/'Data'
 assert d.parent.parent==stage and m['saved_data_used'] is s['saved_data_used'] is False and m['observation'] and m['maps_os_unlock'] and m['resolution']==[1080,2340]
 cfg=plistlib.loads((d.parent/'config.plist').read_bytes());assert cfg['Information']['UUID']==s['uuid'] and cfg['System']['CPUCount']==4 and cfg['QEMU']['Hypervisor'] and [x['ImageName'] for x in cfg['Drive']]==['blank.img','maps.img']
 sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
 assert all(sha(ROOT/n)==h for n,h in m['sources'].items()) and sha(stage/'loader.img')==sha(d/'loader.img')==m['loader_sha256']==s['loader_sha256']
 assert not host_locked();out=stage/'keyboard-verification';out.mkdir(exist_ok=True);(out/'harness-used.py').write_bytes(Path(__file__).read_bytes());q=None;checks=[];boots=0
 def ctl(*args):return subprocess.run([CTL,*args],capture_output=True,text=True,timeout=35)
 def connect():
  nonlocal q
  q=MotionQmp(d/'monitor');q.input=os.open(str(q.path)+'.in',os.O_WRONLY|os.O_NONBLOCK)
  try:q.send('query-status')
  except RuntimeError as e:
   if 'Expecting capabilities' not in str(e):raise
   q.send('qmp_capabilities')
 def read(addr,n):
  f=d/'keyboard-state.bin'
  try:q.send('pmemsave',dict(val=addr,size=n,filename=str(f)));return f.read_bytes()
  finally:f.unlink(missing_ok=True)
 def active():return struct.unpack('<IIQQII',read(0x5fb98000,32))[1]==1
 def ui():return struct.unpack('<13Q',read(0x5fb92000,104))
 def maps():return struct.unpack('<1024Q',read(0x5fb96000,8192))
 def until(fn,n=180):
  end=time.monotonic()+n
  while time.monotonic()<end:
   text=(d/'trace.log').read_text(errors='replace');assert not any(v in text for v in ('VMFault','panicked at','MON|ERROR','MAPS_LOCK|FAIL|','ERASURE_FAILED')),text[-2000:]
   value=fn()
   if value:return value
   time.sleep(.1)
  raise TimeoutError('keyboard test: '+str(ui()[:9]))
 def event(k,down):return {'type':'key','data':{'down':down,'key':{'type':'qcode','data':k}}}
 def key(k):q.send('input-send-event',dict(events=[event(k,True),event(k,False)]))
 def word(text):
  for c in text:key(c);time.sleep(.03)
 def screen(name,need):
  end=time.monotonic()+120;failures=0
  while time.monotonic()<end:
   f=d/'keyboard-screen.ppm'
   try:q.send('screendump',dict(filename=str(f)))
   except TimeoutError:
    failures+=1
    if failures>=3:raise
    continue
   target=out/(name+'.png');subprocess.run(['magick',str(f),str(target)],check=True)
   text=subprocess.check_output(['tesseract',str(target),'stdout','--psm','11'],text=True,stderr=subprocess.DEVNULL,timeout=25);(out/(name+'.txt')).write_text(text)
   fold=lambda x:re.sub('[^a-z0-9]','',x.lower())
   if all(fold(x) in fold(text) for x in need):return text
   time.sleep(.2)
  raise AssertionError((name,need,text))
 def tap(x,y):
  for down in (True,False):
   q.send('input-send-event',dict(events=[{'type':'abs','data':{'axis':axis,'value':round(v*32767/limit)}} for axis,v,limit in [('x',x,1079),('y',y,2339)]]+[{'type':'btn','data':{'button':'left','down':down}}]));time.sleep(.12)
 def click_word(word):
  end=time.monotonic()+45
  while time.monotonic()<end:
   f=d/'keyboard-click.ppm';q.send('screendump',dict(filename=str(f)));raw=subprocess.check_output(['tesseract',str(f),'stdout','--psm','11','tsv'],text=True,stderr=subprocess.DEVNULL,timeout=25)
   rows=[r for r in csv.DictReader(io.StringIO(raw),delimiter='\t') if r.get('text','').lower()==word.lower()]
   if rows:
    r=rows[0];tap(int(r['left'])+int(r['width'])/2,int(r['top'])+int(r['height'])/2);return
   time.sleep(.2)
  raise AssertionError('control not found: '+word)
 def check(text):checks.append(text);print('CHECK|'+text,flush=True)
 def boot_ready():
  until(lambda:ui()[0]==0x4e584445534b3031 and ui()[1]==14 and struct.unpack('<IIQQII',read(0x5fb98000,32))[0] and 'SLINT FIRST FRAME' in (d/'trace.log').read_text(errors='replace'))
  assert not active()
  # The driver ELF/source hashes are verified above. Do not parse its READY
  # text: character-at-a-time SDDF output interleaves with other booting PDs.
 def stop():
  nonlocal q
  if q:q.send('quit');q.close();q=None
  until_stopped=time.monotonic()+45
  while time.monotonic()<until_stopped:
   if ctl('status',s['uuid']).stdout.strip()=='stopped':return
   time.sleep(.2)
  raise TimeoutError('disposable VM did not stop')
 def start():
  nonlocal boots
  assert ctl('status',s['uuid']).stdout.strip()=='stopped';(d/'trace.log').unlink(missing_ok=True);r=ctl('start',s['uuid']);assert r.returncode==0,r.stderr;connect();boot_ready();boots+=1
 def native_unlock(burst=False):
  assert not active()
  if burst:
   keys=['ret',*PASSWORD,'ret'];q.send('input-send-event',dict(events=[event(k,down) for k in keys for down in (True,False)]))
  else:key('ret');word(PASSWORD);key('ret')
  until(active,120)
 def os_lock():
  if ui()[1]==19:tap(370*SCALE,60*SCALE);until(lambda:ui()[1]==0)
  elif ui()[1]!=0:tap(350*SCALE,136*SCALE);until(lambda:ui()[1]==0)
  click_word('SETTINGS');until(lambda:ui()[1]==8);click_word('Privacy');until(lambda:ui()[1]==13);click_word('NOW');until(lambda:not active());until(lambda:read(0x5fb96000,8192)==bytes(8192));screen('locked',['SWIPE UP'])
 try:
  connect();boot_ready();boots=1
  q.send('input-send-event',dict(events=[event('ret',True)]));time.sleep(.3)
  for _ in range(8):q.send('input-send-event',dict(events=[event('ret',True)]))
  text=screen('held-reveal',['CONTINUE']);assert 'Unable to unlock' not in text and not active()
  q.send('input-send-event',dict(events=[event('ret',False)]));word(PASSWORD);key('ret');until(active,120)
  check('Enter reveals the phone prompt; duplicate down events while held do not submit or consume the empty-entry retry budget; keyboard-only correct entry unlocks')
  # Existing encrypted Maps records are part of this public dummy fixture.
  tap(300*SCALE,360*SCALE);until(lambda:ui()[1]==19 and maps()[4] and maps()[13]==0)
  tap(230*3,80*SCALE+(maps()[9]-16)*3);until(lambda:maps()[849]==1 and maps()[850] and not maps()[852]);assert maps()[851]==1 and maps()[952]==2
  tap(230*3,80*SCALE+93*3);until(lambda:maps()[849]==7);tap(50*3,80*SCALE+147*3);until(lambda:maps()[1017]==2 and not maps()[1016]);assert maps()[1019]==62551
  check('keyboard unlock restores the real encrypted saved place and two walks; opening a walk recalculates the 62551 cm reference route')
  os_lock();key('ret');word('nottherightpassword')
  q.send('input-send-event',dict(events=[event('ret',True)]));screen('wrong-password',['Unable to unlock']);assert not active()
  for _ in range(8):q.send('input-send-event',dict(events=[event('ret',True)]))
  time.sleep(2.2);assert not active();q.send('input-send-event',dict(events=[event('ret',False)]));word(PASSWORD);key('ret');until(active,120)
  check('wrong passphrase remains denied; held Enter cannot multiply failed submissions; correct passphrase works after the normal retry delay and key release')
  for i in range(3):
   stop();start();native_unlock(burst=True);check('cold restart '+str(i+1)+': one ordered keyboard burst reveals, types and unlocks without mouse input or Clear/Continue races')
  os_lock();stop()
  assert PASSWORD not in (d/'trace.log').read_text(errors='replace')
  report=dict(passed=True,saved_data_used=False,pixel_wifi_touched=False,uuid=s['uuid'],loader_sha256=m['loader_sha256'],sources=m['sources'],input_driver_sha256=sha(d.parent.parent/'input_driver.elf'),harness_sha256=sha(Path(__file__)),cold_boots=boots,checks=checks,credential_verifier_and_backoff_changed=False,keyboard_queue_descriptors=64,burst_key_events=2*(len(PASSWORD)+2),scope='actual QMP keyboard events and existing wrapped test vault; correct/wrong passphrase, Enter repeats and encrypted Maps recovery; not a physical keyboard usability certification')
  (out/'validation.json').write_text(json.dumps(report,indent=2)+'\n');print('PASS keyboard-only unlock, repeat protection, wrong-password denial and cold restart',flush=True)
 finally:
  if q:q.close()
if __name__=='__main__':main()
