#!/usr/bin/env python3
"""Offline directions and route controls on disposable desktop/mobile UTM.

Only explicitly marked maps-directions desktop/mobile fixtures are accepted.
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
    stage=a.guest.resolve();assert stage.is_relative_to(ROOT/('build/mobile-browser' if a.mobile else 'build/desktop-apps')) and stage.name=='maps-directions' and (stage/'.disposable-build').is_file()
    m=json.loads((stage/'build.json').read_text());session=json.loads((stage/'session.json').read_text());assert m['map_large_import'] and m['map_files'] and m['map_import'] and m['saved_data_used'] is session['saved_data_used'] is False
    data=Path(session['bundle']).resolve()/'Data';assert data.parent.parent==stage and data.parent.suffix=='.utm'
    cfg=plistlib.loads((data.parent/'config.plist').read_bytes());assert cfg['Information']['UUID']==session['uuid'] and [x['ImageName'] for x in cfg['Drive']]==['blank.img','maps.img']
    assert not any((data/n).is_symlink() for n in ('blank.img','maps.img','loader.img'))
    assert hashlib.sha256((data/'loader.img').read_bytes()).hexdigest()==m['loader_sha256']==session['loader_sha256']
    assert all(hashlib.sha256((ROOT/n).read_bytes()).hexdigest()==h for n,h in m['sources'].items())
    assert not host_locked();out=stage/'directions-verification';out.mkdir(exist_ok=True);(out/'harness-used.py').write_bytes(Path(__file__).read_bytes())
    q=None;lc=None;checks=[];interrupts=[];last_activity=0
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
        for c in s:key(c);time.sleep(.05)
    def activity():
        nonlocal last_activity
        if time.monotonic()-last_activity>1:pos(1035 if a.mobile else 20,70);key('shift');last_activity=time.monotonic()
    def until(f,seconds=300,awake=True):
        end=time.monotonic()+seconds
        while time.monotonic()<end:
            text=(data/'trace.log').read_text(errors='replace');assert not any(k in text for k in ('DESKTOP_GPU|FAIL|','MAPS_LOCK|FAIL|','TRIO|FAIL|','COMAPS|FAIL|','MON|ERROR','VMFault','panicked at','ERASURE_FAILED')),text[-4000:]
            v=f()
            if v:return v
            if awake:activity()
            time.sleep(.05)
        raise TimeoutError('local import '+str(st()[960:972])+' storage '+str(st()[11:16]))
    def screen(name,words=()):
        norm=lambda x:re.sub('[^a-z0-9]','',unicodedata.normalize('NFKD',x).encode('ascii','ignore').decode().lower());end=time.monotonic()+(300 if name=='files-picker' else 40)
        while time.monotonic()<end:
            p=data/'import-screen.ppm';capture(q,p,not a.mobile);target=out/(name+'.png');subprocess.run(['magick',str(p),str(target)],check=True)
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
            swipe();screen('unlock-form',['CONTINUE']);tap_p(280,2340-77*SCALE);word(PASSWORD);key('ret');until(active)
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
            until(lambda:ui()[0] and trusted()[0],awake=False);screen('enrollment',['SET PASSPHRASE']);word(PASSWORD);key('ret');screen('confirmation',['same passphrase']);word(PASSWORD);key('ret');screen('enrolled',['swipe']);unlock();open_maps()
        else:lc.enroll();open_maps()
        import sys
        sys.path.insert(0,str(ROOT/'tests'))
        from maps_walk_test import oracle
        checks=[];samples=[];direction_selections=[]
        if st()[967]==0:
            picker();assert choose(0)==2;tap(100,220);until(lambda:st()[961]==5 and st()[13]==0,600)
        if st()[880]:
            if st()[961]:tap(80,264);until(lambda:st()[961]==0)
            tap(85,26);until(lambda:not st()[880])
        until(lambda:st()[11]==4 and st()[1012] and st()[13]==0)
        def close_search():
            if st()[705]:tap((360 if a.mobile else 560)-28,93);until(lambda:not st()[705] and not st()[1005])
            if a.mobile:until(lambda:st()[9]>600)
        def query(text):
            close_saved();close_search();tap(169 if a.mobile else 369,35);until(lambda:st()[705])
            for c in text:key({' ':'spc'}.get(c,c));time.sleep(.02)
            until(lambda:not st()[1005] and st()[707]>0 and read(0x5fb96000+712*8,49).split(b'\0')[0].decode('utf8')==text)
            if a.mobile:tap_p(80*SCALE,2340-248*SCALE);until(lambda:not st()[706] and st()[9]>600);tap(80,168)
            else:key('ret')
            until(lambda:not st()[705] and st()[513] and not st()[881])
        def panel():
            if not st()[1013]:tap(300 if a.mobile else 500,st()[9]-16);until(lambda:st()[1013])
        def choose(which):
            panel();revision=st()[1022];tap(40 if which==0 else (230 if a.mobile else 330),st()[9]-(52 if a.mobile else 36)-108);until(lambda:st()[1015]&(1<<which) and st()[1022]>revision)
        def plan():
            panel();revision=st()[1022];tap(40,st()[9]-(52 if a.mobile else 36)-69);until(lambda:st()[1022]>revision and st()[1017] in (2,3,4,5,7) and not st()[1016] and not st()[881],120)
        def result(label):
            v=st();assert v[1017]==2 and v[1018]>1 and v[1023]==43315
            signed=lambda n:n if n<2**63 else n-2**64
            start=tuple(signed(x)/1e9 for x in v[680:682]);end=tuple(signed(x)/1e9 for x in v[682:684]);ref,_,_=oracle(ROOT/'build/maps-walk-data/vaduz-directions.nxwalk',start,end);assert ref==v[1019],(label,ref,v[1019])
            samples.append(dict(label=label,start=start,end=end,reference_cm=ref,cm=v[1019],points=v[1018],visited=v[1020],worker_us=v[1021],working_bytes=v[686]));screen(label,['Walking route','km/h']);print(json.dumps(samples[-1]),flush=True)
        query('residence hotel');choose(0);query('landesbibliothek');choose(1);plan();result('hotel-to-library')
        checks.append('real searched POIs chosen manually; native route distance equals independent heapq oracle; route and estimate visible')
        valid_endpoints=(samples[-1]['start'],samples[-1]['end'])
        expected=json.loads((ROOT/'build/maps-directions-data/host-validation.json').read_text())['sample']['directions']
        assert st()[687]==len(expected)==9 and st()[686]==4843584
        for i,d in enumerate(expected):
            panel();bottom=st()[9]-(52 if a.mobile else 36);tap((360 if a.mobile else 560)-45,bottom-23);until(lambda:st()[689])
            rows=max(1,min(6,(bottom-64-108)//54))
            for page in range(i//rows):
                tap((360 if a.mobile else 560)-40,bottom-20);until(lambda:st()[690]==(page+1)*rows)
            if i==0:screen('directions-list',['Walking directions','Städtle'])
            tap(70,64+6+48+(i%rows)*54+25);until(lambda:st()[688]==i+1 and not st()[689] and not st()[881])
            v=st();name=read(0x5fb96000+696*8,64).split(b'\0')[0].decode('utf8')
            assert (v[692],v[693],v[694],v[695],name)==(d['kind'],d['cm'],d['first'],d['last'],d['name'])
            direction_selections.append(dict(index=i,kind=v[692],cm=v[693],first=v[694],last=v[695],name=name))
            if i==3:
                screen('highlighted-turn',['Walking route','Turn right'])
                histogram=subprocess.check_output(['magick',str(out/'highlighted-turn.png'),'-format','%c','histogram:info:'],text=True)
                assert '#E47A22' in histogram.upper(),'selected route section not visibly orange'
        checks.append('all nine named directions page and select correctly; exact graph segment distances and orange step highlight verified')
        panel();tap((360 if a.mobile else 560)//2,st()[9]-(52 if a.mobile else 36)-23);until(lambda:st()[688]==0 and not st()[881]);assert st()[1017]==2 and st()[1019]==62551
        screen('route-overview',['Walking route','km/h'])
        checks.append('Fit route restores the complete route overview without recomputing or losing the path')
        revision=st()[1022];tap(40,st()[9]-(52 if a.mobile else 36)-23);until(lambda:st()[1022]>revision and st()[1017]==2 and not st()[1016] and not st()[881]);result('swapped-endpoints')
        assert samples[-1]['start']==valid_endpoints[1] and samples[-1]['end']==valid_endpoints[0]
        revision=st()[1022];tap(40,st()[9]-(52 if a.mobile else 36)-23);until(lambda:st()[1022]>revision and st()[1017]==2 and not st()[1016] and not st()[881]);result('restored-endpoints')
        checks.append('Swap exchanges labelled start/destination and computes each direction against the independent oracle')
        before=st();query('residence hotel');assert st()[513] and not st()[1013] and st()[1017]==2 and st()[1019]==before[1019] and st()[687]==9
        screen('place-with-route',['Residence'])
        checks.append('browsing a searched place keeps the route geometry and directions ready under the details card')
        tap((360 if a.mobile else 560)-28,st()[9]-(52 if a.mobile else 36)-75);until(lambda:not st()[513]);panel();tap((360 if a.mobile else 560)//2,st()[9]-(52 if a.mobile else 36)-23);until(lambda:not st()[881])
        panel();tap(240 if a.mobile else 380,st()[9]-(52 if a.mobile else 36)-69);until(lambda:st()[1015]==0 and not st()[1016])
        def map_point(point):
            v=st();signed=lambda n:n if n<2**63 else n-2**64;cx=signed(v[5])/1e9;cy=signed(v[6])/1e9;units=v[7]/1e12;w=360 if a.mobile else 560;bottom=v[9]-(52 if a.mobile else 36)
            x=w/2+(point[0]-cx)/units;y=(64+bottom)/2-(point[1]-cy)/units;assert 0<x<w and 64<y<bottom-174,(x,y,bottom);tap(x,y)
        panel();tap(40,st()[9]-(52 if a.mobile else 36)-108);until(lambda:st()[1014]==1);map_point(valid_endpoints[0]);until(lambda:st()[1015]==1)
        tap(230 if a.mobile else 330,st()[9]-(52 if a.mobile else 36)-108);until(lambda:st()[1014]==2);map_point(valid_endpoints[1]);until(lambda:st()[1015]==3);plan();result('manual-map-endpoints')
        checks.append('manual map taps choose both endpoints and produce a connected route matching the independent oracle')
        query('ruggell');choose(1);plan();assert st()[1017]==4;screen('outside-walking-area',['Outside walk area']);checks.append('endpoint outside the walking graph is rejected explicitly instead of drawing a straight-line route')
        # Reset to a known route, then cancel an actual delayed graph load after
        # restart so both asynchronous read and CPU continuation paths are covered.
        query('residence hotel');choose(0);query('landesbibliothek');choose(1);plan();result('second-route')
        # panning/zooming retain the path and do not recompute it.
        before=st();plus=before[8]<6;tap((275 if plus else 221) if a.mobile else (475 if plus else 421),35);until(lambda:st()[8]!=before[8] and not st()[881]);assert st()[1017]==2;screen('route-zoom',['Walking route'])
        checks.append('route geometry survives zoom and bounded geometry reloading')
        os_lock();assert st()[1015]==0 and st()[1017]==0 and st()[687]==0 and st()[688]==0 and read(0x5fb96000+858*8,128)==bytes(128)
        checks.append('OS lock erases route/endpoints and worker state; unlock restores graph availability without route history')
        stop();start();until(lambda:st()[1012]);assert st()[1015]==0 and st()[1017]==0 and st()[687]==0 and st()[688]==0 and read(0x5fb96000+858*8,128)==bytes(128)
        query('residence hotel');choose(0);query('landesbibliothek');choose(1)
        throttle(1,True);panel();tap(40,st()[9]-(52 if a.mobile else 36)-69);until(lambda:st()[1016]);tap(240 if a.mobile else 380,st()[9]-(52 if a.mobile else 36)-69);throttle(1,False);until(lambda:not st()[1016]);assert st()[1015]==0 and st()[1017]==0 and st()[687]==0 and st()[688]==0 and read(0x5fb96000+858*8,128)==bytes(128)
        time.sleep(.5);assert st()[1015]==0 and st()[1017]==0 and st()[687]==0 and st()[688]==0 and read(0x5fb96000+858*8,128)==bytes(128);screen('cancelled-route',['Walking route'] if st()[1013] else [])
        checks.append('Cancel/Clear during an IRQ-driven graph read rejects the late completion and keeps endpoints cleared')
        query('residence hotel');choose(0);query('landesbibliothek');choose(1);plan();result('after-cancel-restart')
        report=dict(passed=True,mobile=a.mobile,uuid=session['uuid'],saved_data_used=False,pixel_wifi_touched=False,loader_sha256=m['loader_sha256'],checks=checks,samples=samples,direction_selections=direction_selections,lock_observations=interrupts,graph_sha256=m['map_region']['storage_regions']['walking']['sha256'],nodes=43315,arcs=92464,scope='Offline named directions, step highlights, controls and recovery; no GPS')
        (out/'validation.json').write_text(json.dumps(report,indent=2)+'\n');print('PASS named directions, step highlights, Swap/Fit, places, manual endpoints, oracle, cancellation, lock and restart',flush=True);return
    finally:
        if q:
            try:
                for drive in cfg['Drive']:q.send('block_set_io_throttle',dict(device='drive'+drive['Identifier'],bps=0,bps_rd=0,bps_wr=0,iops=0,iops_rd=0,iops_wr=0))
            finally:q.close()
if __name__=='__main__':main()
