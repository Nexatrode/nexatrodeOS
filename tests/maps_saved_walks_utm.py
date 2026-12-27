#!/usr/bin/env python3
"""Offline directions and route controls on disposable desktop/mobile UTM.

Only explicitly marked maps-saved-walks desktop/mobile fixtures are accepted.
Real encrypted Files library; disposable public source packs only.
"""
import argparse,hashlib,importlib.util,json,os,plistlib,re,struct,subprocess,time,unicodedata
from pathlib import Path
from desktop_gpu_motion import MotionQmp,host_locked
from desktop_trio_lock_input import Lifecycle,PASSWORD as DESKTOP_PASSWORD
from desktop_gpu_capture import capture
ROOT=Path(__file__).resolve().parents[1];CTL='/Applications/UTM.app/Contents/MacOS/utmctl';SCALE=2.6086957
NAME='largekeep27';PASSWORD='disposableimportalpha'
spec=importlib.util.spec_from_file_location('local_pack',ROOT/'experiments/comaps-native/local_pack.py');packs=importlib.util.module_from_spec(spec);spec.loader.exec_module(packs)
def ctl(*a):return subprocess.run([CTL,*map(str,a)],capture_output=True,text=True,timeout=35)
def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--guest',type=Path,required=True);ap.add_argument('--mobile',action='store_true');ap.add_argument('--resume',action='store_true');a=ap.parse_args()
    stage=a.guest.resolve();assert stage.is_relative_to(ROOT/('build/mobile-browser' if a.mobile else 'build/desktop-apps')) and stage.name=='maps-saved-walks' and (stage/'.disposable-build').is_file()
    m=json.loads((stage/'build.json').read_text());session=json.loads((stage/'session.json').read_text());assert m['map_large_import'] and m['map_files'] and m['map_import'] and m['saved_data_used'] is session['saved_data_used'] is False
    data=Path(session['bundle']).resolve()/'Data';assert data.parent.parent==stage and data.parent.suffix=='.utm'
    cfg=plistlib.loads((data.parent/'config.plist').read_bytes());assert cfg['Information']['UUID']==session['uuid'] and [x['ImageName'] for x in cfg['Drive']]==['blank.img','maps.img']
    assert not any((data/n).is_symlink() for n in ('blank.img','maps.img','loader.img'))
    assert hashlib.sha256((data/'loader.img').read_bytes()).hexdigest()==m['loader_sha256']==session['loader_sha256']
    assert all(hashlib.sha256((ROOT/n).read_bytes()).hexdigest()==h for n,h in m['sources'].items())
    assert not host_locked();out=stage/'saved-walks-verification';out.mkdir(exist_ok=True);(out/'harness-used.py').write_bytes(Path(__file__).read_bytes())
    class Checks(list):
        def append(self,value):super().append(value);print('CHECK|'+value,flush=True)
    q=None;lc=None;checks=Checks();interrupts=[];last_activity=0;disk_patch=None
    def connect(fresh=False):
        nonlocal q,lc
        q=MotionQmp(data/'monitor')
        if fresh:q.connect()
        else:
            q.input=os.open(str(q.path)+'.in',os.O_WRONLY|os.O_NONBLOCK)
            try:q.send('query-status')
            except RuntimeError as e:
                if 'Expecting capabilities negotiation' not in str(e):raise
                q.send('qmp_capabilities')
        if not a.mobile:lc=Lifecycle(q,data,out)
    def read(address,n):
        p=data/'import-read.bin'
        try:q.send('pmemsave',{'val':address,'size':n,'filename':str(p)});return p.read_bytes()
        finally:p.unlink(missing_ok=True)
    def st():
        for _ in range(30):
            raw=read(0x5fb96000,8192);s=struct.unpack('<1024Q',raw)
            if s[0] and not s[0]&1 and s[0]==struct.unpack('<Q',read(0x5fb96000,8))[0]:return s
        return (0,)*1024
    def ui():return struct.unpack('<13Q',read(0x5fb92000,104))
    def trusted():return struct.unpack('<IIQQII',read(0x5fb98000,32)) if a.mobile else lc.status()
    def active():return trusted()[1]==(1 if a.mobile else 0)
    def mode():return struct.unpack('<6I',read(0x5fb92000,24))
    def scene():return struct.unpack('<20I',read(0x5fbb4000,80))
    def pos(x,y,down=None):
        w,h=(1080,2340) if a.mobile else (mode()[2]//2,mode()[3]//2)
        e=[{'type':'abs','data':{'axis':axis,'value':round(v*32767/(limit-1))}} for axis,v,limit in (('x',x,w),('y',y,h))]
        if down is not None:e.append({'type':'btn','data':{'button':'left','down':down}})
        q.send('input-send-event',dict(events=e))
    def tap_p(x,y):pos(x,y,True);time.sleep(.08);pos(x,y,False);time.sleep(.1)
    def tap(x,y):
        if a.mobile:tap_p(x*3,80*SCALE+y*3)
        else:s=scene();tap_p(s[16]+x,s[17]+y)
    def key(k):q.send('input-send-event',dict(events=[{'type':'key','data':{'down':d,'key':{'type':'qcode','data':k}}} for d in (True,False)]))
    def word(s):
        for c in s:key('spc' if c==' ' else c);time.sleep(.15)
    def activity():
        nonlocal last_activity
        if time.monotonic()-last_activity>1:pos(1035 if a.mobile else 20,70);key('alt');last_activity=time.monotonic()
    def until(f,seconds=300,awake=True):
        end=time.monotonic()+seconds
        while time.monotonic()<end:
            text=(data/'trace.log').read_text(errors='replace');assert not any(k in text for k in ('DESKTOP_GPU|FAIL|','MAPS_LOCK|FAIL|','TRIO|FAIL|','COMAPS|FAIL|','MON|ERROR','VMFault','panicked at','ERASURE_FAILED')),text[-4000:]
            v=f()
            if v:return v
            if awake:activity()
            time.sleep(.05)
        raise TimeoutError('local import '+str(st()[960:972])+' storage '+str(st()[11:16])+' route '+str(st()[1013:1024])+' private '+str(st()[849:858])+str(st()[952:959]))
    def screen(name,words=()):
        text='No completed screenshot';capture_failures=0
        norm=lambda x:re.sub('[^a-z0-9]','',unicodedata.normalize('NFKD',x).encode('ascii','ignore').decode().lower());end=time.monotonic()+(300 if name=='files-picker' else 180 if name in ('enrollment','confirmation','enrolled','unlock-form','resume-locked') else 120)
        while time.monotonic()<end:
            activity();p=data/'import-screen.ppm'
            try:capture(q,p,not a.mobile)
            except TimeoutError:
                capture_failures+=1;print('RETRY|host screenshot timeout|'+name,flush=True)
                if capture_failures>=3:raise
                continue
            target=out/(name+'.png');subprocess.run(['magick',str(p),str(target)],check=True)
            if not a.mobile:
                sc=scene();crop=data/'import-crop.png';subprocess.run(['magick',str(target),'-crop',f'1120x{st()[9]*2}+{sc[16]*2}+{sc[17]*2}','+repage','-colorspace','Gray','-negate',str(crop)],check=True);p=crop
            text=subprocess.run(['tesseract',str(p),'stdout','--psm','11'],text=True,capture_output=True,check=True,timeout=25).stdout
            (out/(name+'.txt')).write_text(text)
            if all(norm(w) in norm(text) for w in words):return
            activity();time.sleep(.2)
        raise AssertionError((name,words,text))
    def click_word(word):
        import csv
        end=time.monotonic()+45
        while time.monotonic()<end:
            path=data/'import-click.ppm';capture(q,path,False)
            raw=subprocess.check_output(['tesseract',str(path),'stdout','--psm','11','tsv'],text=True,stderr=subprocess.DEVNULL)
            rows=[r for r in csv.DictReader(raw.splitlines(),delimiter='\t') if r.get('text','').lower()==word.lower()]
            if rows:
                r=rows[0];tap_p(int(r['left'])+int(r['width'])/2,int(r['top'])+int(r['height'])/2);return
            time.sleep(.2)
        raise AssertionError('missing phone control '+word)
    def swipe():
        pos(540,2050,True)
        for y in (1950,1850,1750,1650,1550):pos(540,y);time.sleep(.08)
        pos(540,1550,False);time.sleep(.2)
    def unlock():
        if a.mobile:
            for attempt in range(3):
                if active():return
                swipe();screen('unlock-form',['CONTINUE'])
                def touch_key(x,y):pos(x,y,True);time.sleep(.12);pos(x,y,False);time.sleep(.12)
                touch_key(280,2340-77*SCALE)
                keys={c:(x+step*i,y) for row,x,step,y in [('qwertyuiop',98,97.7,1753),('asdfghjkl',135,100,1852),('zxcvbnm',194,114,1952)] for i,c in enumerate(row)}
                for c in PASSWORD:touch_key(*keys[c])
                touch_key(540,2340-29*SCALE)
                deadline=time.monotonic()+45
                while time.monotonic()<deadline:
                    if active():return
                    time.sleep(.2)
                screen('unlock-retry-'+str(attempt),['Unable to unlock'])
                print('RETRY|scripted disposable unlock|'+str(attempt+1),flush=True);time.sleep(8)
            raise AssertionError('known disposable passphrase did not unlock after normal retry delays')
        else:lc.unlock(lc.status()[2],lc.status()[8]+1)
    def open_maps():
        until(lambda:active() and st()[1]==0x4e584d4150303031 and st()[13]==0)
        if a.mobile:
            if ui()[1]!=0:
                if ui()[1]==19:return
                page=ui()[1];x,y=(40,65) if page==16 else (370,60) if page==18 else (350,136)
                tap_p(x*SCALE,y*SCALE);until(lambda:ui()[1]==0)
            tap_p(300*SCALE,360*SCALE)
        else:w,h=mode()[2]//2,mode()[3]//2;tap_p((w-360)//2+306,h-65)
        until(lambda:st()[4] and (a.mobile or scene()[2]==4))
    def saved():
        if st()[880]:
            if st()[961]:tap(80,264);until(lambda:st()[961]==0)
            tap(85,26);until(lambda:not st()[880])
        tap(230 if a.mobile else 430,st()[9]-16);until(lambda:st()[849]==1 and st()[850] and not st()[852])
    def close_saved():
        if st()[849]:tap(335 if a.mobile else 535,92);until(lambda:st()[849]==0)
    def manager():
        close_saved()
        if not st()[880]:tap(85,26);until(lambda:st()[880])
        if st()[961] in (5,6,7):tap(80,264);until(lambda:st()[961]==0)
    def file_state():return read(0x5fb9c000,4096)
    def picker():
        if not st()[976]:manager();tap(260 if a.mobile else 460,258);until(lambda:st()[976]==1,300)
        screen('files-picker',['Files','Choose one offline region','liechtenstein-v1','liechtenstein-v2'])
    def choose(row):
        tap(60,138+row*62);until(lambda:st()[961] in (2,6),120)
        return st()[961]
    def throttle(index,on):
        q.send('block_set_io_throttle',dict(device='drive'+cfg['Drive'][index]['Identifier'],bps=32768 if on else 0,bps_rd=0,bps_wr=0,iops=0,iops_rd=0,iops_wr=0))
    def os_lock():
        initial=st();offset=len((data/'trace.log').read_text(errors='replace'))
        reading=initial[962]==30 and initial[961]==3
        if reading:throttle(0,True)
        if a.mobile:
            tap_p(370*SCALE,60*SCALE);until(lambda:ui()[1]==0);click_word('SETTINGS');until(lambda:ui()[1]==8);screen('settings-for-lock',['Network','Display','Sound']);click_word('Privacy');until(lambda:ui()[1]==13)
            triggered=st();click_word('NOW');until(lambda:trusted()[1]==0,120,awake=False)
        else:
            triggered=st();key('f9');until(lambda:lc.locked(lc.status()[2]),120,awake=False)
        until(lambda:file_state()==bytes(4096),120,awake=False)
        assert read(0x5fb96000,8192)==bytes(8192),"Maps route/query observation survived completed lock"
        if reading:throttle(0,False)
        # Restore the deliberately slowed map disk before unlock reloads its
        # overview; the active query has already been quiesced and erased.
        throttle(1,False)
        if reading:assert triggered[962]==30 and triggered[961]==3,'source read finished before the lock request'
        log=(data/'trace.log').read_text(errors='replace')[offset:]
        if a.mobile:
            markers=['MAPS_LOCK|QUIESCED','WRAPPED_VAULT|LOCKED','SIMPLEX_SESSION|SCRUBBED','MAPS_LOCK|CLOSED']
            positions=[log.index(x) for x in markers];assert positions==sorted(positions),log
        interrupts.append(dict(initial_phase=initial[962],trigger_phase=triggered[962],trigger_state=triggered[961],trigger_progress=triggered[971],source_disk_slowed=reading,picker_erased=True,query_observation_erased=True,route_active_before_navigation=bool(initial[1016] or initial[1017]),route_active_at_lock=bool(triggered[1016] or triggered[1017])))
        unlock();open_maps()
    def stop():
        nonlocal q
        assert session['saved_data_used'] is False
        trace=(data/'trace.log').read_bytes()
        if b'MAPBUNDLE|STAGED|all pages and search verified' in trace:(out/'initial-import.log').write_bytes(trace)
        if q:q.send('quit');q.close();q=None
        end=time.monotonic()+45
        while time.monotonic()<end:
            if ctl('status',session['uuid']).stdout.strip()=='stopped':return
            time.sleep(.2)
        raise TimeoutError('disposable fixture did not stop')
    def start():
        assert ctl('status',session['uuid']).stdout.strip()=='stopped';(data/'trace.log').unlink(missing_ok=True)
        r=ctl('start',session['uuid']);assert r.returncode==0,r.stderr;connect(True)
        until(lambda:(trusted()[0]!=0 and ui()[0]==0x4e584445534b3031 and ui()[1]==14) if a.mobile else ('TRIO|LOCK_COMPLETE|epoch=1' in (data/'trace.log').read_text(errors='replace') and lc.locked(1)),180,awake=False);assert not active();unlock();open_maps()
    measurements=[]
    try:
        connect()
        if not a.mobile:until(lambda:'TRIO|LOCK_COMPLETE|epoch=1' in (data/'trace.log').read_text(errors='replace'),180,awake=False)
        if a.resume:
            if a.mobile:until(lambda:ui()[0]==0x4e584445534b3031 and trusted()[0],180,awake=False)
            if not active():
                if a.mobile:screen('resume-locked',['SWIPE','UNLOCK'])
                unlock()
            open_maps()
        elif a.mobile:
            until(lambda:ui()[0] and trusted()[0],awake=False);screen('enrollment',['PASSPHRASE'])
            if 'CONFIRM PASSPHRASE' not in (out/'enrollment.txt').read_text():
                tap_p(280,2340-77*SCALE);word(PASSWORD);tap_p(540,2340-29*SCALE);screen('confirmation',['same passphrase'])
            tap_p(280,2340-77*SCALE);word(PASSWORD);tap_p(540,2340-29*SCALE);screen('enrolled',['swipe']);unlock();open_maps()
        else:lc.enroll();open_maps()
        width=360 if a.mobile else 560
        def bottom():return st()[9]-(52 if a.mobile else 36)
        def close_search():
            if st()[705]:tap(width-28,93);until(lambda:not st()[705] and not st()[1005])
            if a.mobile:until(lambda:st()[9]>600)
        def panel():
            close_saved();close_search()
            if not st()[1013]:tap(width-50,st()[9]-16);until(lambda:st()[1013])
        def endpoint(which,text=None,source='search'):
            panel()
            if st()[513]:tap(width-30,35);until(lambda:not st()[513] and not st()[881])
            tap(40 if which==0 else width*.65,bottom()-108);until(lambda:st()[954])
            screen('endpoint-chooser-'+str(which),['Choose start' if which==0 else 'Choose destination','Search addresses','saved place','Choose on map'])
            tap(70,64+(86 if source=='search' else 142 if source=='saved' else 198))
            if source=='saved':
                until(lambda:st()[849]==1 and st()[850] and not st()[852]);tap(60,147);until(lambda:st()[849]==0 and st()[1015]&(1<<which));return
            if source=='map':until(lambda:st()[1014]==which+1);return
            until(lambda:st()[705] and st()[953]==which+1)
            for c in text:key({' ':'spc'}.get(c,c));time.sleep(.02)
            until(lambda:not st()[1005] and st()[707]>0 and read(0x5fb96000+712*8,49).split(b'\0')[0].decode('utf8')==text)
            if a.mobile:tap_p(80*SCALE,2340-248*SCALE);until(lambda:not st()[706] and st()[9]>600);tap(80,168)
            else:key('ret')
            until(lambda:not st()[705] and st()[1015]&(1<<which) and st()[1013] and not st()[881]);assert st()[953]==0
        def plan():
            panel();tap(40,bottom()-69);until(lambda:st()[1017]==2 and not st()[1016] and not st()[881],240);assert st()[1019]==62551
        def save_walk(name):
            panel();tap(width-155,bottom()-150);until(lambda:st()[849]==8 and st()[850] and not st()[852]);screen('name-walk',['Name saved walk'])
            word(name);key('ret');until(lambda:st()[849]==1 and not st()[852] and st()[952]>0)
        def open_walks():
            saved();tap(width-130,93);until(lambda:st()[849]==7);screen('saved-walks',['Saved walks','Recalculate'])
        def reopen(updated=False,error=False):
            open_walks();tap(50,147);until(lambda:st()[849]==0 and st()[1017]==(7 if error else 2) and not st()[1016] and not st()[881],240)
            assert bool(st()[955])==updated
            if error:
                assert not st()[1018] and not st()[687];screen('updated-damaged-route',['data damaged']);assert 'fresh directions ready' not in (out/'updated-damaged-route.txt').read_text().lower()
            else:
                assert st()[1019]==62551;screen('updated-route' if updated else 'restored-route',['Walking route','fresh directions' if updated else 'km/h'])
        if st()[967]==0:
            picker();assert choose(0)==2;tap(100,220);until(lambda:st()[961]==5 and st()[13]==0,600)
        if st()[880]:
            if st()[961]:tap(80,264);until(lambda:st()[961]==0)
            tap(85,26);until(lambda:not st()[880])
        until(lambda:st()[11]==4 and st()[874] and st()[13]==0)
        assert st()[958]==1
        # Save a real search result using the existing private-place path, then
        # exercise that separate source in the route endpoint chooser.
        tap(169 if a.mobile else 369,35);until(lambda:st()[705])
        word('residence hotel');until(lambda:not st()[1005] and st()[707]>0)
        if a.mobile:tap_p(80*SCALE,2340-248*SCALE);until(lambda:not st()[706] and st()[9]>600);tap(80,168)
        else:key('ret')
        until(lambda:not st()[705] and st()[513] and not st()[881]);tap(width-55,bottom()-20);until(lambda:st()[849]==1 and st()[851]==1 and not st()[852]);close_saved()
        # Clearing the selected public feature makes the endpoint source chooser
        # explicit instead of accepting the currently selected map card.
        if st()[513]:tap(width-30,35);until(lambda:not st()[513] and not st()[881])
        endpoint(0,source='saved');endpoint(1,'landesbibliothek');plan()
        checks.append('saved-place endpoint selection uses its private coordinates without consuming or changing saved places')
        endpoint(0,'residence hotel');endpoint(1,'landesbibliothek');plan()
        assert read(0x5fb96000+858*8,64).split(b'\0')[0].lower().startswith(b'residence')
        checks.append('From/To offline address and POI searches directly select named endpoints and match the independent 62551 cm reference route')
        save_walk('savedwalkalpha');assert st()[952]==1
        # The app exposes only encrypted banks to storage. The name is unique
        # dummy data; no passwords or personal files are inspected.
        with (data/'maps.img').open('rb') as f:f.seek(1024*1024);banks=f.read(8192)
        assert b'savedwalkalpha' not in banks and any(banks) and b'NXMPS004' in banks
        checks.append('explicitly saved walk name and endpoints use authenticated encrypted app banks; the private name is absent from stored bytes')
        close_saved();reopen();os_lock();assert st()[1015]==0 and st()[952]==0 and st()[954]==0 and st()[953]==0 and not st()[957]
        # The first private read after lock is asynchronous. Preserve which
        # endpoint is being chosen across that read, then explicitly cancel it.
        panel();tap(40,bottom()-108);until(lambda:st()[954]);tap(70,64+142);until(lambda:st()[849]==1 and st()[850] and not st()[852]);assert st()[953]==1
        close_saved();assert st()[953]==0
        endpoint(0,source='saved');endpoint(1,'landesbibliothek');plan()
        checks.append('cold saved-place loading preserves From intent; cancel clears it, and selecting the saved place still computes the reference route')
        reopen();stop();start();reopen();assert st()[952]==1
        checks.append('OS lock scrubs route, saved-walk records and naming state; OS unlock and cold restart reopen the encrypted plan and calculate fresh directions')
        # Update via the actual trusted Files picker. The saved original remains
        # on version 1 and must be recalculated, never replay old route geometry.
        picker();assert choose(1)==2;tap(100,220);until(lambda:st()[961]==5 and st()[13]==0,600)
        if st()[880]:tap(85,26)
        until(lambda:st()[958]==2 and not st()[880] and not st()[881])
        reopen(True);os_lock();reopen(True);stop();start();reopen(True)
        checks.append('Files-installed region v2 preserves the encrypted v1 walk; opening detects the changed version and recalculates from the installed graph across lock and restart')
        # A map-update notice must not cover an error from the new map. Alter
        # one checked public node page in this stopped disposable disk only.
        stop();disk=data/'maps.img';assert disk.stat().st_size==384*1024*1024 and not disk.is_symlink()
        with disk.open('r+b') as f:
            f.seek(2*1024*1024);catalogs=[f.read(4096),f.read(4096)];valid=[c for c in catalogs if c[:8]==b'NXMRCT01' and hashlib.sha256(c[:1024]).digest()==c[1024:1056]];catalog=max(valid,key=lambda c:struct.unpack_from('<Q',c,8)[0]);bank,present=struct.unpack_from('<II',catalog,16+3*136+128);assert bank in (0,1) and present==2
            base=64*1024*1024+(6+bank)*32*1024*1024;f.seek(base);directory=f.read(8192);assert struct.unpack_from('<I',directory,8)[0]==4;graph_at=struct.unpack_from('<Q',directory,256+66*80)[0];at=base+graph_at+16384;assert 64*1024*1024<at<352*1024*1024
            f.seek(at);original=f.read(1);f.seek(at);f.write(bytes([original[0]^1]));f.flush();os.fsync(f.fileno());disk_patch=(at,original)
        start();reopen(True,error=True);stop()
        with disk.open('r+b') as f:f.seek(disk_patch[0]);f.write(disk_patch[1]);f.flush();os.fsync(f.fileno())
        disk_patch=None;start();reopen(True)
        checks.append('a saved walk on an updated damaged map displays the real error instead of the update notice; repair and cold restart calculate fresh directions')
        # Save a second version and tear only its newest 4 KiB private bank in
        # this exact stopped disposable maps disk, leaving the older bank intact.
        save_walk('savedwalkbeta');assert st()[952]==2;stop()
        disk=data/'maps.img';assert disk.stat().st_size==384*1024*1024 and not disk.is_symlink()
        with disk.open('r+b') as f:
            f.seek(1024*1024);banks=f.read(8192);gens=[struct.unpack_from('<Q',banks,i*4096+8)[0] for i in (0,1)];newest=max((0,1),key=lambda i:gens[i]);at=1024*1024+newest*4096
            f.seek(at+2048);f.write(bytes(2048));f.flush();os.fsync(f.fileno())
        start();reopen(True);assert st()[952]==1
        save_walk('savedwalkgamma');assert st()[952]==2;stop();start();reopen(True);assert st()[952]==2
        checks.append('cold boot after a torn newest encrypted private-bank save recovers the older complete walk; a subsequent save and restart repair durability')
        # Existing saved places retain their separate 16-record allocation.
        saved();assert st()[851]==1
        checks.append('saved-walk storage does not consume or overwrite the existing 16 saved-place slots')
        stop()
        report=dict(passed=True,mobile=a.mobile,uuid=session['uuid'],saved_data_used=False,pixel_wifi_touched=False,loader_sha256=m['loader_sha256'],checks=checks,lock_observations=interrupts,region_version=2,walks=2,route_cm=62551,encrypted_payload_bytes=3840,saved_place_capacity=16,saved_walk_capacity=6)
        (out/'validation.json').write_text(json.dumps(report,indent=2)+'\n');print('PASS searchable endpoints, encrypted saved walks, region updates, lock/restart and torn-save recovery',flush=True)
    finally:
        if disk_patch:
            stop()
            with (data/'maps.img').open('r+b') as f:f.seek(disk_patch[0]);f.write(disk_patch[1]);f.flush();os.fsync(f.fileno())
        if q:q.close()
if __name__=='__main__':main()
