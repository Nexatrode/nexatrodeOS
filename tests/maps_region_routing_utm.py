#!/usr/bin/env python3
"""Offline directions and route controls on disposable desktop/mobile UTM.

Only explicitly marked maps-region-routing desktop/mobile fixtures are accepted.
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
    stage=a.guest.resolve();assert stage.is_relative_to(ROOT/('build/mobile-browser' if a.mobile else 'build/desktop-apps')) and stage.name=='maps-region-routing' and (stage/'.disposable-build').is_file()
    m=json.loads((stage/'build.json').read_text());session=json.loads((stage/'session.json').read_text());assert m['map_large_import'] and m['map_files'] and m['map_import'] and m['saved_data_used'] is session['saved_data_used'] is False
    data=Path(session['bundle']).resolve()/'Data';assert data.parent.parent==stage and data.parent.suffix=='.utm'
    cfg=plistlib.loads((data.parent/'config.plist').read_bytes());assert cfg['Information']['UUID']==session['uuid'] and [x['ImageName'] for x in cfg['Drive']]==['blank.img','maps.img']
    assert not any((data/n).is_symlink() for n in ('blank.img','maps.img','loader.img'))
    assert hashlib.sha256((data/'loader.img').read_bytes()).hexdigest()==m['loader_sha256']==session['loader_sha256']
    assert all(hashlib.sha256((ROOT/n).read_bytes()).hexdigest()==h for n,h in m['sources'].items())
    assert not host_locked();out=stage/'region-routing-verification';out.mkdir(exist_ok=True);(out/'harness-used.py').write_bytes(Path(__file__).read_bytes())
    q=None;lc=None;checks=[];interrupts=[];last_activity=0;disk_patch=None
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
        norm=lambda x:re.sub('[^a-z0-9]','',unicodedata.normalize('NFKD',x).encode('ascii','ignore').decode().lower());end=time.monotonic()+(300 if name=='files-picker' else 180 if name in ('enrollment','confirmation','enrolled','unlock-form','resume-locked') else 40)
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
            swipe();screen('unlock-form',['CONTINUE']);tap_p(280,2340-77*SCALE);word(PASSWORD);tap_p(540,2340-29*SCALE);until(active)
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
        import sys
        sys.path.insert(0,str(ROOT/'tests'))
        from maps_walk_paged_test import Graph
        graph=Graph(ROOT/'build/maps-region-routing-data/full-region.nxwalk')
        samples=[]
        if st()[967]==0:
            picker();assert choose(0)==2;tap(100,220);until(lambda:st()[961]==5 and st()[13]==0,600)
        if st()[880]:
            if st()[961]:tap(80,264);until(lambda:st()[961]==0)
            tap(85,26);until(lambda:not st()[880])
        until(lambda:st()[11]==4 and st()[1012] and st()[874] and st()[13]==0)
        screen('full-region-coverage',['Full-region walking'])
        checks.append('full imported-region walking coverage label is visible on the actual Maps UI')
        width=360 if a.mobile else 560
        def bottom():return st()[9]-(52 if a.mobile else 36)
        def close_search():
            if st()[705]:tap(width-28,93);until(lambda:not st()[705] and not st()[1005])
            if a.mobile:until(lambda:st()[9]>600)
        def query(text):
            close_saved();close_search();tap(169 if a.mobile else 369,35);until(lambda:st()[705])
            for c in text:key({' ':'spc'}.get(c,c));time.sleep(.02)
            until(lambda:not st()[1005] and st()[707]>0 and read(0x5fb96000+712*8,49).split(b'\0')[0].decode('utf8')==text)
            if a.mobile:tap_p(80*SCALE,2340-248*SCALE);until(lambda:not st()[706] and st()[9]>600);tap(80,168)
            else:key('ret')
            until(lambda:not st()[705] and st()[513] and not st()[881])
        def panel():
            if not st()[1013]:tap(width-50,st()[9]-16);until(lambda:st()[1013])
        def choose_end(which):
            panel();revision=st()[1022];tap(40 if which==0 else width*.65,bottom()-108);until(lambda:st()[1015]&(1<<which) and st()[1022]>revision)
        def plan(expect=2):
            panel();revision=st()[1022];tap(40,bottom()-69);until(lambda:st()[1022]>revision and st()[1017] in (2,3,4,5,7,8) and not st()[1016] and not st()[881],240)
            assert st()[1017]==expect,(expect,st()[1017],st()[875:880])
        def result(label):
            v=st();assert v[1017]==2 and v[1023]==100068 and v[877]==1048576 and v[875]<2000 and v[876]>0
            signed=lambda n:n if n<2**63 else n-2**64
            start=tuple(signed(x)/1e9 for x in v[680:682]);end=tuple(signed(x)/1e9 for x in v[682:684]);status,cm=graph.oracle(start,end);assert status==2 and cm==v[1019]
            sample=dict(label=label,start=start,end=end,reference_cm=cm,cm=v[1019],points=v[1018],directions=v[687],visited=v[1020],elapsed_us=v[1021],page_reads=v[875],evictions=v[876],cache_payload_bytes=v[877],fixed_routing_bytes=v[879]);samples.append(sample);screen(label,['Walking route','km/h']);print(json.dumps(sample),flush=True)
        query('residence hotel');choose_end(0);query('landesbibliothek');choose_end(1);plan();result('local-reference');assert samples[-1]['cm']==62551 and st()[687]==9
        checks.append('local reference route and all named direction totals remain correct with demand-paged routing')
        query('residence hotel');choose_end(0);query('post ruggell');choose_end(1);plan();result('vaduz-to-ruggell');assert samples[-1]['cm']>1000000 and samples[-1]['visited']>65536
        query('post ruggell');choose_end(0);query('balzers');choose_end(1);plan();result('north-to-south');assert samples[-1]['cm']>2000000
        revision=st()[1022];tap(40,bottom()-23);until(lambda:st()[1022]>revision and st()[1017]==2 and not st()[1016] and not st()[881],240);result('south-to-north')
        checks.append('long routes outside the old crop and across the imported region match independent Dijkstra; over 65536 nodes visited without truncation')
        tap(width-45,bottom()-23);until(lambda:st()[689]);rows=max(1,min(6,(bottom()-64-108)//54));tap(width-40,bottom()-20);until(lambda:st()[690]==rows);tap(70,64+6+48+25);until(lambda:st()[688]==rows+1 and not st()[689] and not st()[881]);screen('long-route-step',['Walking route'])
        tap(width//2,bottom()-23);until(lambda:st()[688]==0 and not st()[881]);screen('long-route-fit',['Walking route','km/h'])
        before=st();zoom_in=before[8]<6;tap((275 if zoom_in else 221) if a.mobile else (475 if zoom_in else 421),35);until(lambda:st()[8]!=before[8] and not st()[881]);assert st()[1017]==2
        checks.append('long-route directions page/select, segment fit, full overview and zoom remain usable')
        # Full-coverage and near-path failure are separate and chosen by real map taps.
        def pick_point(point=None):
            if st()[513]:tap(width-28,bottom()-75);until(lambda:not st()[513])
            panel();tap(width-30,35);until(lambda:not st()[881]);tap(width*.65,bottom()-108);until(lambda:st()[1014]==2)
            if point is None:tap(8,114)
            else:
                v=st();signed=lambda n:n if n<2**63 else n-2**64;cx=signed(v[5])/1e9;cy=signed(v[6])/1e9;units=v[7]/1e12;x=width/2+(point[0]-cx)/units;y=(64+bottom())/2-(point[1]-cy)/units;assert 0<x<width and 64<y<bottom()-174,(x,y);tap(x,y)
            until(lambda:st()[1015]==3 and not st()[1014])
        query('residence hotel');choose_end(0);pick_point();plan(8);screen('outside-coverage',['Outside imported walking coverage'])
        pick_point((.07,.05));plan(4);screen('away-from-supported-paths',['More than 100 m'])
        checks.append('manual taps distinguish outside imported coverage from inside coverage but over 100 m from supported paths')
        query('residence hotel');choose_end(0);query('post ruggell');choose_end(1)
        throttle(1,True);panel();tap(40,bottom()-69);until(lambda:st()[1016]);tap(width*.65,bottom()-69);throttle(1,False);until(lambda:not st()[1016]);assert st()[1015]==0 and st()[687]==0
        time.sleep(.3);assert st()[1015]==0 and st()[1017]==0
        checks.append('Clear cancels an actual delayed graph-page request; late I/O cannot restore the route')
        query('residence hotel');choose_end(0);query('post ruggell');choose_end(1);throttle(1,True);tap(40,bottom()-69);until(lambda:st()[1016]);os_lock();assert st()[1015]==0 and st()[687]==0 and st()[688]==0 and read(0x5fb96000+858*8,128)==bytes(128)
        checks.append('OS lock erases route labels, directions, worker state and page cache after an in-flight route request; unlock restores coverage')
        stop();start();until(lambda:st()[874]);assert st()[1015]==0 and st()[687]==0
        query('residence hotel');choose_end(0);query('post ruggell');choose_end(1);plan();result('after-lock-restart')
        # Alter only a checked public graph page in this stopped disposable disk.
        stop();disk=data/'maps.img';assert disk.is_file() and not disk.is_symlink() and disk.stat().st_size==384*1024*1024
        with disk.open('r+b') as f:
            f.seek(2*1024*1024);catalogues=[f.read(4096),f.read(4096)];valid=[c for c in catalogues if c[:8]==b'NXMRCT01' and hashlib.sha256(c[:1024]).digest()==c[1024:1056]];catalog=max(valid,key=lambda c:struct.unpack_from('<Q',c,8)[0]);bank,present=struct.unpack_from('<II',catalog,16+3*136+128);assert bank in (0,1) and present==2
            base=64*1024*1024+(6+bank)*32*1024*1024;f.seek(base);directory=f.read(8192);assert struct.unpack_from('<I',directory,8)[0]==4;graph_at=struct.unpack_from('<Q',directory,256+66*80)[0];at=base+graph_at+16384;assert 64*1024*1024<at<352*1024*1024
            f.seek(at);original=f.read(1);f.seek(at);f.write(bytes([original[0]^1]));f.flush();os.fsync(f.fileno());disk_patch=(at,original)
        start();query('residence hotel');choose_end(0);query('post ruggell');choose_end(1);plan(7);screen('corrupt-graph-page',['data damaged']);assert not st()[1018] and not st()[687]
        stop()
        with disk.open('r+b') as f:f.seek(disk_patch[0]);f.write(disk_patch[1]);f.flush();os.fsync(f.fileno())
        disk_patch=None;start();query('residence hotel');choose_end(0);query('post ruggell');choose_end(1);plan();result('after-page-repair')
        checks.append('a corrupted public node page is rejected without a partial route; restoring it and cold restart recovers routing')
        report=dict(passed=True,mobile=a.mobile,uuid=session['uuid'],saved_data_used=False,pixel_wifi_touched=False,loader_sha256=m['loader_sha256'],checks=checks,samples=samples,lock_observations=interrupts,graph_sha256=m['map_region']['storage_regions']['walking']['sha256'],nodes=100068,arcs=210694,cache_payload_limit=1048576,scope='Full imported Liechtenstein walking subset; manual endpoints, no GPS')
        (out/'validation.json').write_text(json.dumps(report,indent=2)+'\n');print('PASS full-region paged routing, coverage, long routes, controls, cancellation, lock/restart and corrupt-page recovery',flush=True)
    finally:
        if disk_patch:
            stop()
            with (data/'maps.img').open('r+b') as f:f.seek(disk_patch[0]);f.write(disk_patch[1]);f.flush();os.fsync(f.fileno())
        if q:
            try:
                for drive in cfg['Drive']:q.send('block_set_io_throttle',dict(device='drive'+drive['Identifier'],bps=0,bps_rd=0,bps_wr=0,iops=0,iops_rd=0,iops_wr=0))
            finally:q.close()
if __name__=='__main__':main()
