#!/usr/bin/env python3
"""Boot only a verified Ladybird VM image; create a diskless disposable UTM VM."""
import argparse,hashlib,importlib.util,json,os,plistlib,re,shutil,subprocess,time,uuid
from pathlib import Path
from utm_vault_key_storage import QmpPipe
ROOT=Path(__file__).resolve().parents[1]
CTL='/Applications/UTM.app/Contents/MacOS/utmctl'

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--guest',type=Path,default=ROOT/'build/ladybird-native-vm');p.add_argument('--template',type=Path,required=True);a=p.parse_args()
    stage=a.guest.resolve();assert stage.is_relative_to(ROOT/'build/ladybird-native-vm') and (stage/'.disposable-build').is_file()
    m=json.loads((stage/'build.json').read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
    assert m['saved_data_used'] is m['network'] is m['storage'] is False
    assert all(sha(stage/n)==h for n,h in m['artifacts'].items())
    assert all(sha(ROOT/n)==h for n,h in m['port_sources'].items())
    assert all(sha(stage/'source'/n)==h for n,h in m['upstream_files'].items())
    assert all(sha(stage/'port'/n)==h for n,h in m['ported_files'].items())
    assert all(sha(Path(n))==h for n,h in m['runtime_inputs'].items())
    assert all(sha(Path(n))==h for n,h in m['build_inputs'].items())
    spec=importlib.util.spec_from_file_location('ladybird_vm_contract',ROOT/'experiments/ladybird-native/vm_contract.py');contract=importlib.util.module_from_spec(spec);spec.loader.exec_module(contract)
    contract.validate((stage/'probe.system').read_text())
    denial=bool(m['denial_test']);mode='denial' if denial else 'positive'
    tag=str(uuid.uuid4()).upper();bundle=stage/('LibJS-'+tag[:8]+'.utm');d=bundle/'Data';d.mkdir(parents=True)
    shutil.copyfile(stage/'loader.img',d/'loader.img')
    c=plistlib.loads(a.template.read_bytes());assert c['System']['Architecture']=='aarch64' and c['QEMU']['Hypervisor'] and c['System']['CPUCount']==4
    c['Information'].update(UUID=tag,Name='NexatrodeOS Ladybird VM — Disposable '+tag[:8])
    c['Drive']=[];c['Network']=[];c['Serial']=[];c['Sharing']=dict(ClipboardSharing=False,DirectoryShareMode='None',DirectoryShareReadOnly=True)
    c['Input']=dict(MaximumUsbShare=0,UsbBusSupport='Disabled',UsbSharing=False)
    c['QEMU'].update(DebugLog=False,UEFIBoot=False,AdditionalArguments=['-global virtio-mmio.force-legacy=false',f'-device loader,file={d}/loader.img,addr=0x70000000,cpu-num=0',f'-serial file:{d}/trace.log',f'-qmp pipe:{d}/monitor'])
    for suffix in ('.in','.out'):os.mkfifo(str(d/'monitor')+suffix,0o600)
    config_bytes=plistlib.dumps(c);(stage/f'config-{mode}.plist').write_bytes(config_bytes)
    (bundle/'config.plist').write_bytes(config_bytes);q=None;registered=False;started=False;results=[];completed=False
    def ctl(*args):return subprocess.run([CTL,*args],capture_output=True,text=True,timeout=40)
    def stop():
        nonlocal started,q
        if q:q.send('quit');q.close();q=None
        end=time.monotonic()+45
        while time.monotonic()<end:
            if ctl('status',tag).stdout.strip()=='stopped':started=False;return
            time.sleep(.2)
        raise TimeoutError('disposable VM did not stop')
    try:
        subprocess.run(['open','-g','-a','UTM',str(bundle)],check=True)
        end=time.monotonic()+45
        while time.monotonic()<end:
            if tag in ctl('list').stdout:registered=True;break
            time.sleep(.25)
        assert registered,'UTM did not register the fresh diskless fixture'
        (stage/'session.json').write_text(json.dumps(dict(uuid=tag,bundle=str(bundle),saved_data_used=False,disposable=True,storage=False,network=False,loader_sha256=m['artifacts']['loader.img']),indent=2)+'\n')
        for boot in range(1 if denial else 3):
            trace=d/'trace.log';trace.unlink(missing_ok=True);q=QmpPipe(d/'monitor')
            r=ctl('start','--hide',tag);assert r.returncode==0,r.stderr;started=True;q.connect()
            end=time.monotonic()+180
            while time.monotonic()<end:
                text=trace.read_text(errors='replace') if trace.exists() else ''
                if denial and 'LADYBIRD_VM|DENY|unsupported|' in text:break
                assert not any(x in text for x in ('LADYBIRD_VM|FAIL|','LADYBIRD|FAIL|','LADYBIRD_VM|DENY|','VMFault','MON|ERROR','Kernel panic')),text[-5000:]
                if 'LADYBIRD_VM|PASS|' in text:break
                time.sleep(.2)
            else:raise TimeoutError('guest did not finish: '+text[-5000:])
            time.sleep(.5);text=trace.read_text(errors='replace')
            cases=json.loads((ROOT/'experiments/ladybird-native/vm_cases.json').read_text())
            reference=json.loads((stage/'unicode-reference.json').read_text())
            expected=['native-TLS','native-ICU|Unicode-17|in-image-data','VM-created','realm-created','JavaScript-result|499500','Unicode-identifier|42','BigInt-and-JSON','syntax-runtime-errors-and-recovery',f'broader-suite|cases={len(cases)}','rooted-JS-cycle-survives','unrooted-JS-cycle-reclaimed','eight-allocation-GC-rounds']
            assert all('LADYBIRD_VM|CHECK|'+x in text for x in expected),text[-5000:]
            assert f'LADYBIRD_VM|CHECK|normalization-matrix|rows={reference["normalization_rows"]}' in text,text[-5000:]
            assert f'LADYBIRD_VM|CHECK|unicode-properties|signature={reference["property_signature"]}' in text,text[-5000:]
            actual_cases=[line.split('|',2)[2] for line in text.splitlines() if line.startswith('LADYBIRD_VM|CASE-PASS|')]
            assert actual_cases==[c['name'] for c in cases],actual_cases
            if denial:
                assert 'LADYBIRD_VM|CHECK|testing-unsupported-locale-formatting' in text
                descriptions=[r['description'] for r in json.loads((stage/'unicode-bindings.json').read_text())['remaining_denials']]
                denials=[line.split('|',3)[3] for line in text.splitlines() if line.startswith('LADYBIRD_VM|DENY|unsupported|')]
                assert len(denials)==1 and denials[0] in descriptions and denials[0].startswith('Unicode::'),text[-5000:]
                assert 'LADYBIRD_VM|PASS|' not in text,text[-5000:]
                # The intentional abort faults only this disposable protection domain.
                assert 'LADYBIRD|FAIL|abort' in text and 'faulting PD: ladybird_vm' in text
            else:
                assert not any(x in text for x in ('VMFault','MON|ERROR','LADYBIRD|FAIL|','LADYBIRD_VM|FAIL|','LADYBIRD_VM|DENY|')),text[-5000:]
                assert 'LADYBIRD_VM|PASS|script-and-GC' in text,text[-5000:]
            (stage/f'{mode}-boot-{boot+1}.log').write_text(text)
            markers=[line for line in text.splitlines() if line.startswith('LADYBIRD_VM|')]
            results.append(markers);stop();print(f'PASS disposable native LibJS {mode} cold boot {boot+1}',flush=True)
        (stage/f'validation-{mode}.json').write_text(json.dumps(dict(passed=True,mode=mode,saved_data_used=False,pixel_wifi_touched=False,network=False,storage=False,loader_sha256=m['artifacts']['loader.img'],configuration_sha256=hashlib.sha256(config_bytes).hexdigest(),harness_sha256=sha(Path(__file__)),expected_checks=expected,boots=results),indent=2)+'\n')
        completed=True
    finally:
        trace=d/'trace.log'
        if trace.exists():(stage/f'{mode}-last-trace.log').write_bytes(trace.read_bytes())
        if started:
            try:stop()
            except Exception:
                if q:q.close();q=None
                ctl('stop',tag,'--force')
        elif q:q.close()
        if registered:
            assert ctl('status',tag).stdout.strip()=='stopped','refuse to delete a running fixture'
            r=ctl('delete',tag);assert r.returncode==0,r.stderr
        if completed:
            p=stage/f'validation-{mode}.json';result=json.loads(p.read_text());result['disposable_fixture_deleted']=True;p.write_text(json.dumps(result,indent=2)+'\n')
if __name__=='__main__':main()
