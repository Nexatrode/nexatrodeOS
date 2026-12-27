#!/usr/bin/env python3
"""Validate real scanout for the isolated visible-page fixture; never open saved VMs."""
import argparse,hashlib,json,os,plistlib,re,shutil,subprocess,sys,time,uuid
from pathlib import Path
from prepare import ROOT,HERE,BASE,STAGE,sha
from contract import validate
sys.path.insert(0,str(ROOT/'tests'))
from utm_vault_key_storage import QmpPipe
CTL='/Applications/UTM.app/Contents/MacOS/utmctl'
def ctl(*args,timeout=10):return subprocess.run([CTL,*args],capture_output=True,text=True,timeout=timeout)
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--template',type=Path,required=True);ap.add_argument('--boots',type=int,choices=(1,2),default=2);ap.add_argument('--keep-running',action='store_true');a=ap.parse_args()
    # This paint fixture reuses the currently validated layout inputs, then
    # links its own replacement objects and loader. The old copied
    # stage/build.json is not the authority for those inherited files after a
    # layout refresh; bind the check to the exact base manifest captured by
    # this paint preparation instead.
    m=json.loads((BASE/'build.json').read_text())
    preparation=json.loads((STAGE/'preparation.json').read_text())
    assert preparation['base_manifest_sha256']==sha(BASE/'build.json')
    assert not any(m.get(k,False) for k in ('saved_data_used','storage','network','regular_vm_touched','pixel_wifi_touched'))
    for group in ('inputs','port_sources'):
        for name,h in m[group].items():assert sha(Path(name))==h,name
    for name,h in m['artifacts'].items():assert sha(BASE/name)==h,name
    assert (STAGE/'loader.img').is_file()
    validate((STAGE/'paint.system').read_text())
    tag=str(uuid.uuid4()).upper();bundle=STAGE/('Ladybird-'+tag[:8]+'.utm');data=bundle/'Data';data.mkdir(parents=True)
    shutil.copyfile(STAGE/'loader.img',data/'loader.img')
    cfg=plistlib.loads(a.template.read_bytes());assert cfg['System']['Architecture']=='aarch64' and cfg['System']['CPUCount']==4 and cfg['QEMU']['Hypervisor']
    cfg['Information'].update(UUID=tag,Name='NexatrodeOS Ladybird — Disposable '+tag[:8],Notes='Local native page. Diskless; no wallet, chats, shares or network. No interactive browser input yet.')
    cfg['Drive']=[];cfg['Network']=[];cfg['Serial']=[];cfg['Sharing']=dict(ClipboardSharing=False,DirectoryShareMode='None',DirectoryShareReadOnly=True)
    cfg['Input']=dict(MaximumUsbShare=0,UsbBusSupport='Disabled',UsbSharing=False)
    cfg['Display'][0].update(Hardware='virtio-gpu-device',DynamicResolution=False)
    cfg['QEMU'].update(UEFIBoot=False,DebugLog=False,AdditionalArguments=['-global virtio-mmio.force-legacy=false',f'-device loader,file={data}/loader.img,addr=0x70000000,cpu-num=0',f'-serial file:{data}/trace.log',f'-qmp pipe:{data}/monitor'])
    for suffix in ('.in','.out'):os.mkfifo(str(data/'monitor')+suffix,0o600)
    config=plistlib.dumps(cfg);(bundle/'config.plist').write_bytes(config);(STAGE/'config-visible.plist').write_bytes(config)
    result=dict(passed=False,uuid=tag,bundle=str(bundle),saved_data_used=False,regular_vm_touched=False,pixel_wifi_touched=False,storage=False,network=False,loader_sha256=sha(STAGE/'loader.img'),harness_sha256=sha(Path(__file__)),configuration_sha256=hashlib.sha256(config).hexdigest(),boots=[])
    (STAGE/'session.json').write_text(json.dumps(result,indent=2)+'\n')
    registered=started=False;q=None;retain=False
    def stop():
        nonlocal started,q
        if q:q.send('quit');q.close();q=None
        end=time.monotonic()+45
        while time.monotonic()<end:
            try:status=ctl('status',tag,timeout=5)
            except subprocess.TimeoutExpired:
                time.sleep(.2);continue
            if status.returncode==0 and status.stdout.strip()=='stopped':started=False;return
            time.sleep(.2)
        raise TimeoutError('disposable visible fixture did not stop')
    try:
        subprocess.run(['open','-g','-a','UTM',str(bundle)],check=True);end=time.monotonic()+180
        while time.monotonic()<end:
            try:listed=ctl('list',timeout=8)
            except subprocess.TimeoutExpired:
                time.sleep(.25);continue
            if listed.returncode==0 and tag in listed.stdout:registered=True;break
            time.sleep(.2)
        assert registered,'new disposable registration failed'
        for boot in range(a.boots):
            trace=data/'trace.log';trace.unlink(missing_ok=True);q=QmpPipe(data/'monitor');started=True;q_connected=False
            try:r=ctl('start',tag,timeout=40)
            except subprocess.TimeoutExpired as error:
                end=time.monotonic()+180
                while time.monotonic()<end:
                    try:q.connect();q_connected=True;break
                    except RuntimeError:
                        q.close();q=QmpPipe(data/'monitor');time.sleep(.25)
                if not q_connected:raise TimeoutError('UTM start timed out and QMP did not become ready') from error
            else:assert r.returncode==0,r.stderr
            if not q_connected:q.connect()
            end=time.monotonic()+180;captured={};frames={};screen=None
            while time.monotonic()<end:
                text=trace.read_text(errors='replace') if trace.exists() else ''
                assert not any(s in text for s in ('LADYBIRD|FAIL|','LIBWEB|DENY|','PAINT_GPU|FAIL|','MON|ERROR','VMFault','Data Abort')),text[-5500:]
                matches=list(re.finditer(r'PAINT\|FRAME\|phase=(\d+)\|revision=(\d+)\|hash=(\d+)\|width=(\d+)\|scroll=(\d+)',text))
                for match in matches:
                    phase=int(match[1]);frames[phase]=list(map(int,match.groups()[1:]))
                if matches and int(matches[-1][1]) not in captured:
                    phase=int(matches[-1][1]);q.send('stop')
                    if screen is None:
                        objects=q.send('qom-list',{'path':'/machine/peripheral'})['return'];devices=[x['name'] for x in objects if 'virtio-gpu' in x.get('type','') or 'virtio-ramfb' in x.get('type','')];screen={'device':devices[0]} if len(devices)==1 else {}
                    shot=data/f'phase-{phase}.ppm';q.send('screendump',{'filename':str(shot),**screen})
                    raw=shot.read_bytes();header=re.match(rb'P6\s+(\d+)\s+(\d+)\s+255\s',raw);assert header and list(map(int,header.groups()))==[1600,1000]
                    rgb=raw[header.end():];assert len(rgb)==1600*1000*3
                    def pixel(x,y):return rgb[(y*1600+x)*3:(y*1600+x)*3+3]
                    assert pixel(1,1)==bytes((8,27,44)),'actual scanout background differs'
                    out=STAGE/f'boot-{boot+1}-phase-{phase}.ppm';out.write_bytes(raw);captured[phase]=hashlib.sha256(rgb).hexdigest()
                    q.send('cont')
                if 'PAINT|PASS|visible-native-page-resize-JS-scroll-GC' in text and len(captured)==6:break
                time.sleep(.08)
            else:raise TimeoutError('visible page phases incomplete: '+text[-4000:])
            assert len(frames)==6 and len(captured)==6,(frames,captured)
            assert frames[0][1]==frames[2][1] and frames[3][1]==frames[5][1] and frames[0][1]!=frames[3][1] and frames[4][1]!=frames[3][1]
            assert captured[0]==captured[2] and captured[3]==captured[5] and captured[0]!=captured[1] and captured[0]!=captured[3] and captured[3]!=captured[4]
            # A newer verified layout may emit additional repeated checks for
            # its paintable-tree/display-list candidate while rendering each
            # viewport update. Require the complete immutable baseline by
            # identity instead of requiring an exact diagnostic-line count.
            required_checks={
                'real-embedded-TrueType-metrics',
                'native-principal-realm-and-page',
                'upstream-Document-constructed-and-initialized',
                'generated-Document-and-Node-properties',
                'Document-GC-and-limited-authority',
                'native-HTML-task-loop',
                'real-empty-stylesheet-and-font-set-after-GC',
                'HTML-parser-and-JavaScript-mutate-real-DOM',
                'mutated-upstream-DOM-survives-GC',
                'real-removal-reinsertion-ID-cache-and-live-NodeList',
                'upstream-mutation-errors-and-unprovided-APIs',
                'table-repair-and-detached-node-lifetime',
                'eight-real-parser-reloads-and-GC',
                'CSS-selectors-specificity-source-order-important',
                'CSS-inheritance-and-initial-values',
                'JS-class-and-attribute-style-updates',
                'JS-reparent-text-and-style-GC',
                'eight-JS-style-recompute-and-GC-rounds',
                'CSS-invalid-declaration-recovery-and-no-import-fetch',
                'native-OpenType-glyph-run-and-UTF16-clusters',
                'upstream-basic-HTML-element-cells',
                'real-local-browsing-context-and-viewport',
                'upstream-block-positions-and-inline-wrapping',
                'viewport-resize-reflows-real-layout',
                'JS-class-change-event-turn-relayout',
                'six-text-relayout-and-GC-rounds',
            }
            observed_checks={
                line.split('|CHECK|',1)[1].split('|',1)[0]
                for line in text.splitlines()
                if line.startswith('LIBWEB|CHECK|')
            }
            assert required_checks <= observed_checks, required_checks-observed_checks
            if json.loads((BASE/'build.json').read_text()).get('paintable_tree_candidate'):
                assert 'upstream-paintable-tree-committed' in observed_checks
                display_records=re.findall(r'LIBWEB\|CHECK\|upstream-display-list-recorded\|commands=(\d+)',text)
                assert len(display_records)>=6 and all(0<int(count)<32768 for count in display_records),display_records
            assert 'LIBWEB|PASS|native-upstream-Document' in text
            assert 'PAINT|CHECK|five-invalid-frame-requests-rejected' in text and text.count('PAINT_GPU|PRESENTED')==6
            def rgb_phase(phase):
                raw=(STAGE/f'boot-{boot+1}-phase-{phase}.ppm').read_bytes();return raw[re.match(rb'P6\s+(\d+)\s+(\d+)\s+255\s',raw).end():]
            initial=rgb_phase(0);scrolled=rgb_phase(4)
            for row in range(1000):
                start=row*1600*3;end=start+1600*3
                if row<184 or row>=876:assert initial[start:end]==scrolled[start:end],'scroll changed pixels outside the page'
                else:
                    assert initial[start:start+104*3]==scrolled[start:start+104*3]
                    assert initial[start+1496*3:end]==scrolled[start+1496*3:end]
            # Actual CSS card fill / border, plus antialiased text between the
            # opaque text and background colors, must exist in the scanout.
            from collections import Counter
            colors=Counter(zip(initial[0::3],initial[1::3],initial[2::3]))
            assert colors[(230,240,248)]>10000 and colors[(47,182,173)]>500
            assert colors[(35,55,79)]>1500 and len(colors)>400
            (STAGE/f'boot-{boot+1}.log').write_text(text)
            result['boots'].append(dict(frame_records=frames,scanout_sha256=captured,checks=len(required_checks),observed_check_kinds=len(observed_checks),phases=6,invalid_frames_rejected=5,scroll_clipping_verified=True,css_fill_border_and_antialiasing_verified=True,passed=True))
            print('PASS visible native page boot '+str(boot+1)+'; six captured scanout phases',flush=True)
            if boot==a.boots-1 and a.keep_running:retain=True
            else:stop()
        result['passed']=True
    finally:
        if (data/'trace.log').exists():(STAGE/'last-trace.log').write_bytes((data/'trace.log').read_bytes())
        if retain and result['passed']:
            if q:q.close();q=None
            result['retained_running']=True
        else:
            if started:
                try:stop()
                except Exception:
                    if q:q.close();q=None
                    try:ctl('stop',tag,'--force',timeout=8)
                    except subprocess.TimeoutExpired:pass
            elif q:q.close();q=None
            if registered:
                state=None;end=time.monotonic()+90
                while time.monotonic()<end:
                    try:status=ctl('status',tag,timeout=8)
                    except subprocess.TimeoutExpired:
                        time.sleep(.25);continue
                    if status.returncode==0:state=status.stdout.strip()
                    if state=='stopped':break
                    if state in ('running','started','paused'):
                        try:ctl('stop',tag,'--force',timeout=8)
                        except subprocess.TimeoutExpired:pass
                    time.sleep(.25)
                if state=='stopped':
                    r=ctl('delete',tag,timeout=10)
                    if r.returncode==0:result['disposable_fixture_deleted']=True
                    else:result['cleanup_pending']='stopped disposable VM delete failed: '+r.stderr.strip()
                else:result['cleanup_pending']='UTM did not confirm this disposable VM stopped'
            else:result['cleanup_pending']='UTM registration was not confirmed for this disposable UUID'
        (STAGE/'validation.json').write_text(json.dumps(result,indent=2)+'\n')
    if result['passed']:
        for phase in (0,1,3,4,5):subprocess.run(['magick',str(STAGE/f'boot-{a.boots}-phase-{phase}.ppm'),str(STAGE/f'page-{phase}.png')],check=True)
if __name__=='__main__':main()
