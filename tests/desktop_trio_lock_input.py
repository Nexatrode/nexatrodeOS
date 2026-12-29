"""Disposable three-app lock lifecycle over actual QMP input and a real relay.

This consumes only the canonical --locked fixture verified by tools/desktop.py.
The passphrase belongs to this generated test disk, never to an installed user.
"""
import json
import re
import shutil
import struct
import time
from desktop_boot_ready import gpu_boot_state
from desktop_gpu_capture import capture

PASSWORD='disposabletrioalpha'

class Lifecycle:
    def __init__(self,q,data,evidence,*,map_files=False):
        self.q=q;self.data=data;self.evidence=evidence;self.last=0;self.checks=[];self.lock_ms=[]
        self.map_files=map_files
    def read(self,address,size):
        p=self.data/'trio-test-state.bin'
        try:
            self.q.send('pmemsave',{'val':address,'size':size,'filename':str(p)})
            return p.read_bytes()
        finally:p.unlink(missing_ok=True)
    def status(self):
        for _ in range(10):
            s=struct.unpack('<IIQQQIIQQQ',self.read(0x5fb93000,64))
            if not s[0]:return s # composer/manager initialization still pending
            if s[0] and not s[0]&1 and s[0]==struct.unpack('<I',self.read(0x5fb93000,4))[0]:return s
        raise RuntimeError('unstable trusted lock status')
    def key(self,name):
        self.q.send('input-send-event',{'events':[{'type':'key','data':{'down':d,'key':{'type':'qcode','data':name}}} for d in (True,False)]})
    def word(self,word):
        # The UTM fixture can be under GPU/host scheduling pressure while the
        # lock surface still polls input. Deliver one complete key cycle at a
        # time and leave a drain interval after each character. A packed event
        # array can overrun the guest input queue and make the two enrollment
        # entries differ even when the same test passphrase is sent twice.
        for c in word:
            self.key(c)
            time.sleep(.8)
    def activity(self):
        if time.monotonic()-self.last>10:
            # Keep the display awake without reading guest memory. In
            # particular, passphrase enrollment can spend many seconds in
            # its KDF while the UI is intentionally unresponsive; a QMP
            # pmemsave there can time out and steal time from the real input
            # deadline. Pointer motion counts as input activity and does not
            # modify the passphrase field, whether the screen is locked or
            # an app is open.
            self.q.send('input-send-event',{'events':[{'type':'abs','data':{'axis':'x','value':30000 if int(time.monotonic())%2 else 29900}},{'type':'abs','data':{'axis':'y','value':24000}}]})
            self.last=time.monotonic()
    def until(self,predicate,timeout=180,awake=False):
        end=time.monotonic()+timeout
        while time.monotonic()<end:
            text=(self.data/'trace.log').read_text(errors='replace')
            if 'LOCK_AUTH|CONFIRM_MISMATCH' in text:
                raise RuntimeError('disposable passphrase confirmation was rejected')
            if any(s in text for s in ('TRIO|FAIL|','DESKTOP_GPU|FAIL|','ERASURE_FAILED','VMFault','panicked at','GUEST_AGENT_RESTORE_FAIL','HASKELL_EXIT|')):
                raise RuntimeError('lock fixture fault: '+text[-4000:])
            value=predicate()
            if value:return value
            if awake:self.activity()
            time.sleep(.15)
        raise RuntimeError('trio lock timeout: '+str(self.status())+' '+text[-2500:])
    def marker(self,s,count=1,timeout=180):
        # Auth setup and confirmation are still interactive. Keep the
        # disposable VM active while waiting for the trusted marker so the
        # one-minute idle policy cannot interrupt a slow host/KDF run.
        # Multiple guest protection domains share the serial port. Their
        # writes can interleave inside the LOCK_AUTH prefix, so wait for the
        # unique stage token at the end of a marker instead of requiring its
        # whole prefix to survive byte-for-byte.
        token=s.rsplit('|',1)[-1] or s
        def published():
            output = (self.data/'trace.log').read_text(errors='replace')
            if count == 1:
                from mobile_browser_utm import serial_marker
                return serial_marker(token, output)
            return output.count(token) >= count

        return self.until(published, timeout=timeout, awake=True)
    def locked(self,epoch):
        s=self.status()
        if s[2]!=epoch or s[1]!=1 or s[5]!=2:return False
        assert not s[6] and s[7]>0 and s[9]>0
        boot=gpu_boot_state(self.q,self.data,True)
        if not boot['ready']:return False
        assert boot['display_ack'][3]>0
        assert self.read(0x5fbb0000,8192)==bytes(8192)
        assert self.read(0x5fbb2000,8192)==bytes(8192)
        if self.map_files:
            assert self.read(0x5fb9c000,4096)==bytes(4096)
        return boot
    def screenshot(self,name):
        p=self.data/(name+'.ppm');capture(self.q,p,True)
        shutil.copyfile(p,self.evidence/p.name)
    def unlock(self,epoch,generation):
        self.marker('LOCK_AUTH|WELCOME_READY')
        self.key('ret');self.marker('LOCK_AUTH|WELCOME_DISMISSED');self.word(PASSWORD);self.key('ret')
        # Unlock can require several slow service starts in accelerated UTM.
        # Keep the disposable device awake while polling so the idle timeout
        # cannot relock it before the caller reaches its next checkpoint.
        self.until(lambda:(s:=self.status()) and s[1]==0 and s[2]==epoch and s[5]==3 and s[8]==generation,awake=True)
    def enroll(self,resume=False):
        self.until(lambda:self.locked(1));self.marker('SETUP')
        if 'LOCK_AUTH|RESTORED_LOCKED' in (self.data/'trace.log').read_text(errors='replace'):
            if not resume:raise ValueError('fixture already enrolled; use a fresh disposable disk or explicit test resume')
            self.unlock(1,1)
            self.checks.append('existing disposable wrapped-key enrollment restores gated after reboot; correct passphrase starts the curated group')
            return
        self.screenshot('initial-setup')
        self.word(PASSWORD);self.key('ret');self.marker('LOCK_AUTH|INPUT_CLEARED')
        self.marker('LOCK_AUTH|CONFIRM_READY')
        self.word(PASSWORD);self.key('ret');self.marker('LOCK_AUTH|ENROLLED')
        # ENROLLED is emitted from inside submit(), before that same input
        # event reaches its final INPUT_CLEARED marker. Wait for both setup
        # and confirmation submissions to finish before sending the welcome
        # dismissal key; otherwise QMP can queue it while the auth loop is
        # still clearing the confirmation field.
        self.marker('LOCK_AUTH|INPUT_CLEARED',count=2)
        self.screenshot('enrolled-locked');self.unlock(1,1)
        self.checks.append('fresh wrapped-key enrollment; all 14 services absent until authenticated commit; foreign unlock/prepare calls denied')
    def recover_chat(self,c,text=None):
        ui=c['ui'];click=c['click'];until=c['until']
        until(lambda:ui()[0][0][0]==0x4e584445534b3031 and ui()[0][0][3]>0 and ui()[1][0][0]==0x4e584445534b3031)
        assert ui()[0][0][5]==0,'unsaved draft survived process restart'
        click(138,326);until(lambda:ui()[0][0][2]==1)
        if text:until(lambda:text in ui()[0][1][1])
    def concurrent(self,c):
        c['until'](lambda:'Scanning block' in c['ui']()[1][1][3],timeout=60)
        c['click'](348,586);c['word']('discardthisdraft')
        c['until'](lambda:c['ui']()[0][0][5]==16)
        scan_height=lambda:int(re.search(r'Scanning block (\d+)',c['ui']()[1][1][3]).group(1))
        before_lock=scan_height()
        epoch=self.status()[2]+1;generation=self.status()[8]
        started=time.monotonic();self.key('f9');self.until(lambda:self.locked(epoch))
        self.lock_ms.append((time.monotonic()-started)*1000);self.screenshot('locked-during-scan')
        self.key('ret');time.sleep(.3);self.word('incorrectpassword');self.key('ret');self.marker('LOCK_AUTH|DENIED')
        # DENIED is logged before submit() clears the rejected passphrase.
        # Wait for the full lock invariant to settle instead of sampling the
        # transient auth-handler state immediately after its marker.
        self.until(lambda:self.locked(epoch) and self.status()[8]==generation,awake=True)
        c['peer'].command(f'/_send @{c["cid"]} text triowhilelocked')
        time.sleep(3);assert self.locked(epoch)
        # The wrong attempt cleared entry; remain on the revealed unlock form.
        unlock_trace=len(c['trace'].read_text(errors='replace'))
        self.word(PASSWORD);self.key('ret')
        self.until(lambda:(s:=self.status()) and not s[1] and s[8]==generation+1,awake=True)
        self.recover_chat(c,'triowhilelocked');c['send']('trioafterunlock')
        c['until'](lambda:c['ui']()[0][0][6]>0)
        c['until'](lambda:('Scanning block' in c['ui']()[1][1][3] and scan_height()>before_lock) or any(x in c['ui']()[1][1][2] for x in ('SYNCED','SCAN COMPLETE','SCAN OK')),timeout=180)
        if c['browser_case']:
            browser=c['browser_case']
            home_words=['Native forms.'] if getattr(browser,'is_ladybird',False) else ['Explore the web']
            browser.open();browser.screen('browser-after-unlock',home_words)
            if getattr(browser,'is_ladybird',False):browser.wait_settled(unlock_trace)
            if c.get('ladybird_storage') and c.get('storage_stage'):
                from desktop_ladybird_storage_input import verify_browser_storage_recovery
                verify_browser_storage_recovery(self.q,c['trace'],c['storage_stage'],2,self,c['viewport'],c['app_count'])
                self.checks.append('encrypted Ladybird localStorage and persistent cookies recover after OS lock while session cookies stay evicted')
            browser.minimize()
            c['click'](c['chat_dock'],c['h']-72)
        if c.get('maps_case') is not None:
            c['maps_case'].verify_recovered('after-unlock')
            self.checks.append('offline Maps imported packs and encrypted saved places recover after OS lock and picker scrub')
        self.screenshot('recovered-during-scan')
        self.checks.append('lock during a real wallet scan evicts key, closes five TCP slots, erases private service ranges and both GPU targets; wrong password denied; committed chat/photo and live send/receive recover')
    def finish(self,c):
        def scan_height():
            match=re.search(r'Scanning block (\d+)',c['ui']()[1][1][3])
            return int(match.group(1)) if match else None
        scan_before_reboot=scan_height() if c.get('bounded_wallet_scan') else None
        epoch=self.status()[2]+1;generation=self.status()[8]
        self.until(lambda:self.locked(epoch),timeout=90,awake=False)
        self.unlock(epoch,generation+1);self.recover_chat(c,'triowhilelocked');c['send']('trioafteridle')
        self.key('f9');self.until(lambda:self.locked(epoch+1));self.screenshot('before-locked-reboot')
        self.q.send('system_reset');self.marker('LOCK_AUTH|RESTORED_LOCKED');self.until(lambda:self.locked(1))
        # Concurrent guest logs can split the display agent's READY line.
        # Require a stable lock acknowledgement for the negotiated viewport.
        self.until(lambda:(boot:=self.locked(1)) and boot['gpu'][9]>=2444 and boot['gpu'][10]>=1560,
                   timeout=60,awake=True)
        time.sleep(1.0)
        reboot_unlock_trace=len(c['trace'].read_text(errors='replace'))
        self.unlock(1,1);self.recover_chat(c,'triowhilelocked');c['send']('trioafterreboot')
        c['until'](lambda:c['ui']()[0][0][6]>0)
        if c.get('bounded_wallet_scan'):
            def scan_resumed():
                state=c['ui']();status=state[1][1][2];height=scan_height()
                if any(x in status for x in ('SCAN FAIL','SYNC FAIL')):return 'failed: '+status
                if any(x in status for x in ('SYNCED','SCAN COMPLETE','SCAN OK')):return status
                return status if height is not None and scan_before_reboot is not None and height>scan_before_reboot else None
            resumed=c['until'](scan_resumed,timeout=180)
            assert not resumed.startswith('failed:'), 'wallet scan failed after locked reboot: '+resumed
        else:
            c['until'](lambda:c['ui']()[1][0][8]==0 and any(x in c['ui']()[1][1][2] for x in ('SYNCED','SCAN COMPLETE','SCAN OK')),timeout=180)
        if c.get('ladybird_storage') and c.get('storage_stage') and c.get('browser_case'):
            c['browser_case'].open()
            c['browser_case'].screen('browser-after-cold-reboot',['Native forms.'])
            if getattr(c['browser_case'],'is_ladybird',False):c['browser_case'].wait_settled(reboot_unlock_trace)
            from desktop_ladybird_storage_input import verify_browser_storage_recovery
            verify_browser_storage_recovery(self.q,c['trace'],c['storage_stage'],3,self,c['viewport'],c['app_count'])
            if c.get('ladybird_workers'):
                from desktop_ladybird_storage_input import (
                    exercise_worker_dynamic_imports, exercise_worker_fetch, exercise_worker_pool,
                    exercise_worker_timers, make_driver, verify_browser_workers,
                )
                verify_browser_workers(self.q,c['trace'],c['storage_stage'],3,self,c['viewport'],c['app_count'])
                worker_browser = make_driver(self.q, c['trace'], c['storage_stage'], 3, self)
                exercise_worker_fetch(worker_browser, c['storage_stage'])
                exercise_worker_timers(worker_browser, c['storage_stage'])
                exercise_worker_pool(worker_browser, c['storage_stage'])
                exercise_worker_dynamic_imports(worker_browser, c['storage_stage'])
                self.checks.append('worker messages, HTTPS Fetch and timer wakeups recover after cold locked reboot')
            c['browser_case'].minimize()
            self.checks.append('encrypted Ladybird localStorage and persistent cookies recover across cold locked reboot')
        if c.get('maps_case') is not None:
            c['maps_case'].verify_recovered('after-cold-reboot')
            self.checks.append('offline Maps imported packs and encrypted saved places recover across cold locked reboot')
        self.key('f9');boot=self.until(lambda:self.locked(2));self.screenshot('final-locked')
        self.checks.append('trusted idle timeout uses the same erasure boundary; locked reboot keeps all apps gated; passphrase restores encrypted chat, photo and wallet')
        disk=(self.data/'blank.img').read_bytes()
        canaries=[PASSWORD.encode(),b'discardthisdraft',b'triowhilelocked',b'trioafterunlock']
        if c.get('ladybird_storage'):
            canaries.extend([b'local-origin',b'cross-origin',b'vaultpersistent'])
        assert all(x not in disk for x in canaries)
        if c.get('maps_case') is not None and c['maps_case'].map_files:
            assert b'fileskeep27' not in (self.data/'maps.img').read_bytes()
        text=(self.data/'trace.log').read_text(errors='replace')
        assert PASSWORD not in text and 'discardthisdraft' not in text
        (self.evidence/'lock-validation.json').write_text(json.dumps(dict(passed=True,checks=self.checks,final_locked=boot,manual_lock_observed_ms=self.lock_ms,
            saved_data_used=False,pixel_wifi_touched=False,scope='curated fixed-role services; software passphrase wrapping; no hardware, rollback, whole-RAM, SIMD, host GPU-memory or debug-kernel security guarantee'),indent=2)+'\n')
        print('PASS three-app lock, live recovery, auto-lock and locked reboot',flush=True)
