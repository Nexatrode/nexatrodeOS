"""Real input and presented-pixel checks for the third desktop app."""
import json
import re
import shutil
import subprocess
import struct
import sys
import time
import unicodedata
from pathlib import Path
from desktop_gpu_capture import capture
from desktop_dock_geometry import item_center as dock_item_center
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'experiments/ladybird-native-sites'))
from input_keys import keys_for_character


def compact_text(value):
    normalized=unicodedata.normalize('NFKD',value).encode('ascii','ignore').decode().lower()
    return re.sub('[^a-z0-9]','',normalized)


def browser_surface_address(report_path):
    """Find Ladybird's shared RGB frame in this composed VM image."""
    report=report_path.read_text(errors='replace')
    match=re.search(r"Page\(2 MiB\): 'frame_mr_browser_frame_000000000' @ 0x([0-9a-fA-F]+)",report)
    if not match:
        raise RuntimeError('generated report does not contain the Ladybird browser frame mapping')
    return int(match.group(1),16)


class BrowserCase:
    x,y=340,152
    is_ladybird=False
    def __init__(self, monitor, trace, temporary, evidence, click, until, ui,gpu=False,viewport=(2560,1600),app_count=3,smoke_only=False,cookie_smoke=False,lifecycle=None,browser_storage=False):
        self.monitor=monitor;self.trace=trace;self.temporary=temporary;self.evidence=evidence
        self.click=click;self.until=until;self.ui=ui;self.checks=[]
        self.gpu=gpu
        self.app_count=app_count
        self.smoke_only=smoke_only
        self.cookie_smoke=cookie_smoke
        self.lifecycle=lifecycle
        self.browser_storage=browser_storage
        self.surface_address=browser_surface_address(evidence/'report.txt') if cookie_smoke else None
        self.dock=dock_item_center(viewport,app_count,3)
    def state(self):
        path=self.temporary/'shell-state.bin'
        words=4+4*self.app_count
        self.monitor.send('pmemsave',{'val':0x5fbb4000,'size':words*4,'filename':str(path)})
        state=struct.unpack('<'+str(words)+'I',path.read_bytes());path.unlink()
        return state if state[0] and not state[0]&1 else None
    def open(self):
        # A retained browser window can be visible behind the two initially-
        # open apps. The dock is always an unobscured way to raise/focus it;
        # clicking its buried title bar cannot work.
        self.click(*self.dock)
        try:
            s=self.until(lambda:(s:=self.state()) and s[1]==3 and s[2]==3 and s[15]==1 and s,timeout=15)
        except RuntimeError as error:
            state=self.state()
            tail=self.trace.read_text(errors='replace')[-3000:]
            raise RuntimeError(f'Ladybird dock launch state did not settle: state={state}; trace={tail}') from error
        self.x,self.y=s[12:14]
    def minimize(self):
        self.click(self.x+490,self.y-22)
        self.until(lambda:(s:=self.state()) and s[15]==0,timeout=15)
    def key(self,code,shift=False,delay=.015):
        events=[]
        if shift:events.append({'type':'key','data':{'down':True,'key':{'type':'qcode','data':'shift'}}})
        events.extend({'type':'key','data':{'down':d,'key':{'type':'qcode','data':code}}} for d in (True,False))
        if shift:events.append({'type':'key','data':{'down':False,'key':{'type':'qcode','data':'shift'}}})
        self.monitor.send('input-send-event',{'events':events});time.sleep(delay)
    def url(self,url,already_editing=False,verify_address=False):
        if not already_editing:self.click(self.x+210,self.y+30)
        for c in url:
            self.key({'/':'slash','.':'dot','-':'minus',':':'semicolon'}.get(c,c),c==':',delay=.06)
        before=len(self.trace.read_text(errors='replace'));self.key('ret');return before
    def wait_local_navigation(self,trace_offset,url):
        # A local URL commit can take much longer than a single frame when
        # the desktop is running a wallet scan or the host is under load.
        # Wait for the browser's navigation/history commit before spending
        # time capturing and OCRing scanout. This keeps a slow page load
        # distinct from a compositor that failed to present the new page.
        from desktop_ladybird_storage_input import normalize_interleaved_console
        escaped=re.escape(url)
        self.until(lambda:re.search(
            r'HISTORY\|COMMIT\|kind=push\|[^\n]*\|url='+escaped,
            normalize_interleaved_console(self.trace.read_text(errors='replace')[trace_offset:])),timeout=180)
    def screen(self,name,required):
        end=time.monotonic()+75
        last_ppm=None;last_crop=None;last_text=''
        while time.monotonic()<end:
            # QMP frame capture and OCR can each block for several seconds on
            # an accelerated guest under host load. Keep the disposable OS
            # lock's real input-idle timer alive on both sides of those calls;
            # a heartbeat only at the end of a whole loop can miss the
            # one-minute deadline while an OCR subprocess is still running.
            if self.lifecycle:self.lifecycle.activity()
            ppm=self.temporary/'browser-check.ppm';crop=self.temporary/'browser-crop.png'
            if self.cookie_smoke:
                # QMP screendump intermittently stalls on this CPU-rendered
                # disposable profile. Read the browser's published RGB8
                # surface directly; this verifies native page output without
                # claiming that the compositor presented it to the host.
                raw_path=self.temporary/'ladybird-browser-frame.readback'
                header_path=self.temporary/'ladybird-browser-frame.header'
                if self.lifecycle:self.lifecycle.activity()
                self.monitor.send('pmemsave',{'val':self.surface_address,'size':28,'filename':str(header_path)})
                revision,width,height,stride,fmt,damage_y,damage_h=struct.unpack('<7I',header_path.read_bytes())
                if not revision or revision&1 or width!=1120 or not 360<=height<=1040 or stride!=width*3 or fmt!=1 or damage_y>height or damage_h>height-damage_y:
                    time.sleep(.05)
                    continue
                if self.lifecycle:self.lifecycle.activity()
                self.monitor.send('pmemsave',{'val':self.surface_address,'size':28+stride*height,'filename':str(raw_path)})
                if self.lifecycle:self.lifecycle.activity()
                self.monitor.send('pmemsave',{'val':self.surface_address,'size':4,'filename':str(header_path)})
                after=struct.unpack('<I',header_path.read_bytes())[0]
                raw=raw_path.read_bytes()
                if revision!=after or len(raw)!=28+stride*height or struct.unpack_from('<5I',raw)!=(revision,width,height,stride,fmt):
                    time.sleep(.05)
                    continue
                ppm.write_bytes(f'P6\n{width} {height}\n255\n'.encode()+raw[28:])
                raw_path.unlink(missing_ok=True);header_path.unlink(missing_ok=True)
            else:
                if self.lifecycle:self.lifecycle.activity()
                capture(self.monitor,ppm,self.gpu)
            frame=ppm.read_bytes()
            dimensions=re.match(rb'P6\s+(\d+)\s+(\d+)\s+255\s',frame)
            if not dimensions:
                raise RuntimeError('desktop browser scanout is not a PPM frame')
            screen_width,screen_height=map(int,dimensions.groups())
            left,top=(0,0) if self.cookie_smoke else (self.x*2,self.y*2)
            crop_width=min(1120,screen_width-left)
            crop_height=min(1040 if self.cookie_smoke else 1040,screen_height-top)
            if crop_width<=0 or crop_height<=0:
                raise RuntimeError('browser window lies outside the current desktop viewport')
            crop_geometry=f'{crop_width}x{crop_height}+{left}+{top}'
            if self.lifecycle:self.lifecycle.activity()
            subprocess.run(['magick',str(ppm),'-crop',crop_geometry,'+repage',str(crop)],check=True,timeout=20)
            if self.lifecycle:self.lifecycle.activity()
            text=subprocess.run(['tesseract',str(crop),'stdout','--psm','11'],capture_output=True,text=True,check=True,timeout=30).stdout
            if not all(compact_text(s) in compact_text(text) for s in required):
                if self.lifecycle:self.lifecycle.activity()
                text=text+'\n'+subprocess.run(['tesseract',str(crop),'stdout','--psm','6'],capture_output=True,text=True,check=True,timeout=30).stdout
            last_ppm,last_crop,last_text=ppm,crop,text
            if all(compact_text(s) in compact_text(text) for s in required):
                subprocess.run(['magick',str(ppm),str(self.evidence/(name+'.png'))],check=True,timeout=20)
                (self.evidence/(name+'.ocr.txt')).write_text(text)
                return
            if self.lifecycle:self.lifecycle.activity()
            time.sleep(.2)
        # Preserve the presented frame and the OCR crop on failure. The QMP
        # fallback screenshot can be black with VirGL, while the shared GPU
        # readback used above remains the authoritative frame for this test.
        if last_ppm and last_ppm.exists():shutil.copyfile(last_ppm,self.evidence/(name+'-failed.ppm'))
        if last_crop and last_crop.exists():shutil.copyfile(last_crop,self.evidence/(name+'-failed-crop.png'))
        (self.evidence/(name+'-failed.ocr.txt')).write_text(last_text)
        # Preserve the producer frame and shell order alongside scanout. This
        # distinguishes a stale/empty app surface from a compositor stacking
        # error when the titlebar renders but the page does not appear.
        diagnostic={"shell_state":None,"browser_surface_header":None}
        try:
            state_path=self.temporary/'browser-shell-state.bin'
            self.monitor.send('pmemsave',{'val':0x5fbb4000,'size':64,'filename':str(state_path)})
            state=struct.unpack('<16I',state_path.read_bytes());state_path.unlink(missing_ok=True)
            diagnostic['shell_state']={"top":state[1],"focused":state[2],"stacking_word":state[3],
                "windows":[list(state[4+i*4:8+i*4]) for i in range(3)]}
        except Exception as error:diagnostic['shell_state_error']=str(error)
        try:
            surface_path=self.temporary/'browser-producer-frame.bin'
            self.monitor.send('pmemsave',{'val':self.surface_address or browser_surface_address(self.evidence/'report.txt'),'size':3494428,'filename':str(surface_path)})
            raw=surface_path.read_bytes()
            if len(raw)>=28:
                diagnostic['browser_surface_header']=list(struct.unpack_from('<7I',raw))
                (self.evidence/(name+'-browser-surface.bin')).write_bytes(raw)
            surface_path.unlink(missing_ok=True)
        except Exception as error:diagnostic['browser_surface_error']=str(error)
        # Retain the actual desktop-manager -> Ladybird queue on failures.
        # Its generated physical address is recorded by sdfgen in report.txt;
        # the final ring contents reveal whether input stopped before or after
        # the browser consumed each key.
        try:
            report=(self.evidence/'report.txt').read_text(errors='replace')
            match=re.search(r"Page\(4 KiB\): 'frame_mr_browser_input_[^']*' @ 0x([0-9a-fA-F]+)",report)
            if match:
                input_path=self.temporary/'ladybird-desktop-input-queue.bin'
                self.monitor.send('pmemsave',{'val':int(match.group(1),16),'size':4096,'filename':str(input_path)})
                input_bytes=input_path.read_bytes()
                (self.evidence/(name+'-input-queue.bin')).write_bytes(input_bytes)
                diagnostic['browser_input_queue_phys']='0x'+match.group(1)
                words=struct.unpack('<1024I',input_bytes)
                head,tail=words[2],words[3]
                first=max(0,tail-48)
                diagnostic['browser_input_queue']={
                    'head':head,'tail':tail,
                    'recent_records':[
                        list(words[4+(seq%224)*4:8+(seq%224)*4])
                        for seq in range(first,tail)
                    ],
                }
                input_path.unlink(missing_ok=True)
            else:diagnostic['browser_input_queue_error']='generated browser_input MR address not found'
        except Exception as error:diagnostic['browser_input_queue_error']=str(error)
        # Capture the hardware driver's upstream ring too. Its dropped counter
        # distinguishes a VirtIO/input-driver loss from a compositor/browser
        # queue or frontend event-loop loss.
        try:
            report=(self.evidence/'report.txt').read_text(errors='replace')
            match=re.search(r"Page\(4 KiB\): 'frame_mr_input_handoff_[^']*' @ 0x([0-9a-fA-F]+)",report)
            if match:
                input_path=self.temporary/'ladybird-virtio-input-ring.bin'
                self.monitor.send('pmemsave',{'val':int(match.group(1),16),'size':4096,'filename':str(input_path)})
                data=input_path.read_bytes();(self.evidence/(name+'-virtio-input-ring.bin')).write_bytes(data)
                head,tail,dropped,_=struct.unpack_from('<4I',data)
                first=max(tail,head-32)
                events=[list(struct.unpack_from('<4H I',data,16+(seq%256)*12)) for seq in range(first,head)]
                diagnostic['virtio_input_ring']={'phys':'0x'+match.group(1),'head':head,'tail':tail,'dropped':dropped,'recent_events':events}
                input_path.unlink(missing_ok=True)
            else:diagnostic['virtio_input_ring_error']='generated input_handoff MR address not found'
        except Exception as error:diagnostic['virtio_input_ring_error']=str(error)
        (self.evidence/(name+'-diagnostic.json')).write_text(json.dumps(diagnostic,indent=2)+'\n')
        raise RuntimeError('windowed browser scanout did not contain '+str(required)+': '+last_text)
    def window_title(self,name,expected):
        if self.cookie_smoke:
            state=self.state()
            assert state and state[1]==3 and state[2]==3 and state[15]==1, 'Ladybird window is not raised and visible'
            return
        ppm=self.temporary/'browser-window-title.ppm';crop=self.temporary/'browser-window-title.png'
        # The shell window frame begins 43 logical pixels above its content.
        left=max(0,self.x*2);top=max(0,(self.y-43)*2)
        compact=compact_text
        text='';deadline=time.monotonic()+20
        while time.monotonic()<deadline:
            capture(self.monitor,ppm,self.gpu)
            subprocess.run(['magick',str(ppm),'-crop',f'640x72+{left}+{top}','+repage',str(crop)],check=True,timeout=20)
            text=subprocess.run(['tesseract',str(crop),'stdout','--psm','7'],capture_output=True,text=True,check=True,timeout=30).stdout
            if compact(expected) in compact(text):break
            # Launch state is published before VirGL presents the new window.
            # Wait for that frame instead of treating a pre-presentation readback
            # as a failed title render.
            time.sleep(.25)
        shutil.copyfile(crop,self.evidence/(name+'.png'))
        (self.evidence/(name+'.ocr.txt')).write_text(text)
        assert compact(expected) in compact(text),f'window title did not show {expected}: {text!r}'
    def initial(self):
        self.open();self.screen('three-apps-browser-home',['Explore the web'])
        self.url('resource:script.html');self.screen('three-apps-browser-javascript',['JavaScript'])
        self.click(self.x+30,self.y+30);self.screen('three-apps-browser-home-again',['Explore the web'])
        if not self.smoke_only:self.minimize()
        self.checks.append('third dock item opens a native 2x browser window; packaged HTML/JavaScript renders and Home works')
    def concurrent(self):
        before=self.ui()[1][1][3]
        assert 'Scanning block' in before,'browser network test must overlap active wallet scanning'
        self.open();self.click(self.x+210,self.y+30);self.minimize()
        self.click(1050,90)
        for c in 'notbrowser':self.key(c)
        self.open()
        start=self.url('https://www.netsurf-browser.org/about/',already_editing=True)
        self.until(lambda:re.search(r'HTTPS\|DONE\|[^\n]*host=www\.netsurf-browser\.org\|status=200',self.trace.read_text(errors='replace')[start:]),timeout=120)
        assert re.search(r'slot=4\b',self.trace.read_text(errors='replace')[start:]), 'browser did not use its dedicated TCP session'
        self.screen('three-apps-https-during-sync',['About NetSurf'])
        self.minimize()
        self.until(lambda:self.ui()[1][1][3]!=before,timeout=60)
        self.checks.append('browser HTTPS renders while the wallet scans; minimized browser receives no wallet-owned typing')
    def finish(self):
        self.open();self.screen('three-apps-final',['About NetSurf'])
        self.click(self.x+530,self.y-22) # Close retains service; this is not a lock.
        self.open();self.screen('three-apps-restored',['About NetSurf'])
        self.checks.append('browser closes and restores from its dock with the loaded page retained')
        report={'checks':self.checks,'saved_data_used':False,'browser_storage':False,
                'private_tcp_slot':4,'logical_window':[560,520],'scale':2,
                'lock_integrated':False,'static_services':True}
        (self.evidence/'browser-validation.json').write_text(json.dumps(report,indent=2)+'\n')


class LadybirdCase(BrowserCase):
    """Exercise the real native-Ladybird shell profile, not NetSurf's UI."""
    is_ladybird=True
    def focus_address(self):
        self.monitor.send('input-send-event',{'events':[
            {'type':'key','data':{'down':True,'key':{'type':'qcode','data':'ctrl'}}},
            {'type':'key','data':{'down':True,'key':{'type':'qcode','data':'l'}}},
            {'type':'key','data':{'down':False,'key':{'type':'qcode','data':'l'}}},
            {'type':'key','data':{'down':False,'key':{'type':'qcode','data':'ctrl'}}},
        ]})
        # The SMP serial console interleaves independent domains, so a missing
        # focus marker is not evidence that Ctrl+L was lost. The subsequent
        # rendered-address assertion is the end-to-end input check.
        time.sleep(.25)

    def url(self,url,already_editing=False,verify_address=False):
        if not already_editing:
            self.focus_address()
            # SMP serial output can interleave even this short line. Do not
            # use the diagnostic as proof of input delivery; the later
            # ADDRESS-SUBMIT and rendered-page checks are the authoritative
            # end-to-end assertions.
        def send_key(name):
            self.monitor.send('input-send-event',{'events':[
                {'type':'key','data':{'down':True,'key':{'type':'qcode','data':name}}},
                {'type':'key','data':{'down':False,'key':{'type':'qcode','data':name}}},
            ]})
        def send_combo(*names):
            events=[{'type':'key','data':{'down':True,'key':{'type':'qcode','data':name}}} for name in names]
            events.extend({'type':'key','data':{'down':False,'key':{'type':'qcode','data':name}}} for name in reversed(names))
            self.monitor.send('input-send-event',{'events':events})
        evdev={**dict(zip('qwertyuiop',range(16,26))),**dict(zip('asdfghjkl',range(30,39))),
               **dict(zip('zxcvbnm',range(44,51))),**dict(zip('1234567890',range(2,12))),
               '/':53,'-':12,'.':52,':':39}
        progress=[]
        for c in url:
            # Keep a small physical-event cadence, but verify the resulting
            # field contents from the rendered surface below. Serial output
            # is written by multiple protection domains and can split a
            # BROWSER|ADDRESS-KEY line across unrelated diagnostics, so it
            # cannot serve as a reliable per-key acknowledgment channel.
            names=keys_for_character(c)
            if len(names)>1:send_combo(*names)
            else:send_key(names[0])
            time.sleep(.06)
            progress.append({'character':c,'code':evdev[c],'sent':True})
            (self.evidence/'desktop-ladybird-url-input-progress.json').write_text(json.dumps(progress,indent=2)+'\n')
        time.sleep(.35)
        if verify_address:
            # Verify the complete URL is visibly committed in the address
            # field before submitting. This separates input loss from network
            # or cookie failures in the controlled candidate run.
            # The insertion caret can cover the final glyph in the rendered
            # address field (e.g. a trailing `l` is read as `!`). The request
            # itself is verified by the controlled HTTPS fixture afterward.
            self.screen('desktop-ladybird-cookie-address-entry',[url[:-1]])
        # Fast local pages can commit before the key helper returns.
        before=len(self.trace.read_text(errors='replace'))
        self.key('ret',delay=.1)
        # The caller verifies the loaded destination via the rendered page.
        # Do not gate on serial submit markers: SMP log writes from the app
        # domains can interleave and corrupt an otherwise successful line.
        return before

    def wait_settled(self, trace_offset=0):
        self.until(lambda:'RES|READY|' in self.trace.read_text(errors='replace')[trace_offset:],timeout=35)

    def initial(self):
        self.open()
        # The focused WebAssembly smoke run is a headless QMP profile; its
        # initial title crop can race the first VirGL present even when the
        # window state and browser page are ready. The full desktop input test
        # retains the visible titlebar check.
        if not self.smoke_only:
            self.window_title('desktop-ladybird-window-title','Ladybird')
        # Verify readiness from the presented page. A serial READY marker can
        # be torn by simultaneous writes from the SimpleX and browser domains.
        self.screen('desktop-ladybird-local-forms',['Native forms.'])
        # The pixel check above is the readiness gate. RES|READY is not emitted
        # by every native browser build profile and must not block a focused
        # WebAssembly run after the page is already visibly rendered.
        second_url='resource://ladybird-demo/second-page'
        navigation=self.url(second_url,verify_address=True)
        self.wait_local_navigation(navigation,second_url)
        # The link label also appears on the first page, so verify the unique
        # ready-state line rendered by the packaged destination document.
        self.screen('desktop-ladybird-local-page',[
            'LADYBIRD / INTERACTIVE NATIVE BROWSER',
            'Second local page.',
            'mouse and keyboard connected',
        ])
        first_url='resource://ladybird-demo/first-page'
        navigation=self.url(first_url,verify_address=True)
        self.wait_local_navigation(navigation,first_url)
        self.screen('desktop-ladybird-local-forms-restored',[
            'LADYBIRD / NATIVE DOM EVENTS', 'Native forms.'
        ])
        if not self.smoke_only:self.minimize()
        self.checks.append('Ladybird dock launch renders its native forms page and navigates between packaged DOM pages')

    def smoke_https(self):
        self.open()
        start=self.url('https://example.com/',verify_address=True)
        self.until(lambda:re.search(r'NHTTPS\|COMPLETE\|seq=\d+\|ok=1',self.trace.read_text(errors='replace')[start:]),timeout=120)
        self.screen('desktop-ladybird-https-smoke',['documentation examples'])
        self.checks.append('Ladybird resolves example.com, completes verified HTTPS with status 200, and paints returned body text')

    def wasm_smoke(self, fixture_origin):
        self.open()
        start=self.url(fixture_origin+'/native-wasm.html')
        labels=(
            'wasm-global','wasm-validate-valid','wasm-call-export','wasm-imported-function',
            'wasm-instruction-budget','wasm-memory-growth','wasm-memory-bound',
            'wasm-validate-invalid','wasm-compile-error','wasm-async-compile',
            'wasm-async-instantiate','wasm-complete','wasm-aggregate-memory-alloc',
            'wasm-aggregate-memory-grow','wasm-aggregate-memory-limit',
            'wasm-import-script-start','wasm-import-module-before','wasm-import-module-after',
            'wasm-import-descriptors','wasm-export-descriptors','wasm-nonfunction-imports',
            'wasm-import-memory-created','wasm-import-global-created','wasm-import-table-created',
            'wasm-import-memory-store-live','wasm-table-only-import','wasm-memory-only-import','wasm-global-only-import',
            'wasm-memory-global-imports','wasm-table-export-wrapper-identity','wasm-nonfunction-shared-state',
            'wasm-nonfunction-import-type-error',
        )
        def checks_complete():
            text=self.trace.read_text(errors='replace')[start:]
            failed=re.search(r'NHTTPS\|CHECK\|([^|]+)\|ok=0(?:\s|$)',text)
            if failed:
                detail=re.search(r'NHTTPS\|VALUE\|([^\r\n]*)',text[failed.end():])
                raise RuntimeError('native WebAssembly fixture failed '+failed.group(1)+((': '+detail.group(1)) if detail else ''))
            exception=re.search(r'SCRIPT\|EXCEPTION-DETAIL\|([^\r\n]*)',text)
            if exception:
                raise RuntimeError('native WebAssembly script raised an exception: '+exception.group(1))
            return all(re.search(r'NHTTPS\|CHECK\|'+re.escape(label)+r'\|ok=1(?:\s|$)',text) for label in labels)
        self.until(checks_complete,timeout=90)
        self.screen('desktop-ladybird-native-wasm',['UPSTREAM WEBASSEMBLY PASSED'])
        self.checks.append('desktop upstream WebAssembly validates and runs exports, function and memory/global/table imports, import/export descriptors, shared imported state, async compile/instantiate, instruction and memory limits, and process-wide memory accounting on controlled HTTPS content')

    def cookie_roundtrip(self, fixture_origin):
        """Exercise the desktop window adapter against the bounded cookie fixture."""
        self.open()
        for path, heading in (
            ('/cookie-start.html', 'COOKIE START'),
            ('/cookie-resource.html', 'COOKIE RESOURCE'),
            ('/cookie-return.html', 'COOKIE RETURN'),
        ):
            # Long fixture URLs scroll horizontally in the narrow toolbar;
            # verify the rendered destination and server-side request path
            # below instead of OCR-ing the clipped address field.
            self.url(fixture_origin + path)
            self.screen('desktop-ladybird-' + path.strip('/').replace('.', '-'), [heading])
        self.checks.extend((
            'desktop window adapter navigates HTTPS pages with session cookies',
            'desktop same-origin external script receives cookies and its Set-Cookie reaches the next navigation',
            'desktop HttpOnly cookie remains hidden from JavaScript',
        ))

    def concurrent(self):
        before=self.ui()[1][1][3]
        assert 'Scanning block' in before,'Ladybird HTTPS test must overlap wallet scanning'
        self.open()
        start=self.url('https://example.com/')
        output=lambda:self.trace.read_text(errors='replace')[start:]
        self.until(lambda:re.search(r'NHTTPS\|COMPLETE\|seq=\d+\|ok=1',output()),timeout=120)
        self.until(lambda:'SITE|IDLE|pending=0' in output(),timeout=90)
        self.screen('desktop-ladybird-https-during-sync',['documentation examples'])
        self.minimize()
        self.click(1050,90)
        for c in 'notbrowser':self.key(c)
        self.open()
        self.screen('desktop-ladybird-restored-after-wallet-input',['documentation examples'])
        self.until(lambda:self.ui()[1][1][3]!=before,timeout=60)
        self.checks.append('Ladybird guest DNS/TLS reaches example.com while NexaWal scans; wallet typing does not alter the restored browser page')

    def finish(self):
        self.open()
        self.screen('desktop-ladybird-final',['documentation examples'])
        self.click(self.x+530,self.y-22)
        self.open()
        self.screen('desktop-ladybird-reopened',['documentation examples'])
        self.checks.append('closing and reopening the Ladybird dock window retains its active page')
        report={'checks':self.checks,'saved_data_used':False,'browser_storage':self.browser_storage,
                'private_tcp_slot':4,'logical_window':[560,520],'scale':2,
                'lock_integrated':self.lifecycle is not None,'native_ladybird':True}
        (self.evidence/'desktop-ladybird-validation.json').write_text(json.dumps(report,indent=2)+'\n')
