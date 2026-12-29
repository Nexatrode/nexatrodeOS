#!/usr/bin/env python3
"""Unified phone OS-wrapped session lifecycle: input, apps, Files, Ladybird, scanout and physical RAM."""
import argparse,contextlib,hashlib,json,os,plistlib,re,shutil,struct,subprocess,time,xml.etree.ElementTree as ET
from pathlib import Path
from desktop_gpu_motion import MotionQmp,host_locked
from mobile_browser_utm import stage as verify_stage,ctl,listed_status,prepare_serial_log,resume_qmp_prelaunch,start_vm
from mobile_ladybird_input import form_control_screen_point,MOBILE_KEYBOARD_BAR_Y,latest_browser_scroll,successful_public_page
ROOT=Path(__file__).resolve().parents[1]
PASSWORD='disposablemobilealpha'
NAME='mobileprivate42'
SCALE=2.6086957
LOADER_MAGIC_64=0x5e14dead14de5ead
PT_SEL4_CAPDL_FRAME_DATA=0x64c34004

def embedded_frame_bytes(loader_path:Path)->int:
    blob=loader_path.read_bytes()
    off=blob.index(struct.pack('<Q',LOADER_MAGIC_64))
    hdr=struct.unpack_from('<8Q',blob,off)
    num_regions=hdr[7]
    regions=[struct.unpack_from('<4Q',blob,off+64+i*32) for i in range(num_regions)]
    data_start=off+64+num_regions*32
    _,ph_size,ph_off,_=regions[-1]
    ph_bytes=blob[data_start+ph_off:data_start+ph_off+ph_size]
    return sum(
        ph[5]
        for i in range(0,len(ph_bytes),56)
        if (ph:=struct.unpack_from('<II6Q',ph_bytes,i))[0]==PT_SEL4_CAPDL_FRAME_DATA
    )

def merge_physical_ranges(frames,max_chunk=64*1024*1024):
    ordered=sorted(set(frames))
    merged=[]
    for addr,size in ordered:
        if merged and merged[-1][0]+merged[-1][1]>addr:
            raise AssertionError(('overlapping physical frames',hex(merged[-1][0]),hex(addr)))
        if merged and merged[-1][0]+merged[-1][1]==addr and merged[-1][1]+size<=max_chunk:
            merged[-1]=(merged[-1][0],merged[-1][1]+size)
        else:
            merged.append((addr,size))
    return merged

def resolve_child_vspace_frames(stage:Path,report_text:str,programs,shared_names,read_fn):
    import sys
    sys.path.insert(0,str(ROOT/'experiments/desktop-apps'))
    from session import program
    shift=embedded_frame_bytes(stage/'loader.img')
    pt_addrs=[int(x,16)-shift for x in re.findall(r"PageTable: '[^']+' @ (0x[0-9a-f]+)",report_text)]
    pt_lo=min(pt_addrs)&~4095
    pt_hi=(max(pt_addrs)+4096)&~4095
    pt_blob=read_fn(pt_lo,pt_hi-pt_lo)
    def u64(pa):
        if pt_lo<=pa<=pt_hi-8:
            return struct.unpack_from('<Q',pt_blob,pa-pt_lo)[0]
        return struct.unpack('<Q',read_fn(pa,8))[0]
    def walk(pgd,va):
        e0=u64(pgd+((va>>39)&0x1ff)*8)
        if (e0&3)!=3:return None
        e1=u64((e0&0xfffffffff000)+((va>>30)&0x1ff)*8)
        if (e1&3)!=3:return None
        e2=u64((e1&0xfffffffff000)+((va>>21)&0x1ff)*8)
        if (e2&3)==1:return (e2&0xffffffe00000,0x200000)
        if (e2&3)!=3:return None
        e3=u64((e2&0xfffffffff000)+((va>>12)&0x1ff)*8)
        if (e3&3)==3:return (e3&0xfffffffff000,0x1000)
        return None
    xml=ET.fromstring((stage/'mobile.system').read_text())
    pds={el.attrib['name']:el for el in xml.iter('protection_domain')}
    mrs={el.attrib['name']:int(el.attrib['size'],0) for el in xml.findall('memory_region')}
    shared_set=set(shared_names)
    resolved={}
    for pd_name,image in programs:
        m_pgd=re.search(rf"PageTable: 'pgd_{re.escape(pd_name)}' @ (0x[0-9a-f]+)",report_text)
        assert m_pgd,('missing pgd in report',pd_name)
        pgd=int(m_pgd.group(1),16)-shift
        pd_el=pds[pd_name]
        r=walk(pgd,0x7ffffffff000);assert r and r[1]==4096,(pd_name,'ipcbuf',r)
        resolved[('ipcbuf',pd_name)]=r
        stack_sz=int(pd_el.attrib.get('stack_size','0x1000'),0)
        for va in range(0x7fffffffe000-stack_sz,0x7fffffffe000,4096):
            r=walk(pgd,va);assert r and r[1]==4096,(pd_name,'stack',hex(va),r)
            resolved[('stack',pd_name,va)]=r
        _,segs=program(stage/image)
        for kind,flags,_,va,_,_,length,_ in segs:
            if kind!=1 or not (flags&2):continue
            at=va&~4095;end=(va+length+4095)&~4095
            while at<end:
                r=walk(pgd,at);assert r,(pd_name,'elf',hex(at))
                resolved[('elf',pd_name,at)]=r
                at+=r[1]
        for mp in pd_el.findall('map'):
            mr=mp.attrib['mr']
            if mr not in shared_set:continue
            base_va=int(mp.attrib['vaddr'],0);va=base_va;end=base_va+mrs[mr]
            while va<end:
                r=walk(pgd,va);assert r,(pd_name,'mr',mr,hex(va))
                resolved[('mr',mr,va-base_va)]=r
                va+=r[1]
    seen_mrs={k[1] for k in resolved if k[0]=='mr'}
    assert seen_mrs==shared_set,('unmapped shared MRs',shared_set-seen_mrs)
    return sorted(set(resolved.values()))

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--guest',type=Path,required=True)
    ap.add_argument('--qmp-only',action='store_true',help='use QMP/screendump without visible-screen checks; UTM still needs macOS awake to launch')
    ap.add_argument('--workers-only',action='store_true',
                    help='check the worker and encrypted browser storage across lock/restart')
    ap.add_argument('--resource-queue-only',action='store_true',
                    help='check HTTPS resource admission and cancellation in the disposable browser')
    a=ap.parse_args()
    stage,m=verify_stage(a.guest);session=json.loads((stage/'session.json').read_text())
    assert m['maps_os_unlock'] and session['saved_data_used'] is False
    if a.workers_only and not (m.get('ladybird_workers') and m.get('encrypted_browser_storage')):
        ap.error('--workers-only requires the wrapped storage and dedicated-worker profile')
    if a.resource_queue_only and not m.get('native_fetch_candidate'):
        ap.error('--resource-queue-only requires the native Fetch profile')
    data=Path(session['bundle'])/'Data';assert data.parent.parent==stage and data.resolve()==data
    cfg=plistlib.loads((data.parent/'config.plist').read_bytes());assert cfg['Information']['UUID']==session['uuid']
    assert [d['ImageName'] for d in cfg['Drive']]==['blank.img','maps.img']
    assert all(not (data/n).is_symlink() for n in ('blank.img','maps.img','loader.img'))
    assert hashlib.sha256((data/'loader.img').read_bytes()).hexdigest()==m['loader_sha256']==session['loader_sha256']
    # QMP-only omits screenshots and visible-screen assertions, but UTM still
    # needs an awake, unlocked macOS session to launch the guest and create the
    # named-pipe QMP endpoints. Fail before invalidating results or waiting on
    # FIFOs that cannot have a writer while the host is locked.
    assert not host_locked(), 'Mac is locked; unlock it before starting the disposable UTM session (QMP-only still needs UTM running)'
    out=stage/'session-verification';out.mkdir(exist_ok=True)
    # A failed run must never leave a previous pass looking current. Invalidate
    # both result records before touching the VM; the success path below writes
    # them back only after every lifecycle and recovery assertion has passed.
    (out/'validation.json').unlink(missing_ok=True)
    if a.workers_only:
        (out/'worker-storage-validation.json').unlink(missing_ok=True)
    if a.resource_queue_only:
        (out/'resource-queue-validation.json').unlink(missing_ok=True)
    session.update(test_passed=False,maps_os_unlock_passed=False)
    session.pop('validation',None)
    (stage/'session.json').write_text(json.dumps(session,indent=2)+'\n')
    (out/'harness-used.py').write_bytes(Path(__file__).read_bytes());q=None;checks=[];erasures=[];last_awake=0.0
    def connect():
        nonlocal q
        monitor=MotionQmp(data/'monitor')
        try:
            monitor.input=os.open(str(monitor.path)+'.in',os.O_WRONLY|os.O_NONBLOCK)
            try:
                resume_qmp_prelaunch(monitor)
            except RuntimeError as error:
                if 'Expecting capabilities negotiation' not in str(error):
                    raise
                monitor.send('qmp_capabilities')
                resume_qmp_prelaunch(monitor)
        except BaseException:
            # The new QEMU process may not have opened its FIFO yet. Release
            # the client lock so the cold-boot loop can retry the connection.
            monitor.close()
            raise
        q=monitor
    def read(address,n):
        p=data/'mobile-session-read.bin'
        try:q.send('pmemsave',{'val':address,'size':n,'filename':str(p)});return p.read_bytes()
        finally:p.unlink(missing_ok=True)
    def status():
        for _ in range(30):
            b=read(0x5fb98000,32);s=struct.unpack('<IIQQII',b)
            if s[0] and not s[0]&1 and s[0]==struct.unpack('<I',read(0x5fb98000,4))[0]:return s
        return (0,)*6
    def ui():return struct.unpack('<13Q',read(0x5fb92000,104))
    def browser():return struct.unpack('<5I',read(0x5fb90000,20))
    def st():
        for _ in range(40):
            raw=read(0x5fb96000,8192);s=struct.unpack('<1024Q',raw)
            if s[0] and not s[0]&1 and s[0]==struct.unpack('<Q',read(0x5fb96000,8))[0]:return s
        return (0,)*1024
    def file_state():return read(0x5fb9c000,4096)
    def trace():return (data/'trace.log').read_text(errors='replace') if (data/'trace.log').exists() else ''
    def guard():
        s=trace()
        assert not any(x in s for x in ('MAPS_LOCK|FAIL|','ERASURE_FAILED','COMAPS|FAIL|','LADYBIRD|FAIL|','VMFault','panicked at','MON|ERROR','Data Abort')),s[-5000:]
    def keep_awake():
        nonlocal last_awake
        if time.monotonic()-last_awake>12.0 and status()[1]==1:
            # The mobile shell's idle timer requires a completed pointer
            # action; key and hover-only keepalives can leave the OS lock to
            # fire during a long browser fixture load. Tap the inert status
            # bar area, outside every application control.
            pos(540,100,True);time.sleep(.04);pos(540,100,False);last_awake=time.monotonic()
    def until(fn,seconds=90,awake=False):
        end=time.monotonic()+seconds
        while time.monotonic()<end:
            guard();v=fn()
            if v:return v
            if awake:keep_awake()
            time.sleep(.08)
        browser_queue=struct.unpack('<8I',read(0x5fb91000,32))
        maps_state=st()
        raise TimeoutError('phone lifecycle status '+str(status())+' UI '+str(ui()[:4])+' browser '+str(browser())+' browser queue '+str(browser_queue)+' maps '+str(maps_state[:16])+' private '+str(maps_state[848:858]))
    def pos(x,y,down=None):
        events=[{'type':'abs','data':{'axis':axis,'value':round(v*32767/(limit-1))}} for axis,v,limit in (('x',x,1080),('y',y,2340))]
        if down is not None:events.append({'type':'btn','data':{'button':'left','down':down}})
        q.send('input-send-event',{'events':events})
    def tap_p(x,y):pos(x,y,True);time.sleep(.08);pos(x,y,False);time.sleep(.15)
    def ltap(x,y):tap_p(x*SCALE,y*SCALE)
    def tap(x,y):tap_p(x*3,80*SCALE+y*3)
    def key(k):
        q.send('input-send-event',{'events':[{'type':'key','data':{'down':d,'key':{'type':'qcode','data':k}}} for d in (True,False)]})
        time.sleep(.08)
    def wait_ui_copy(before,timeout=1.5):
        end=time.monotonic()+timeout
        while time.monotonic()<end:
            if 'UIINPUT|SCANOUT' in trace()[before:]:return
            time.sleep(.015)
    def word(text):
        for c in text:
            key(c)
            time.sleep(.25)
    def lock_word(text):
        # QMP send-key emits a complete press/release per character. The
        # batched input-send-event path can collapse adjacent lock-screen keys.
        for c in text:
            q.send('send-key',{'keys':[{'type':'qcode','data':c}],'hold-time':60})
            # Leave time for the protected setup-screen's UI task to consume
            # each event; a tight burst can silently drop characters under
            # host load even though QMP acknowledged every command.
            time.sleep(.45)
    def lock_enter():
        q.send('send-key',{'keys':[{'type':'qcode','data':'ret'}],'hold-time':60})
        time.sleep(.18)
    def url_word(text):
        names={' ':'spc',':':'semicolon','/':'slash','.':'dot','-':'minus','?':'slash','=':'equal','+':'equal'}
        shifts={':','?','+'}
        for ch in text:
            shift=ch in shifts or ch.isupper()
            ev=[]
            if shift:ev.append({'type':'key','data':{'down':True,'key':{'type':'qcode','data':'shift'}}})
            ev.extend({'type':'key','data':{'down':d,'key':{'type':'qcode','data':names.get(ch,ch.lower())}}} for d in (True,False))
            if shift:ev.append({'type':'key','data':{'down':False,'key':{'type':'qcode','data':'shift'}}})
            q.send('input-send-event',{'events':ev});time.sleep(.075)
    def screen(name=None):
        p=data/'mobile-session.ppm';q.send('screendump',{'filename':str(p)})
        rows=subprocess.run(['tesseract',str(p),'stdout','--psm','11','tsv'],capture_output=True,text=True,check=True,timeout=90).stdout
        import csv
        result=[r for r in csv.DictReader(rows.splitlines(),delimiter='\t') if r.get('text','').strip()]
        if name:
            subprocess.run(['magick',str(p),str(out/(name+'.png'))],check=True)
            (out/(name+'.txt')).write_text(' '.join(r['text'] for r in result))
        return result
    def click_word(text):
        end=time.monotonic()+45
        while time.monotonic()<end:
            rows=screen();found=[r for r in rows if r['text'].lower()==text.lower()]
            if found:
                r=found[0];tap_p(int(r['left'])+int(r['width'])/2,int(r['top'])+int(r['height'])/2);return
            guard();time.sleep(.2)
        raise AssertionError((text,' '.join(r['text'] for r in rows)))
    def screenshot(name,words,awake=False,timeout=35):
        end=time.monotonic()+timeout
        norm=lambda s:re.sub('[^a-z0-9]','',s.lower())
        p=data/'mobile-session.ppm'
        while time.monotonic()<end:
            rows=screen(name);text=' '.join(r['text'] for r in rows)
            if not all(norm(w) in norm(text) for w in words) and p.is_file():
                extra=subprocess.run(['tesseract',str(p),'stdout','--psm','6'],capture_output=True,text=True,check=True,timeout=90).stdout
                text=text+' '+extra
                (out/(name+'.txt')).write_text(text)
            if all(norm(w) in norm(text) for w in words):return
            if awake:keep_awake()
            time.sleep(.2)
        raise AssertionError((name,words,text))
    def swipe():
        pos(540,2050,True)
        for y in (1950,1850,1750,1650,1550):pos(540,y);time.sleep(.1)
        pos(540,1550,False);time.sleep(.3)
    def touch_type_lock_passphrase(text):
        win_w=1080.0/SCALE;win_h=2340.0/SCALE
        kx=17.0;ky=win_h-285.0;kw=win_w-34.0
        for ch in text:
            if ch in 'qwertyuiop':
                idx='qwertyuiop'.index(ch);lx=kx+4.0+(idx+0.5)*(kw-8.0)/10.0-1.0;ly=ky+42.0+17.0
            elif ch in 'asdfghjkl':
                idx='asdfghjkl'.index(ch);lx=kx+17.0+(idx+0.5)*(kw-34.0)/9.0-1.0;ly=ky+80.0+17.0
            elif ch in 'zxcvbnm':
                idx='zxcvbnm'.index(ch);lx=kx+37.0+(idx+0.5)*(kw-74.0)/7.0-1.0;ly=ky+118.0+17.0
            else:
                raise ValueError(f'unsupported touch lock character: {ch}')
            before=len(trace())
            ltap(lx,ly)
            wait_ui_copy(before)
        lock_submit()
    def lock_submit():
        # Submit through the lock UI's keyboard action. A synthetic pointer
        # reaches the Continue button visually, but this path does not activate
        # it consistently on the phone input service; Return is covered by the
        # dedicated keyboard-only UTM test.
        key('ret')
    def unlock(wrong=False,touch=False,already_revealed=False):
        nonlocal last_awake
        # A failed attempt leaves the unlock keyboard visible. Swiping again
        # from that state can be interpreted as input on the keyboard and
        # discard the next entry, so only reveal it when coming from lockscreen.
        if not already_revealed:swipe()
        if wrong:
            word('incorrectpassword');lock_submit()
            assert not status()[1];screenshot('wrong-password',['Unable to unlock'],timeout=180)
            # One failed PBKDF2 verification starts a one-second cooldown at
            # completion. Give the guest clock and scheduler a wider margin
            # before the next attempt; otherwise a correct passphrase sent
            # immediately after a slow QMP/OCR turn can correctly return Wait.
            time.sleep(3.0);return
        if touch:
            screenshot('touch-unlock-keyboard',['UNLOCK','CONTINUE'])
            touch_type_lock_passphrase(PASSWORD)
        else:
            # The protected lock surface can lose characters from the faster
            # tablet-style key event stream while KDF work has the guest busy.
            # Use QMP's serialized key path, already used for enrollment, so
            # the recovery check verifies the intended passphrase exactly.
            lock_word(PASSWORD);lock_submit()
            until(lambda:status()[1]==1 and ui()[1]!=14,420)
        key('shift');last_awake=time.monotonic()
    def home():
        page=ui()[1]
        if page==0:return
        if page==16:ltap(40,65)
        elif page in (6,10):ltap(350,136)
        else:ltap(370,60)
        until(lambda:ui()[1]==0,35,awake=True)
    def open_maps():
        home();ltap(300,360);until(lambda:ui()[1]==19 and st()[4] and st()[13]==0,60,awake=True)
    def saved():
        if st()[880]:
            if st()[961]:tap(80,264);until(lambda:st()[961]==0,35,awake=True)
            tap(85,26);until(lambda:not st()[880],35,awake=True)
        tap(230,st()[9]-16);until(lambda:st()[849]==1 and st()[850]==1 and not st()[852],60,awake=True);assert st()[857]==status()[3]
    def close_saved():
        if st()[849]:tap(335,92);until(lambda:st()[849]==0,35,awake=True)
    def enter_address(value):
        viewport_before=browser()[4]
        ltap(247,80+18*3/SCALE)
        until(lambda:browser()[1]==1,120,awake=True)
        if viewport_before>1800:
            until(lambda:browser()[4]<1800,180,awake=True)
        time.sleep(.25)
        url_word(value)
        key('ret');time.sleep(.1)
    def tap_form_control(control_id):
        if browser()[1] or browser()[4]<1800:
            hide_start=len(trace())
            ltap(100,MOBILE_KEYBOARD_BAR_Y)
            until(lambda:browser()[1]==0 and browser()[4]>1800 and serial_marker('PAINT|MOBILE-FRAME|',trace()[hide_start:]),180,awake=True)
        # Exercise Ladybird's keyboard focus path until Tab has scrolled the
        # requested control into the live viewport. UART diagnostics can split
        # FOCUS-REVEAL records between components, so use the rendered control
        # box and the browser's current scroll/height instead of parsing a log.
        for _ in range(32):
            focus_start=len(trace())
            q.send('send-key',{'keys':[{'type':'qcode','data':'tab'}],'hold-time':60})
            time.sleep(.12)
            until(lambda focus_start=focus_start:
                  serial_marker('FORMS|FOCUS',trace()[focus_start:]),60,awake=True)
            if browser()[1] or browser()[4]<1800:
                hide_start=len(trace())
                ltap(100,MOBILE_KEYBOARD_BAR_Y)
                until(lambda:browser()[1]==0 and browser()[4]>1800 and
                      serial_marker('PAINT|MOBILE-FRAME|',trace()[hide_start:]),180,awake=True)
            box_matches=re.findall(
                r'FORMS\|BOX\|id='+re.escape(control_id)+
                r'\|x=([\d.-]+)\|y=([\d.-]+)\|w=([\d.-]+)\|h=([\d.-]+)',
                trace())
            if not box_matches:
                continue
            box=tuple(map(float,box_matches[-1]))
            scroll=float(browser()[2])
            visible_height=browser()[4]/3-70
            if box[1] < scroll or box[1]+box[3] > scroll+visible_height:
                continue
            point=form_control_screen_point(*box,scroll)
            ltap(*point)
            return
        raise AssertionError(f'Tab navigation did not focus and reveal {control_id}')
    def serial_marker(marker,text,max_splits=5,max_gap=240):
        if marker in text:return True
        mlen=len(marker)
        def step(k,idx,splits):
            while k<mlen and idx<len(text) and text[idx]==marker[k]:
                k+=1;idx+=1
            if k==mlen:return True
            if splits<=0:return False
            sub=marker[k:k+min(2,mlen-k)]
            end=min(len(text),idx+max_gap)
            pos=text.find(sub,idx+1,end)
            while pos>=0:
                if step(k,pos,splits-1):return True
                pos=text.find(sub,pos+1,end)
            return False
        pos=text.find(marker[:2])
        while pos>=0:
            if step(0,pos,max_splits):return True
            pos=text.find(marker[:2],pos+1)
        pos=text.find(marker[1:3])
        while pos>=0:
            if text.rfind(marker[0],max(0,pos-max_gap),pos)>=0 and step(1,pos,max_splits-1):
                return True
            pos=text.find(marker[1:3],pos+1)
        return False
    # Independently enumerate actual physical pages, rather than trusting erase logs.
    report_text=(stage/'report.txt').read_text()
    frames={}
    for size,n,address in re.findall(r"Page\((4 KiB|2 MiB)\): '([^']+)' @ (0x[0-9a-f]+)",report_text):frames[n]=(int(address,16),4096 if size=='4 KiB' else 2097152)
    shared=json.loads((stage/'session-layout.json').read_text())['private_shared'];private=[]
    for n,v in frames.items():
        if any(n.startswith('frame_mr_'+r+'_') for r in shared):private.append(v)
    import sys
    sys.path.insert(0,str(ROOT/'experiments/desktop-apps'));from session import program
    session_children=json.loads((stage/'session-layout.json').read_text())['children']
    simplex_children={'messages_app','simplex_agent','photo_reader','photo_worker','transcript_worker'}
    expected_children={'offline_map','map_store','native_browser','browser_https',*simplex_children}|({'files_picker'} if m.get('map_files') else set())
    assert expected_children.issubset(session_children),session_children
    programs=[('offline_map','offline-map.elf'),('map_store','map-store.elf'),
              ('messages_app','rust_messages_agent_app.elf'),('simplex_agent','agentstore_probe.elf'),
              ('photo_reader','slint_photo_reader.elf'),('photo_worker','slint_photo_worker.elf'),
              ('transcript_worker','slint_transcript_worker.elf'),
              ('native_browser','browser.elf'),('browser_https','https-worker.elf')]
    if m.get('map_files'):
        programs.append(('files_picker','files-picker.elf'))
    if m.get('ladybird_workers'):
        for worker in ('browser_worker', 'browser_worker_2'):
            assert worker in session_children
            programs.append((worker, 'browser-worker.elf'))
    for pd,image in programs:
        _,segments=program(stage/image);seq=0
        for kind,flags,_,va,_,_,length,_ in segments:
            if kind!=1:continue
            at=va&~4095;end=(va+length+4095)&~4095
            while at<end:
                size=2097152 if at%2097152==0 and end-at>=2097152 else 4096
                n=f'frame_elf_{pd}_{seq:09d}';assert n in frames
                if flags&2:assert frames[n][1]==size;private.append(frames[n])
                at+=size;seq+=1
        for n,v in frames.items():
            if n.startswith('frame_'+pd+'_stack_') or n=='frame_ipcbuf_'+pd:private.append(v)
    assert len(private)>20
    hw_private=None;merged_private=None
    def erased():
        nonlocal hw_private,merged_private
        assert not status()[1] and not status()[4]
        if hw_private is None:
            hw_private=resolve_child_vspace_frames(stage,report_text,programs,shared,read)
            assert len(hw_private)==len(private),(len(hw_private),len(private))
            assert sum(n for _,n in hw_private)==sum(n for _,n in private)
            merged_private=merge_physical_ranges(hw_private)
        for address,size in merged_private:assert read(address,size)==bytes(size),('retained private page',hex(address),size)
        if m.get('map_files'):
            assert file_state()==bytes(4096),'files_picker observation page retained state while locked'
        erasures.append(dict(epoch=status()[2],activation=status()[3],frames=len(hw_private),bytes=sum(n for _,n in hw_private),managed_domains=[pd for pd,_ in programs]))
    def click_word_until(text,pred,timeout=45):
        end=time.monotonic()+timeout
        rows=[]
        while time.monotonic()<end:
            if pred():return
            rows=screen();found=[r for r in rows if r['text'].lower()==text.lower()]
            if found:
                r=found[0];tap_p(int(r['left'])+int(r['width'])/2,int(r['top'])+int(r['height'])/2)
                t_end=time.monotonic()+3.0
                while time.monotonic()<t_end:
                    if pred():return
                    guard();time.sleep(.08)
            guard();time.sleep(.2)
        raise AssertionError((text,ui()[:4],status(),' '.join(r['text'] for r in rows)))
    def manual_lock():
        old=status()[2];home()
        click_word_until('SETTINGS',lambda:ui()[1]==8)
        click_word_until('Privacy',lambda:ui()[1]==13)
        click_word_until('NOW',lambda:not status()[1] and status()[2]>old,timeout=60)
        erased();screenshot('manual-lock',['swipe'])
    def exercise_dedicated_workers(fixture_origin):
        from desktop_ladybird_storage_input import (
            WORKER_DYNAMIC_BASE, WORKER_FETCH_BASE, WORKER_FETCH_CASES, WORKER_POOL_BASE, WORKER_TIMERS_BASE,
            WORKER_MODULE_PAGE, WORKER_MODULE_PASS, WORKER_NAVIGATION_MODES, WORKER_PARALLEL_PASS,
            WORKER_RECOVERY_PASS, WORKER_ROUNDTRIP_PASS,
            fixture_log_offset, verify_worker_module_requests, verify_worker_navigation_trace,
            verify_worker_dynamic_requests, verify_worker_fetch_requests, verify_worker_pool_requests, verify_worker_requests,
            verify_worker_timer_requests, worker_fixture_passed,
        )
        assert fixture_origin, 'worker check requires the controlled HTTPS fixture'
        fixture_stage=ROOT/'build/ladybird-native-sites'

        def visit(path, result_path, timeout=120):
            offset=fixture_log_offset(fixture_stage)
            enter_address(fixture_origin+path)
            until(lambda:worker_fixture_passed(fixture_stage, offset, result_path),
                  timeout, awake=True)
            return offset

        visit('/native-worker.html', WORKER_ROUNDTRIP_PASS)
        offset=visit('/native-worker-failures.html', WORKER_RECOVERY_PASS)
        verify_worker_requests(fixture_stage,offset)
        visit('/native-worker-parallel.html', WORKER_PARALLEL_PASS)
        module_offset=visit(WORKER_MODULE_PAGE, WORKER_MODULE_PASS, timeout=180)
        verify_worker_module_requests(fixture_stage,module_offset)
        fetch_offset=fixture_log_offset(fixture_stage)
        for page,result in WORKER_FETCH_CASES:
            visit(WORKER_FETCH_BASE+page,WORKER_FETCH_BASE+result,timeout=180)
        verify_worker_fetch_requests(fixture_stage,fetch_offset)
        timer_offset=visit(WORKER_TIMERS_BASE+'test.html',WORKER_TIMERS_BASE+'pass.txt')
        verify_worker_timer_requests(fixture_stage,timer_offset)
        pool_offset=visit(WORKER_POOL_BASE+'test.html',WORKER_POOL_BASE+'pass.txt',timeout=150)
        verify_worker_pool_requests(fixture_stage,pool_offset)
        dynamic_offset=visit(WORKER_DYNAMIC_BASE+'test.html',WORKER_DYNAMIC_BASE+'pass.txt',timeout=210)
        verify_worker_dynamic_requests(fixture_stage,dynamic_offset)
        for mode in WORKER_NAVIGATION_MODES:
            start=len(trace())
            offset=visit(f'/native-worker-navigation-{mode}.html', WORKER_ROUNDTRIP_PASS, timeout=180)
            verify_worker_navigation_trace(
                trace()[start:], mode,
                delayed_script_requested=mode == 'starting' and
                worker_fixture_passed(fixture_stage, offset, '/native-worker-delayed.js'),
            )

    def reopen(touch=False,worker_fixture_origin=None):
        trace_before=len(trace())
        unlock(touch=touch);open_maps();saved();assert st()[851]==1;screenshot('recovered-'+str(status()[3]),[NAME,'Saved places'],awake=True)
        if m.get('map_files'):
            until(lambda:st()[964]==2 and st()[967]==1,60,awake=True)
        if m.get('encrypted_browser_storage'):
            home();ltap(300,190)
            until(lambda:ui()[1]==18 and browser()[3]==1,120,awake=True)
            until(lambda:serial_marker('BROWSER_STORAGE|JS-RECOVERED|localStorage',trace()[trace_before:]),120,awake=True)
            until(lambda:serial_marker('BROWSER_STORAGE|JS-COOKIE-RECOVERED',trace()[trace_before:]),120,awake=True)
            recovered_trace=trace()[trace_before:]
            assert serial_marker('BROWSER_STORAGE|JS-SESSION-EVICTED',recovered_trace),'session cookie survived browser process restart'
            assert not serial_marker('BROWSER_STORAGE|PROFILE-LOAD-FAILED',recovered_trace)
            recovery_msg='after OS unlock Ladybird recovers origin localStorage and persistent cookies from the wrapped vault, while session cookies are evicted'
            if recovery_msg not in checks:checks.append(recovery_msg)
            if worker_fixture_origin:
                exercise_dedicated_workers(worker_fixture_origin)
                checks.append('dedicated workers execute and exchange messages after cold locked reboot')
            home();open_maps();saved()
    def exercise_unified_apps(fetch_fixture_origin):
        close_saved();home()
        screenshot('launcher-home',['SIMPLEX','LADYBIRD','NEXAWAL','MAPS','SETTINGS'],awake=True)
        ltap(80,190);until(lambda:ui()[1]==6,35,awake=True)
        until(lambda:serial_marker('AGENT_RUNTIME|SERVICE_READY',trace()),120,awake=True)
        until(lambda:serial_marker('SIMPLEXIPC|MESSAGES_APP|LIST_CONNECTIONS_PASS',trace()),120,awake=True)
        screenshot('app-simplex',['SIMPLEX'],awake=True)
        home();ltap(80,360);until(lambda:ui()[1]==16,35,awake=True);screenshot('app-wallet',['Wallet'],awake=True)
        home();ltap(300,190);until(lambda:ui()[1]==18 and browser()[3]==1,60,awake=True)
        for marker in ('BROWSER_STORAGE|JS-ISOLATED|localStorage','BROWSER_STORAGE|JS-QUOTA-ATOMIC','BROWSER_STORAGE|JS-COOKIE-ISOLATED|origin'):
            until(lambda m_name=marker:serial_marker(m_name,trace()),60,awake=True)
        if not serial_marker('BROWSER|PAGE|id=0|',trace()):
            first_start=len(trace())
            enter_address('resource://ladybird-demo/first-page')
            until(lambda:browser()[1]==0 and serial_marker('BROWSER|PAGE|id=0|',trace()[first_start:]) and browser()[4]>=2000,120,awake=True)
        else:
            until(lambda:browser()[1]==0 and browser()[4]>=2000,120,awake=True)
        screenshot('ladybird-local-forms',['Native forms','LADYBIRD'],awake=True)
        full_height=browser()[4]
        edit_start=len(trace())
        key('tab')
        until(lambda:browser()[1]==1 and browser()[4]<full_height,180,awake=True)
        reduced_height=browser()[4]
        screenshot('ladybird-soft-keyboard',['HIDE','GO / ENTER'],awake=True)
        ltap(33,727)
        until(lambda:serial_marker('FORMS|EDIT',trace()[edit_start:]),120,awake=True)
        # Submit through the guest keyboard Enter event. The soft keyboard's
        # GO action is asynchronous and can be delayed behind frame/input work
        # on the VM, while Enter exercises the same trusted form default path
        # without relying on a screen-coordinate hit target.
        key('ret')
        until(lambda:serial_marker('FORMS|IMPLICIT-SUBMIT|trusted-default-button',trace()[edit_start:]),120,awake=True)
        ltap(100,MOBILE_KEYBOARD_BAR_Y)
        until(lambda:browser()[1]==0 and browser()[4]==full_height,180,awake=True)
        assert browser()[4]>reduced_height,(full_height,reduced_height,browser()[4])
        screenshot('ladybird-form-submitted',['Saved','Paris'],awake=True)
        https_start=len(trace())
        enter_address('https://example.com/')
        until(lambda:successful_public_page(trace()[https_start:],'https://example.com/'),180,awake=True)
        screenshot('ladybird-https',['documentation examples','LADYBIRD'],awake=True)
        back_first=len(trace())
        enter_address('resource://ladybird-demo/first-page')
        get_box_re=r'FORMS\|BOX\|id=mobile-get-go\|x=([\d.-]+)\|y=([\d.-]+)\|w=([\d.-]+)\|h=([\d.-]+)'
        until(lambda:serial_marker('BROWSER|PAGE|id=0|',trace()[back_first:]) and any(float(m[2])>=300.0 for m in re.findall(get_box_re,trace()[back_first:])),180,awake=True)
        screenshot('ladybird-https-back',['Native forms','LADYBIRD'],awake=True)
        get_start=len(trace())
        tap_form_control('mobile-get-go')
        until(lambda:successful_public_page(trace()[get_start:],'https://example.com/?term=Ladybird+native'),180,awake=True)
        screenshot('ladybird-get-form',['documentation examples','LADYBIRD'],awake=True)
        if fetch_fixture_origin:
            fetch_start=len(trace())
            fetch_fixture_url=fetch_fixture_origin+'/fetch-api.html'
            module_request_log=ROOT/'build/ladybird-native-sites/requests.jsonl'
            module_request_offset=module_request_log.stat().st_size if module_request_log.exists() else 0
            enter_address(fetch_fixture_url)
            until(lambda:serial_marker('NHTTPS|PAGE|url='+fetch_fixture_url+'|generation=',trace()[fetch_start:]),180,awake=True)
            until(lambda:serial_marker('NHTTPS|CHECK|fetch-api-post-body|ok=1',trace()[fetch_start:]),90,awake=True)
            until(lambda:serial_marker('SITE|IDLE|pending=0',trace()[fetch_start:]),60,awake=True)
            anonymous_start=len(trace())
            anonymous_url=fetch_fixture_origin+'/module-cors-anonymous.html'
            enter_address(anonymous_url)
            until(lambda:serial_marker('NHTTPS|PAGE|url='+anonymous_url+'|generation=',trace()[anonymous_start:]),180,awake=True)
            anonymous_checks=(
                'module-cors-exact-origin','module-cors-wildcard','module-cors-missing-denied',
                'module-cors-mismatch-denied','module-cors-redirect-denied',
            )
            for marker in anonymous_checks:
                until(lambda name=marker:serial_marker('NHTTPS|CHECK|'+name+'|ok=1',trace()[anonymous_start:]),60,awake=True)
            until(lambda:serial_marker('SITE|IDLE|pending=0',trace()[anonymous_start:]),60,awake=True)
            credentialed_start=len(trace())
            credentialed_url=fetch_fixture_origin+'/module-cors-credentials.html'
            enter_address(credentialed_url)
            until(lambda:serial_marker('NHTTPS|PAGE|url='+credentialed_url+'|generation=',trace()[credentialed_start:]),180,awake=True)
            for marker in ('module-cors-credentials-allowed','module-cors-credentials-wildcard-denied',
                           'module-cors-credentials-no-acac-denied'):
                until(lambda name=marker:serial_marker('NHTTPS|CHECK|'+name+'|ok=1',trace()[credentialed_start:]),60,awake=True)
            until(lambda:serial_marker('SITE|IDLE|pending=0',trace()[credentialed_start:]),60,awake=True)
            module_rows=[json.loads(line) for line in module_request_log.read_text()[module_request_offset:].splitlines()]
            module_rows=[row for row in module_rows if row['path'].startswith('/module-cors-')]
            module_paths=[row['path'] for row in module_rows]
            assert module_paths.count('/module-cors-credentialed.js')==1 and module_paths.count('/module-cors-credentialed-dependency.js')==1,module_rows
            assert module_paths.count('/module-cors-credentialed-wildcard.js')==1 and module_paths.count('/module-cors-credentialed-no-acac.js')==1,module_rows
            expected_module_origin=f'https://10.0.2.2:{fixture_cfg["good_port"]}'
            cors_module_rows=[row for row in module_rows if row['port']==fixture_cfg['cors_port']]
            assert all(row['origin']==expected_module_origin for row in cors_module_rows),cors_module_rows
            anonymous_module_rows=[row for row in cors_module_rows if not row['path'].startswith('/module-cors-credentialed')]
            assert all(row['cookie'] is None for row in anonymous_module_rows),anonymous_module_rows
            credentialed_module_rows=[row for row in cors_module_rows if row['path'].startswith('/module-cors-credentialed')]
            assert len(credentialed_module_rows)==4 and all('cors-session=present' in (row['cookie'] or '') for row in credentialed_module_rows),credentialed_module_rows
            screenshot('ladybird-module-credentials',['Credentialed module CORS','LADYBIRD'],awake=True)
            checks.append('native ES module graph: exact-origin and wildcard anonymous CORS; missing/mismatched origin and redirect denial; use-credentials propagates cookies through nested imports and rejects wildcard or missing ACAC')
            integrity_start=len(trace())
            integrity_url=fetch_fixture_origin+'/module-sri.html'
            enter_address(integrity_url)
            until(lambda:serial_marker('NHTTPS|PAGE|url='+integrity_url+'|generation=',trace()[integrity_start:]),180,awake=True)
            until(lambda:serial_marker('NHTTPS|CHECK|module-script-sri|ok=1',trace()[integrity_start:]),60,awake=True)
            until(lambda:serial_marker('SITE|IDLE|pending=0',trace()[integrity_start:]),60,awake=True)
            checks.append('external ES module Subresource Integrity: matching SHA-384 executes and mismatched integrity is blocked before evaluation')
            xhr_start=len(trace())
            enter_address(fetch_fixture_origin+'/xhr-native.html')
            for label in ('xhr-global','xhr-get','xhr-event-order','xhr-post','xhr-response-type-json',
                          'xhr-abort','xhr-after-abort','xhr-timeout','xhr-timeout-event-order'):
                until(lambda:serial_marker('NHTTPS|CHECK|'+label+'|ok=1',trace()[xhr_start:]),120,awake=True)
            until(lambda:serial_marker('SITE|IDLE|pending=0',trace()[xhr_start:]),90,awake=True)
            xhr_output=trace()[xhr_start:]
            assert not re.search(r'NHTTPS\|CHECK\|xhr-[^|]+\|ok=0',xhr_output)
            assert 'SCRIPT|UNHANDLED-EXCEPTION' not in xhr_output
            checks.append('XMLHttpRequest GET, POST, JSON, abort, recovery and timeout event ordering')
            encoding_start=len(trace())
            enter_address(fetch_fixture_origin+'/text-encoding.html')
            for label in ('text-encoding-global','text-encoder-utf8','text-encoder-encodeinto',
                          'text-decoder-utf8','text-decoder-label','text-decoder-fatal','text-decoder-bom'):
                until(lambda:serial_marker('NHTTPS|CHECK|'+label+'|ok=1',trace()[encoding_start:]),120,awake=True)
            checks.append('TextEncoder and TextDecoder UTF-8, legacy label, fatal error and BOM handling')
            post_start=len(trace())
            post_form_url=fetch_fixture_origin+'/post-form.html'
            enter_address(post_form_url)
            until(lambda:serial_marker('NHTTPS|PAGE|url='+post_form_url+'|generation=',trace()[post_start:]),180,awake=True)
            until(lambda:serial_marker('SITE|IDLE|pending=0',trace()[post_start:]) and serial_marker('FORMS|BOX|id=post-go|',trace()[post_start:]),120,awake=True)
            tap_form_control('post-go')
            post_result_url=fetch_fixture_origin+'/post-result.html'
            until(lambda:serial_marker('NHTTPS|PAGE|url='+post_result_url+'|generation=',trace()[post_start:]),180,awake=True)
            screenshot('ladybird-post-form',['POST FORM PASSED','LADYBIRD'],awake=True)
            if m.get('native_wasm_candidate'):
                wasm_start=len(trace())
                wasm_url=fetch_fixture_origin+'/native-wasm.html'
                enter_address(wasm_url)
                until(lambda:serial_marker('NHTTPS|PAGE|url='+wasm_url+'|generation=',trace()[wasm_start:]),180,awake=True)
                wasm_checks=(
                    'wasm-global','wasm-validate-valid','wasm-call-export','wasm-imported-function',
                    'wasm-instruction-budget','wasm-memory-growth','wasm-memory-bound',
                    'wasm-aggregate-memory-alloc','wasm-aggregate-memory-grow','wasm-aggregate-memory-limit',
                    'wasm-validate-invalid','wasm-compile-error','wasm-async-compile',
                    'wasm-async-instantiate','wasm-complete','wasm-import-script-start',
                    'wasm-import-module-before','wasm-import-module-after','wasm-import-descriptors',
                    'wasm-export-descriptors','wasm-import-memory-created','wasm-import-global-created',
                    'wasm-import-table-created','wasm-import-memory-store-live','wasm-table-only-import',
                    'wasm-memory-only-import','wasm-global-only-import','wasm-memory-global-imports',
                    'wasm-nonfunction-imports','wasm-nonfunction-export-wrapper-identity',
                    'wasm-table-export-wrapper-identity','wasm-nonfunction-shared-state',
                    'wasm-nonfunction-import-type-error',
                )
                for name in wasm_checks:
                    until(lambda marker=name:serial_marker('NHTTPS|CHECK|'+marker+'|ok=1',trace()[wasm_start:]),180,awake=True)
                until(lambda:serial_marker('SITE|IDLE|pending=0',trace()[wasm_start:]),60,awake=True)
                wasm_trace=trace()[wasm_start:]
                assert 'SCRIPT|UNHANDLED-EXCEPTION' not in wasm_trace,wasm_trace[-5000:]
                checks.append('mobile Ladybird native WebAssembly passed all 33 validation, call, import-kind, wrapper-identity, shared-state, type-error, bounded memory/instruction, and async Promise markers; fixture requests drained with no unhandled exception')
            def screenshot_until_visible(path,predicate,timeout=45):
                # QMP may acknowledge screendump before the compositor has
                # replaced the prior page in its screenshot buffer.
                end=time.monotonic()+timeout
                last=None
                while time.monotonic()<end:
                    q.send('screendump',{'filename':str(path)})
                    # UTM can acknowledge screendump while the guest scanout
                    # is still publishing the frame requested above. Give the
                    # display path a short settle interval before sampling.
                    time.sleep(.12)
                    candidate=path.read_bytes()
                    header=re.match(rb'P6\s+(\d+)\s+(\d+)\s+255\s',candidate)
                    if header and tuple(map(int,header.groups()))==(1080,2340) and len(candidate)-header.end()==1080*2340*3:
                        body=candidate[header.end():]
                        last=predicate(body)
                        if last[0]>=100 and last[1]>=100:return candidate,header
                    time.sleep(.1)
                raise AssertionError(('new page did not reach mobile scanout',path.name,last))
            def physical_x(x):return round(x*3)
            def physical_y(y):return round(80*SCALE+(70+y)*3)
            if m.get('upstream_displaylist_candidate') and fetch_fixture_origin:
                # paint revisions belong to one browser-process lifetime and
                # reset when the app is recreated after the lock cycle above.
                # Compare marker counts across this navigation instead of
                # comparing the new process's revision with an old one.
                frame_pattern=r'PAINT\|MOBILE-FRAME\|phase=\d+\|revision=\d+\|'
                previous_frame_count=len(re.findall(frame_pattern,trace()))
                paint_start=len(trace())
                paint_url=fetch_fixture_origin+'/displaylist-context.html'
                enter_address(paint_url)
                until(lambda:serial_marker('NHTTPS|PAGE|url='+paint_url+'|generation=',trace()[paint_start:]),180,awake=True)
                until(lambda:serial_marker('SITE|IDLE|pending=0',trace()[paint_start:]),120,awake=True)
                until(lambda:len(re.findall(frame_pattern,trace()))>previous_frame_count,30,awake=True)
                scanouts=trace()[paint_start:].count('UIINPUT|SCANOUT')
                until(lambda:trace()[paint_start:].count('UIINPUT|SCANOUT')>scanouts,20,awake=True)
                time.sleep(.15)
                paint_path=data/'mobile-displaylist-parity.ppm'
                opacity_box=(physical_x(27),physical_y(145),physical_x(53),physical_y(171))
                def opacity_visible(body):
                    count=0
                    for py in range(opacity_box[1],opacity_box[3]):
                        for px in range(opacity_box[0],opacity_box[2]):
                            off=(py*1080+px)*3
                            r,g,b=body[off:off+3]
                            count+=r>=180 and 90<=g<=170 and 90<=b<=170
                    return count,count
                # A QMP scanout marker can arrive before the matching frame has
                # reached the screenshot buffer. Poll for this page's distinctive
                # translucent red block rather than accepting the previous page.
                raw,_=screenshot_until_visible(paint_path,opacity_visible)
                (out/'mobile-displaylist-context.ppm').write_bytes(raw)
                header=re.match(rb'P6\s+(\d+)\s+(\d+)\s+255\s',raw)
                assert header and tuple(map(int,header.groups()))==(1080,2340),'mobile display-list scanout has unexpected dimensions'
                pixels=raw[header.end():]
                assert len(pixels)==1080*2340*3,'mobile display-list scanout has unexpected pixel payload size'
                def region_count(x0,y0,x1,y1,predicate):
                    count=0
                    for py in range(y0,y1):
                        for px in range(x0,x1):
                            off=(py*1080+px)*3
                            if predicate(*pixels[off:off+3]):count+=1
                    return count
                def red_blue_gradient_visible(body):
                    red=blue=0
                    # The fixture's first block is a 240x48 CSS pixel
                    # gradient at 3x device scale, below the browser toolbar.
                    for py in range(530,710):
                        for px in range(0,735):
                            off=(py*1080+px)*3;r,g,b=body[off:off+3]
                            red+=r>=220 and g<=40 and b<=40
                            blue+=b>=220 and r<=40 and g<=40
                    return red,blue
                # The fixture uses normal flow so its geometry exercises the
                # supported mobile layout profile instead of absolute positioning.
                opacity_box=(physical_x(27),physical_y(145),physical_x(53),physical_y(171))
                opacity_pixels=region_count(*opacity_box,lambda r,g,b:r>=180 and 90<=g<=170 and 90<=b<=170)
                transform_box=(physical_x(22),physical_y(12),physical_x(45),physical_y(28))
                transform_pixels=region_count(*transform_box,lambda r,g,b:r<=8 and g>=247 and b<=8)
                old_transform_box=(physical_x(1),physical_y(1),physical_x(8),physical_y(8))
                old_transform_pixels=region_count(*old_transform_box,lambda r,g,b:r<=8 and g>=247 and b<=8)
                gradient_start=len(trace())
                gradient_frame_count=len(re.findall(frame_pattern,trace()))
                gradient_scanouts=trace().count('UIINPUT|SCANOUT')
                paint_url=fetch_fixture_origin+'/displaylist-mobile.html'
                enter_address(paint_url)
                until(lambda:serial_marker('NHTTPS|PAGE|url='+paint_url+'|generation=',trace()[gradient_start:]),180,awake=True)
                until(lambda:serial_marker('SITE|IDLE|pending=0',trace()[gradient_start:]),120,awake=True)
                until(lambda:len(re.findall(frame_pattern,trace()))>gradient_frame_count,30,awake=True)
                until(lambda:trace().count('UIINPUT|SCANOUT')>gradient_scanouts,20,awake=True)
                q.send('screendump',{'filename':str(paint_path)})
                raw,header=screenshot_until_visible(paint_path,red_blue_gradient_visible)
                pixels=raw[header.end():]
                # The phone fixture positions #roundedclip explicitly. Other
                # filters produce cyan too, so global color bounds are invalid.
                clip_x0,clip_y0=physical_x(200),physical_y(350)
                clip_x1,clip_y1=physical_x(280),physical_y(398)
                clip_corner=(clip_x0+2,clip_y0+2,clip_x0+5,clip_y0+5)
                clip_center=(clip_x0+(clip_x1-clip_x0)//2-8,clip_y0+(clip_y1-clip_y0)//2-8,clip_x0+(clip_x1-clip_x0)//2+8,clip_y0+(clip_y1-clip_y0)//2+8)
                clipped_corner_pixels=region_count(*clip_corner,lambda r,g,b:r>=245 and g>=245 and b>=245)
                clip_center_pixels=region_count(*clip_center,lambda r,g,b:r<=8 and g>=247 and b>=247)
                assert opacity_pixels>=400,('half-opacity blend was not visible in mobile scanout',opacity_pixels,opacity_box)
                assert transform_pixels>=500 and old_transform_pixels==0,('upstream affine transform did not move the mobile paint',transform_pixels,old_transform_pixels,transform_box,old_transform_box)
                assert clipped_corner_pixels>=4 and clip_center_pixels>=150,('rounded overflow clip pixels missing',clipped_corner_pixels,clip_center_pixels,clip_corner,clip_center)
                checks.append('mobile upstream display-list scanout verifies half-opacity compositing, translated content at the transformed position, and rounded overflow clipping at 1080x2340')
                (out/'mobile-displaylist-parity.json').write_text(json.dumps(dict(passed=True,viewport=[1080,2340],opacity_pixels=opacity_pixels,transform_pixels=transform_pixels,untransformed_green_pixels=old_transform_pixels,rounded_clip_bounds=[clip_x0,clip_y0,clip_x1,clip_y1],rounded_clip_white_corner_pixels=clipped_corner_pixels,rounded_clip_cyan_center_pixels=clip_center_pixels,scanout_sha256=hashlib.sha256(raw).hexdigest()),indent=2)+'\n')
        vis_start=len(trace())
        home();ltap(80,190);until(lambda:ui()[1]==6,60,awake=True)
        until(lambda:serial_marker('WINDOW|SYSTEM-VISIBILITY|hidden|source=mobile-app-switch',trace()[vis_start:]),90,awake=True)
        home();ltap(300,190);until(lambda:ui()[1]==18 and browser()[3]==1,60,awake=True)
        until(lambda:serial_marker('WINDOW|SYSTEM-VISIBILITY|visible|source=mobile-app-switch',trace()[vis_start:]),90,awake=True)
        checks.append('launcher switches across SimpleX, NexaWal, Ladybird, Maps and Settings; Ladybird exercises soft-keyboard form edit/submit, verified public HTTPS, GET/POST forms and hidden/visible transitions')
        if m.get('map_files'):
            open_maps();close_saved()
            if not st()[880]:tap(85,26);until(lambda:st()[880],35,awake=True)
            if st()[961] in (5,6,7):tap(80,264);until(lambda:st()[961]==0,35,awake=True)
            tap(260,258);until(lambda:st()[976]==1,60,awake=True)
            screenshot('files-picker',['Files','Choose one offline region','gibraltar-v1','gibraltar-v2'],awake=True)
            tap(60,138);until(lambda:st()[961]==2,120,awake=True)
            assert st()[980]>=4,('expected forged-grant/enumeration denials',st()[980])
            tap(100,220);until(lambda:st()[961]==5 and st()[13]==0,150,awake=True)
            assert st()[968]==15 and st()[967]==1,st()[964:970]
            if not st()[880]:tap(85,26);until(lambda:st()[880],35,awake=True)
            if st()[961] in (5,6,7):tap(80,264);until(lambda:st()[961]==0,35,awake=True)
            tap(260,258);until(lambda:st()[976]==1,60,awake=True)
            tap(60,138+62);until(lambda:st()[961]==2,120,awake=True)
            tap(100,220);until(lambda:st()[961]==5 and st()[13]==0,150,awake=True)
            assert st()[964]==2 and st()[967]==1,st()[964:970]
            if st()[880]:
                if st()[961] in (5,6,7):tap(80,264);until(lambda:st()[961]==0,35,awake=True)
                tap(85,26);until(lambda:not st()[880],35,awake=True)
            saved();assert st()[851]==1;screenshot('saved-after-files-import',[NAME,'Saved places'],awake=True);close_saved()
            checks.append('Maps imports gibraltar-v1 and updates to gibraltar-v2 through the trusted Files selected-file picker while preserving encrypted saved places')
    def banks():
        with (data/'maps.img').open('rb') as f:f.seek(1024*1024);return f.read(8192)
    def restart():
        nonlocal q,hw_private,merged_private
        try:os.write(q.input,b'{"execute":"quit"}\n')
        except OSError:pass
        q.close();q=None;hw_private=None;merged_private=None
        end=time.monotonic()+40
        while time.monotonic()<end:
            if ctl('status',session['uuid']).stdout.strip()=='stopped':break
            time.sleep(.2)
        else:
            ctl('stop',session['uuid'],'--force')
            end2=time.monotonic()+20
            while time.monotonic()<end2:
                if ctl('status',session['uuid']).stdout.strip()=='stopped':break
                time.sleep(.2)
            else:raise TimeoutError('fixture failed to stop')
        (data/'trace.log').unlink(missing_ok=True)
        start_vm(session['uuid'],session.get('qmp_only',False))
        end=time.monotonic()+30
        while time.monotonic()<end:
            try:connect();break
            except (OSError,RuntimeError):time.sleep(.2)
        else:connect()
        until(lambda:status()[0] and ui()[0])
    fixture_cm=contextlib.nullcontext(None)
    if m.get('ladybird') and (ROOT/'build/ladybird-native-sites/build.json').is_file():
        if m.get('upstream_displaylist_candidate'):
            os.environ['LADYBIRD_SITE_DISPLAYLIST_GRADIENT_CANDIDATE'] = '1'
            os.environ['LADYBIRD_SITE_DISPLAYLIST_CONTEXT_CANDIDATE'] = '1'
        import sys as _sys
        _sys.path.insert(0,str(ROOT/'experiments/ladybird-native-sites'))
        import fixture_server as _fixture_server
        fixture_cm=_fixture_server.serving(ROOT/'build/ladybird-native-sites')
    try:
        with fixture_cm as fixture_cfg:
            fetch_fixture_origin=f"https://10.0.2.2:{fixture_cfg['good_port']}" if fixture_cfg else None
            # The preceding --boot-only pass intentionally stops the fixture
            # VM. Start this exact verified disposable VM here before opening
            # its FIFO endpoints; the previous code waited for a QMP writer
            # without ever restarting the guest.
            if listed_status(session['uuid']) not in ('running','started'):
                prepare_serial_log(data)
                start_vm(session['uuid'], True)
            connect_deadline=time.monotonic()+30
            while time.monotonic()<connect_deadline:
                try:connect();break
                except (OSError,RuntimeError):time.sleep(.2)
            else:connect()
            until(lambda:status()[0] and ui()[0])
            if (a.workers_only or a.resource_queue_only) and (status()[1] or status()[3] or
                    'SWIPEUPTOUNLOCK' in re.sub(r'[^A-Z]', '', ' '.join(row['text'] for row in screen()).upper())):
                # Reuse the already enrolled disposable session.
                if not status()[1]:
                    unlock(touch=False)
            elif os.getenv('NEXATRODE_DISPLAYLIST_ALREADY_UNLOCKED'):
                # Resume a focused renderer diagnostic in the same disposable
                # VM after a previous lifecycle run already unlocked it. This
                # keeps the costly passphrase KDF out of iterative rendering
                # diagnosis and never touches the saved-data VM.
                if not status()[1]:
                    unlock(touch=False)
                assert status()[1], 'disposable guest did not unlock for renderer diagnostic'
            else:
                assert not status()[1];erased();screenshot('initial-setup',['SET PASSPHRASE'])
                assert not any(serial_marker(x,trace()) for x in ('SIMPLEX_GATE|STARTING','AGENT_RUNTIME|SERVICE_READY','SIMPLEX_VAULT|REQ|')),'SimpleX accessed vault before OS unlock'
                lock_word(PASSWORD);screenshot('set-passphrase-typed',[f'{len(PASSWORD)} characters entered']);lock_enter()
                screenshot('confirm-passphrase',['same passphrase again'],timeout=300)
                lock_word(PASSWORD);screenshot('confirm-passphrase-typed',[f'{len(PASSWORD)} characters entered']);lock_enter()
                # Enrollment now returns directly to the passphrase entry view;
                # older lifecycle fixtures expected the former swipe-up lock UI.
                # Verification recomputes the passphrase KDF on the guest CPU and
                # can take substantially longer than ordinary screen transitions.
                # Wait for the actual lock screen instead of timing out on the
                # still-rendered confirmation frame while the submit is running.
                screenshot('enrolled-locked',['DEVICE LOCKED','SWIPE UP TO UNLOCK'],timeout=420);assert not status()[1]
                unlock(wrong=True);unlock(touch=False,already_revealed=True)
            def open_browser():
                home();ltap(300,190)
                until(lambda:ui()[1]==18 and browser()[3]==1,120,awake=True)
            if a.resource_queue_only:
                from resource_queue_check import exercise_resource_queue
                assert fetch_fixture_origin
                open_browser()
                exercise_resource_queue(
                    ROOT/'build/ladybird-native-sites',
                    lambda path:enter_address(fetch_fixture_origin+path),
                    lambda:tap_p(330*3,80*SCALE+18*3),
                    trace,lambda check,seconds:until(check,seconds,awake=True),
                    serial_marker, dialog_keys=key, dialog_close_key="ret",
                    resize_viewport=lambda:tap(245,18),
                )
                result=dict(passed=True,saved_data_used=False,loader_sha256=m['loader_sha256'],
                            scope='HTTPS resource burst, Stop and replacement navigation')
                validation=out/'resource-queue-validation.json'
                validation.write_text(json.dumps(result,indent=2)+'\n')
                session.update(test_passed=True,scope=result['scope'],validation=str(validation))
                (stage/'session.json').write_text(json.dumps(session,indent=2)+'\n')
                return
            if a.workers_only:
                open_browser()
                exercise_dedicated_workers(fetch_fixture_origin)
                print('PASS mobile worker timers, Fetch, concurrent HTTPS, navigation cleanup and slot reuse', flush=True)
                manual_lock()
                restart()
                assert not status()[1] and status()[3]==0
                erased()
                trace_before=len(trace())
                unlock(touch=False)
                open_browser()
                for marker in ('BROWSER_STORAGE|JS-RECOVERED|localStorage',
                               'BROWSER_STORAGE|JS-COOKIE-RECOVERED',
                               'BROWSER_STORAGE|JS-SESSION-EVICTED'):
                    until(lambda:serial_marker(marker,trace()[trace_before:]),120,awake=True)
                exercise_dedicated_workers(fetch_fixture_origin)
                print('PASS mobile worker recovery and encrypted storage after cold locked restart', flush=True)
                result=dict(passed=True,erasures=erasures,saved_data_used=False,
                            loader_sha256=m['loader_sha256'],
                            scope=('classic and module workers, load failures, redirects, worker Fetch and abort recovery, '
                                   'independent timer wakeups and cancellation, concurrent HTTPS, navigation cleanup, '
                                   'lock scrub and encrypted browser storage recovery'))
                validation=out/'worker-storage-validation.json'
                validation.write_text(json.dumps(result,indent=2)+'\n')
                session.update(test_passed=True,scope=result['scope'],validation=str(validation))
                (stage/'session.json').write_text(json.dumps(session,indent=2)+'\n')
                return
            if os.getenv('NEXATRODE_DISPLAYLIST_ONLY'):
                assert fetch_fixture_origin, 'gradient diagnostics require the local HTTPS fixture server'
                home();ltap(300,190);until(lambda:ui()[1]==18 and browser()[3]==1,60,awake=True)
                if os.getenv('NEXATRODE_DISPLAYLIST_WASM_PRELUDE'):
                    # The full mobile regression runs the native WebAssembly
                    # stress page immediately before display-list parity. Keep
                    # that state transition in this short diagnostic so a
                    # gradient failure can be distinguished from late-run
                    # process or allocator pressure without replaying Maps and
                    # the entire app lifecycle.
                    wasm_url=fetch_fixture_origin+'/native-wasm.html'
                    wasm_start=len(trace());enter_address(wasm_url)
                    until(lambda:serial_marker('NHTTPS|PAGE|url='+wasm_url+'|generation=',trace()[wasm_start:]),180,awake=True)
                    wasm_checks=('wasm-global','wasm-validate-valid','wasm-call-export','wasm-imported-function',
                        'wasm-instruction-budget','wasm-memory-growth','wasm-memory-bound',
                        'wasm-aggregate-memory-alloc','wasm-aggregate-memory-grow','wasm-aggregate-memory-limit',
                        'wasm-validate-invalid','wasm-compile-error','wasm-async-compile','wasm-async-instantiate',
                        'wasm-complete','wasm-import-script-start','wasm-import-module-before','wasm-import-module-after',
                        'wasm-import-descriptors','wasm-export-descriptors','wasm-import-memory-created',
                        'wasm-import-global-created','wasm-import-table-created','wasm-import-memory-store-live',
                        'wasm-table-only-import','wasm-memory-only-import','wasm-global-only-import',
                        'wasm-memory-global-imports','wasm-nonfunction-imports',
                        'wasm-nonfunction-export-wrapper-identity','wasm-table-export-wrapper-identity',
                        'wasm-nonfunction-shared-state','wasm-nonfunction-import-type-error')
                    for name in wasm_checks:
                        until(lambda marker=name:serial_marker('NHTTPS|CHECK|'+marker+'|ok=1',trace()[wasm_start:]),180,awake=True)
                    until(lambda:serial_marker('SITE|IDLE|pending=0',trace()[wasm_start:]),60,awake=True)
                # Reproduce the full test's immediate display-list navigation
                # predecessor. The gradient-only path passes from a fresh page,
                # while the unified regression has reported that the gradient
                # disappears after another rendered page.
                context_url=fetch_fixture_origin+'/displaylist-context.html'
                context_start=len(trace());enter_address(context_url)
                until(lambda:serial_marker('NHTTPS|PAGE|url='+context_url+'|generation=',trace()[context_start:]),180,awake=True)
                until(lambda:serial_marker('SITE|IDLE|pending=0',trace()[context_start:]),120,awake=True)
                context_frames=len(re.findall(r'PAINT\|MOBILE-FRAME\|phase=\d+\|revision=\d+\|',trace()))
                until(lambda:len(re.findall(r'PAINT\|MOBILE-FRAME\|phase=\d+\|revision=\d+\|',trace()))>context_frames,30,awake=True)
                context_path=data/'mobile-gradient-context-predecessor.ppm'
                q.send('screendump',{'filename':str(context_path)})
                time.sleep(.2)
                before=len(trace());frame_pattern=r'PAINT\|MOBILE-FRAME\|phase=\d+\|revision=\d+\|'
                frame_count=len(re.findall(frame_pattern,trace()))
                url=fetch_fixture_origin+'/displaylist-gradient.html';enter_address(url)
                until(lambda:serial_marker('NHTTPS|PAGE|url='+url+'|generation=',trace()[before:]),180,awake=True)
                until(lambda:serial_marker('SITE|IDLE|pending=0',trace()[before:]),120,awake=True)
                until(lambda:serial_marker('NHTTPS|CHECK|displaylist-gradient-computed|ok=',trace()[before:]),120,awake=True)
                css_gradient=next(line for line in trace()[before:].splitlines() if 'NHTTPS|CHECK|displaylist-gradient-computed|' in line)
                assert '|ok=1' in css_gradient,('upstream computed gradient missing',css_gradient)
                until(lambda:len(re.findall(frame_pattern,trace()))>frame_count,30,awake=True)
                time.sleep(.2);path=data/'mobile-gradient-diagnostic.ppm'
                q.send('screendump',{'filename':str(path)});raw=path.read_bytes()
                header=re.match(rb'P6\s+(\d+)\s+(\d+)\s+255\s',raw)
                assert header and tuple(map(int,header.groups()))==(1080,2340)
                pixels=raw[header.end():];red=blue=0
                for py in range(530,710):
                    for px in range(0,735):
                        off=(py*1080+px)*3;r,g,b=pixels[off:off+3]
                        red+=r>=220 and g<=40 and b<=40
                        blue+=b>=220 and r<=40 and g<=40
                lines=[line for line in trace()[before:].splitlines() if any(token in line for token in ('PAINT|LINEAR-','LADYBIRD|DISPLAY-LIST-LINEAR|','NHTTPS|CHECK|displaylist-gradient-computed|'))]
                (out/'mobile-gradient-diagnostic.ppm').write_bytes(raw)
                result=dict(passed=blue>0,url=url,red_pixels=red,blue_pixels=blue,linear_diagnostics=lines,saved_data_used=False,pixel_wifi_touched=False)
                (out/'displaylist-gradient-diagnostic.json').write_text(json.dumps(result,indent=2)+'\n')
                assert blue>0, ('mobile gradient blue stop absent',result)
                print('PASS mobile upstream display-list gradient scanout',json.dumps(result),flush=True)
                return
            if os.getenv('NEXATRODE_BROWSER_ONLY'):
                # Isolate the OS-unlocked Ladybird/mobile-shell path from the
                # Maps persistence flow. This is useful when a Maps session
                # fixture fails before it reaches the browser, while retaining
                # the same disposable OS lock, wallet and SimpleX services.
                if os.getenv('NEXATRODE_FETCH_API_ONLY'):
                    import sys as _sys
                    _sys.path.insert(0,str(ROOT/'tests'))
                    from mobile_browser_utm import exercise_input
                    from mobile_ladybird_input import exercise
                    old_fetch_selector=os.environ.get('LADYBIRD_MOBILE_FETCH_API_ONLY')
                    os.environ['LADYBIRD_MOBILE_FETCH_API_ONLY']='1'
                    try:
                        exercise_input(m,exercise,q,data,out,fetch_fixture_origin=fetch_fixture_origin)
                    finally:
                        if old_fetch_selector is None:os.environ.pop('LADYBIRD_MOBILE_FETCH_API_ONLY',None)
                        else:os.environ['LADYBIRD_MOBILE_FETCH_API_ONLY']=old_fetch_selector
                    focused_checks=json.loads((out/'validation.json').read_text())['checks']
                    result=dict(passed=True,checks=['OS enrollment and wrong/correct passphrase unlock',*focused_checks],saved_data_used=False,pixel_wifi_touched=False,loader_sha256=m['loader_sha256'],scope='disposable mobile Ladybird Fetch/CORS after OS unlock; Maps persistence skipped')
                else:
                    exercise_unified_apps(fetch_fixture_origin)
                    result=dict(passed=True,checks=['OS enrollment and wrong/correct passphrase unlock','Ladybird local and HTTPS forms, keyboard focus, and app switching'],saved_data_used=False,pixel_wifi_touched=False,loader_sha256=m['loader_sha256'],scope='disposable mobile Ladybird and phone shell after OS unlock; Maps persistence skipped')
                (out/'ladybird-only-validation.json').write_text(json.dumps(result,indent=2)+'\n')
                session.update(test_passed=True,scope=result['scope'],validation=str(out/'ladybird-only-validation.json'))
                (stage/'session.json').write_text(json.dumps(session,indent=2)+'\n')
                print('PASS mobile Ladybird OS-unlock browser path',session['uuid'],flush=True)
                return
            open_maps()
            tap(169,35);until(lambda:st()[705] and st()[706],35,awake=True);word('gibraltar')
            until(lambda:st()[707]>0,35,awake=True);tap_p(80*SCALE,2340-248*SCALE);until(lambda:not st()[706] and st()[9]>600,35,awake=True)
            tap(80,168);until(lambda:not st()[705] and st()[513],35,awake=True);tap(305,st()[9]-74)
            until(lambda:st()[849]==1 and st()[850] and st()[851]==1 and not st()[852],35,awake=True);assert st()[857]==1
            tap(270,148);until(lambda:st()[849]==6,35,awake=True);word(NAME);key('ret');until(lambda:st()[849]==1 and not st()[852],35,awake=True)
            screenshot('saved-private-place',[NAME,'Saved places'],awake=True);b=banks()
            assert b[:8]==b'NXMPS004' and b[4096:4104]==b'NXMPS004',('expected both OS-session-key ciphertext banks',b[:8],b[4096:4104])
            assert struct.unpack_from('<Q',b,8)[0]>0 and struct.unpack_from('<Q',b,4104)[0]>0
            assert NAME.encode() not in b
            checks.append('OS enrollment and wrong/correct unlock; saved places opens without a second passphrase; save/rename produces v2 ciphertext')
            if m.get('ladybird'):
                exercise_unified_apps(fetch_fixture_origin)
                if m.get('ladybird_workers'):
                    home();ltap(300,190)
                    until(lambda:ui()[1]==18 and browser()[3]==1,120,awake=True)
                    exercise_dedicated_workers(fetch_fixture_origin)
                    checks.append('Ladybird loads a dedicated worker over HTTPS, exchanges messages and reuses its slot')
                if m.get('encrypted_browser_storage'):
                    checks.append('browser storage is initialized only after OS unlock; localStorage and persistent cookies are saved, with session cookies kept in memory')
            manual_lock();reopen(touch=True);checks.append('manual OS lock wipes Maps/store/Files/Ladybird pages and derived keys; touch passphrase unlock recovers private state')
            # Stay on the actual saved-place screen with no synthetic activity.
            old=status()[2];until(lambda:not status()[1] and status()[2]>old,100,awake=False);erased();screenshot('idle-lock',['swipe']);reopen(touch=False)
            checks.append('real idle timeout uses the same process erasure and automatic recovery')
            # Exercise public region I/O and pointer state before locking again.
            close_saved();tap(271,35);until(lambda:st()[8]>0,35,awake=True)
            pointer_before=st()[5:8];pos(180,900,True)
            for x,y in ((240,960),(330,1040),(420,1120)):pos(x,y);time.sleep(.08)
            pos(420,1120,False);until(lambda:st()[5:8]!=pointer_before,35,awake=True);tap(325,35);until(lambda:st()[8]==0,35,awake=True)
            tap(85,26);tap(85,140);manual_lock();reopen(touch=False);checks.append('native pan/zoom/Fit and region-load restart recover after repeated OS locks')
            manual_lock();restart();assert not status()[1] and status()[3]==0;erased();screenshot('cold-boot-locked',['swipe'])
            reopen(touch=False,worker_fixture_origin=fetch_fixture_origin if m.get('ladybird_workers') else None)
            checks.append('cold restart starts managed apps stopped, then the OS passphrase restores authenticated saved places, imported maps and browser storage')
            manual_lock();disk=(data/'maps.img').read_bytes();root=(data/'blank.img').read_bytes();tr=trace()
            secrets=(NAME,PASSWORD,'browser-vault-persisted','other-origin-value')
            assert all(v.encode() not in disk+root for v in secrets);assert all(v not in tr for v in (NAME,PASSWORD))
            scope='SimpleX UI, AgentStore agent and media/transcript workers, Maps/store, Files, Ladybird renderer and HTTPS worker writable pages, stacks, queues and vault transfer pages are scrubbed at OS lock; the main Slint UI and external network-service state are outside RAM erasure scope'
            result=dict(passed=True,checks=checks,erasures=erasures,saved_data_used=False,pixel_wifi_touched=False,loader_sha256=m['loader_sha256'],scope=scope)
            (out/'validation.json').write_text(json.dumps(result,indent=2)+'\n');session.update(test_passed=True,maps_os_unlock_passed=True,validation=str(out/'validation.json'));(stage/'session.json').write_text(json.dumps(session,indent=2)+'\n')
            print('PASS mobile Maps OS lock and recovery',session['uuid'],flush=True)
    finally:
        if q:q.close()
if __name__=='__main__':main()
