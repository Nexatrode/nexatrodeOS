#!/usr/bin/env python3
"""Boot only a verified experimental LibWeb tree-builder image; create a diskless disposable UTM VM."""
import argparse,hashlib,importlib.util,json,os,plistlib,re,shutil,subprocess,time,uuid
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"tests"))
from utm_vault_key_storage import QmpPipe
ROOT=Path(__file__).resolve().parents[2]
CTL='/Applications/UTM.app/Contents/MacOS/utmctl'

def main(argv=None, *, stage_root=None, contract_path=None, extra_checks=(), fixture_name='NexatrodeOS LibWeb Tree Host'):
    stage_root=(stage_root or ROOT/'build/ladybird-native-web').resolve()
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--guest',type=Path,default=stage_root);p.add_argument('--template',type=Path,required=True);a=p.parse_args(argv)
    stage=a.guest.resolve();assert stage.is_relative_to(stage_root) and (stage/'.disposable-build').is_file()
    m=json.loads((stage/'build.json').read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
    assert m['saved_data_used'] is m['network'] is m['storage'] is False
    assert all(sha(stage/n)==h for n,h in m['artifacts'].items())
    assert all(sha(ROOT/n)==h for n,h in m['port_sources'].items())
    assert all(sha(stage/'port'/n)==h for n,h in m['ported_files'].items())
    assert all(sha(Path(n))==h for n,h in m['inputs'].items())
    spec=importlib.util.spec_from_file_location('ladybird_vm_contract',contract_path or ROOT/'experiments/ladybird-native-web/contract.py');contract=importlib.util.module_from_spec(spec);spec.loader.exec_module(contract)
    contract.validate((stage/'probe.system').read_text())
    denial=bool(m['denial_test']);kind=m.get('denial_kind','svg')
    denials={'layout-display':('testing-unprovided-layout-display','layout-display-unprovided'),
             'css-state':('testing-unprovided-CSS-state','CSS-pseudo-class-unprovided'),
             'svg':('testing-unported-SVG-denial','non-HTML-namespace'),
             'named-platform-properties':('testing-named-platform-property-denial','named-platform-properties'),
             'headless-queue':('testing-headless-event-queue-limit','headless-event-queue-limit'),
             'native-thread':('testing-native-thread-wait','native-thread-wait'),
             'nonempty-css':('testing-nonempty-stylesheet-denial','nonempty-stylesheet-unported'),
             'html-namespace':('testing-unprovided-namespace-denial','non-HTML-namespace')}
    assert kind in denials
    denial_check,denial_reason=denials[kind]
    modes={'layout-display':'denial-layout-display','css-state':'denial-css-state','svg':'denial','named-platform-properties':'denial-named','headless-queue':'denial-queue','native-thread':'denial-thread','nonempty-css':'denial-css','html-namespace':'denial-namespace'}
    mode=modes[kind] if denial else 'positive'
    tag=str(uuid.uuid4()).upper();bundle=stage/('LibJS-'+tag[:8]+'.utm');d=bundle/'Data';d.mkdir(parents=True)
    shutil.copyfile(stage/'loader.img',d/'loader.img')
    c=plistlib.loads(a.template.read_bytes());assert c['System']['Architecture']=='aarch64' and c['QEMU']['Hypervisor'] and c['System']['CPUCount']==4
    c['Information'].update(UUID=tag,Name=fixture_name+' — Disposable '+tag[:8])
    c['Drive']=[];c['Network']=[];c['Serial']=[];c['Sharing']=dict(ClipboardSharing=False,DirectoryShareMode='None',DirectoryShareReadOnly=True)
    c['Input']=dict(MaximumUsbShare=0,UsbBusSupport='Disabled',UsbSharing=False)
    c['QEMU'].update(DebugLog=False,UEFIBoot=False,AdditionalArguments=['-global virtio-mmio.force-legacy=false',f'-device loader,file={d}/loader.img,addr=0x70000000,cpu-num=0',f'-serial file:{d}/trace.log',f'-qmp pipe:{d}/monitor'])
    for suffix in ('.in','.out'):os.mkfifo(str(d/'monitor')+suffix,0o600)
    config_bytes=plistlib.dumps(c);(stage/f'config-{mode}.plist').write_bytes(config_bytes)
    (bundle/'config.plist').write_bytes(config_bytes);q=None;registered=False;started=False;results=[];completed=False
    def ctl(*args,timeout=40):return subprocess.run([CTL,*args],capture_output=True,text=True,timeout=timeout)
    def stop():
        nonlocal started,q
        if q:
            try:
                q.send('quit')
            finally:
                q.close();q=None
        end=time.monotonic()+45
        while time.monotonic()<end:
            try:
                status=ctl('status',tag,timeout=3)
            except subprocess.TimeoutExpired:
                time.sleep(.2)
                continue
            if status.returncode==0 and status.stdout.strip()=='stopped':started=False;return
            time.sleep(.2)
        raise TimeoutError('disposable VM did not stop')
    try:
        subprocess.run(['open','-g','-a','UTM',str(bundle)],check=True)
        # UTM registration can take well over a minute on a busy or locked
        # macOS host even though the bundle is valid. Give this exact
        # disposable UUID time to appear before treating registration as a
        # failure; the finally block confirms and removes the VM.
        end=time.monotonic()+180
        while time.monotonic()<end:
            try:
                status=ctl('status',tag,timeout=8)
            except subprocess.TimeoutExpired:
                time.sleep(.25)
                continue
            if status.returncode==0:registered=True;break
            time.sleep(.25)
        assert registered,'UTM did not register the fresh diskless fixture'
        (stage/'session.json').write_text(json.dumps(dict(uuid=tag,bundle=str(bundle),saved_data_used=False,disposable=True,storage=False,network=False,loader_sha256=m['artifacts']['loader.img']),indent=2)+'\n')
        for boot in range(1 if denial else 3):
            trace=d/'trace.log';trace.unlink(missing_ok=True);q=QmpPipe(d/'monitor')
            # UTM may create the QEMU process and then time out its control
            # request. Mark the VM as potentially running before the request
            # so the finally block always attempts disposal on that path.
            started=True
            q_connected=False
            try:
                r=ctl('start','--hide',tag)
            except subprocess.TimeoutExpired as error:
                # UTM can launch QEMU while its control reply and even status
                # calls remain blocked. QMP is the guest-specific authority;
                # retry this disposable VM's pipe until QEMU is actually
                # ready instead of relying on the stalled control service.
                end=time.monotonic()+180
                while time.monotonic()<end:
                    try:
                        q.connect()
                        q_connected=True
                        break
                    except RuntimeError:
                        q.close()
                        q=QmpPipe(d/'monitor')
                        time.sleep(.25)
                if not q_connected:
                    raise TimeoutError('UTM start request timed out and the disposable VM QMP endpoint did not become ready') from error
            else:
                assert r.returncode==0,r.stderr
            if not q_connected:
                q.connect()
            end=time.monotonic()+180
            while time.monotonic()<end:
                text=trace.read_text(errors='replace') if trace.exists() else ''
                if denial and 'LIBWEB|DENY|' in text:break
                assert not any(x in text for x in ('LADYBIRD_VM|FAIL|','LADYBIRD|FAIL|','LADYBIRD_VM|DENY|','LIBWEB|DENY|','VMFault','MON|ERROR','Kernel panic')),text[-5000:]
                if 'LIBWEB|PASS|' in text:break
                time.sleep(.2)
            else:raise TimeoutError('guest did not finish: '+text[-5000:])
            time.sleep(.5);text=trace.read_text(errors='replace')
            expected=['real-embedded-TrueType-metrics','native-principal-realm-and-page','upstream-Document-constructed-and-initialized','generated-Document-and-Node-properties','Document-GC-and-limited-authority','native-HTML-task-loop','real-empty-stylesheet-and-font-set-after-GC','HTML-parser-and-JavaScript-mutate-real-DOM','mutated-upstream-DOM-survives-GC','real-removal-reinsertion-ID-cache-and-live-NodeList','upstream-mutation-errors-and-unprovided-APIs','table-repair-and-detached-node-lifetime','eight-real-parser-reloads-and-GC','CSS-selectors-specificity-source-order-important','CSS-inheritance-and-initial-values','JS-class-and-attribute-style-updates','JS-reparent-text-and-style-GC','eight-JS-style-recompute-and-GC-rounds','CSS-invalid-declaration-recovery-and-no-import-fetch']
            expected+=list(extra_checks)
            if m.get('paintable_tree_candidate'):
                expected.append('upstream-paintable-tree-committed')
                expected.append('upstream-display-list-recorded')
            assert all('LIBWEB|CHECK|'+x in text for x in expected),text[-5000:]
            if m.get('paintable_tree_candidate'):
                command_counts=[int(value) for value in re.findall(r'LIBWEB\|CHECK\|upstream-display-list-recorded\|commands=(\d+)',text)]
                assert command_counts and all(0 < count < 32768 for count in command_counts),text[-5000:]
            if denial:
                assert 'LIBWEB|CHECK|'+denial_check in text
                assert 'LIBWEB|DENY|'+denial_reason in text,text[-5000:]
                assert 'LIBWEB|PASS|' not in text,text[-5000:]
                assert 'LADYBIRD|FAIL|abort' in text and 'faulting PD: ladybird_web' in text,text[-5000:]
            else:
                assert not any(x in text for x in ('VMFault','MON|ERROR','LADYBIRD|FAIL|','LADYBIRD_VM|FAIL|','LADYBIRD_VM|DENY|','LIBWEB|DENY|')),text[-5000:]
                assert 'LIBWEB|PASS|native-upstream-Document' in text,text[-5000:]
            (stage/f'{mode}-boot-{boot+1}.log').write_text(text)
            markers=[line for line in text.splitlines() if line.startswith('LIBWEB|')]
            results.append(markers);stop();print(f'PASS disposable native Document {mode} cold boot {boot+1}',flush=True)
        (stage/f'validation-{mode}.json').write_text(json.dumps(dict(passed=True,mode=mode,saved_data_used=False,pixel_wifi_touched=False,network=False,storage=False,loader_sha256=m['artifacts']['loader.img'],configuration_sha256=hashlib.sha256(config_bytes).hexdigest(),harness_sha256=sha(Path(__file__)),expected_checks=expected,boots=results),indent=2)+'\n')
        completed=True
    finally:
        trace=d/'trace.log'
        if trace.exists():(stage/f'{mode}-last-trace.log').write_bytes(trace.read_bytes())
        if started:
            try:stop()
            except Exception:
                if q:q.close();q=None
                try:ctl('stop',tag,'--force',timeout=8)
                except subprocess.TimeoutExpired:pass
        elif q:q.close()
        if registered:
            state=None
            for _ in range(3):
                try:
                    status=ctl('status',tag,timeout=8)
                    if status.returncode==0:state=status.stdout.strip()
                except subprocess.TimeoutExpired:
                    pass
                if state=='stopped':break
                if state in ('running','paused','suspended'):
                    try:ctl('stop',tag,'--force',timeout=8)
                    except subprocess.TimeoutExpired:pass
                time.sleep(.25)
            if state=='stopped':
                r=ctl('delete',tag,timeout=8)
                if r.returncode!=0:
                    print('UTM retained stopped disposable fixture because delete failed: '+r.stderr.strip(),flush=True)
            else:
                (stage/'cleanup-pending.json').write_text(json.dumps(dict(
                    uuid=tag,bundle=str(bundle),reason='UTM did not confirm fixture stopped; retained safely'),indent=2)+'\n')
                print('UTM did not confirm the disposable fixture stopped; retained it for safe cleanup.',flush=True)
        if completed:
            p=stage/f'validation-{mode}.json';result=json.loads(p.read_text());result['disposable_fixture_deleted']=True;p.write_text(json.dumps(result,indent=2)+'\n')
if __name__=='__main__':main(stage_root=ROOT/'build/ladybird-native-layout',fixture_name='NexatrodeOS Native Layout',extra_checks=('native-OpenType-glyph-run-and-UTF16-clusters','upstream-basic-HTML-element-cells','real-local-browsing-context-and-viewport','upstream-block-positions-and-inline-wrapping','viewport-resize-reflows-real-layout','JS-class-change-event-turn-relayout','CSS-dom-version-recovery-after-dirty-flags-cleared','six-text-relayout-and-GC-rounds'))
