#!/usr/bin/env python3
"""Boot only a verified Ladybird GC image; create a diskless disposable UTM VM."""
import argparse,hashlib,importlib.util,json,os,plistlib,re,shutil,subprocess,time,uuid
from pathlib import Path
from utm_vault_key_storage import QmpPipe
ROOT=Path(__file__).resolve().parents[1]
CTL='/Applications/UTM.app/Contents/MacOS/utmctl'

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--guest',type=Path,default=ROOT/'build/ladybird-native');p.add_argument('--template',type=Path,required=True);a=p.parse_args()
    stage=a.guest.resolve();assert stage.is_relative_to(ROOT/'build/ladybird-native') and (stage/'.disposable-build').is_file()
    m=json.loads((stage/'build.json').read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
    assert m['saved_data_used'] is m['network'] is m['storage'] is False
    assert all(sha(stage/n)==h for n,h in m['artifacts'].items())
    assert all(sha(ROOT/n)==h for n,h in m['port_sources'].items())
    assert all(sha(stage/'source'/n)==h for n,h in m['upstream_files'].items())
    spec=importlib.util.spec_from_file_location('ladybird_contract',ROOT/'experiments/ladybird-native/contract.py');contract=importlib.util.module_from_spec(spec);spec.loader.exec_module(contract)
    contract.validate((stage/'probe.system').read_text())
    tag=str(uuid.uuid4()).upper();bundle=stage/('LibJS-'+tag[:8]+'.utm');d=bundle/'Data';d.mkdir(parents=True)
    shutil.copyfile(stage/'loader.img',d/'loader.img')
    c=plistlib.loads(a.template.read_bytes());assert c['System']['Architecture']=='aarch64' and c['QEMU']['Hypervisor'] and c['System']['CPUCount']==4
    c['Information'].update(UUID=tag,Name='NexatrodeOS Ladybird GC — Disposable '+tag[:8])
    c['Drive']=[];c['Network']=[];c['Serial']=[];c['Sharing']=dict(ClipboardSharing=False,DirectoryShareMode='None',DirectoryShareReadOnly=True)
    c['QEMU'].update(DebugLog=False,UEFIBoot=False,AdditionalArguments=['-global virtio-mmio.force-legacy=false',f'-device loader,file={d}/loader.img,addr=0x70000000,cpu-num=0',f'-serial file:{d}/trace.log',f'-qmp pipe:{d}/monitor'])
    for suffix in ('.in','.out'):os.mkfifo(str(d/'monitor')+suffix,0o600)
    (bundle/'config.plist').write_bytes(plistlib.dumps(c));q=None;registered=False;started=False;results=[]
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
        for boot in range(3):
            trace=d/'trace.log';trace.unlink(missing_ok=True);q=QmpPipe(d/'monitor')
            r=ctl('start','--hide',tag);assert r.returncode==0,r.stderr;started=True;q.connect()
            end=time.monotonic()+180
            while time.monotonic()<end:
                text=trace.read_text(errors='replace') if trace.exists() else ''
                assert not any(x in text for x in ('LADYBIRD|FAIL|','VMFault','MON|ERROR','Kernel panic')),text[-5000:]
                if 'LADYBIRD|PASS|' in text:break
                time.sleep(.2)
            else:raise TimeoutError('guest did not finish: '+text[-5000:])
            time.sleep(.5);text=trace.read_text(errors='replace');assert 'VMFault' not in text and 'LADYBIRD|FAIL|' not in text
            expected=['AAPCS64-register-snapshot','explicit-root-and-cycle-survive','allocation-pressure-automatic-GC','unrooted-graph-reclaimed','conservative-stack-root-survives','stack-root-released-and-weak-cleared','eight-reuse-rounds','allocation-quota-and-unsupported-mapping-denied']
            assert all('LADYBIRD|CHECK|'+x in text for x in expected),text[-5000:]
            assert 'LADYBIRD|PASS|created=508003|destroyed=508003|live=0' in text,text[-5000:]
            (stage/f'boot-{boot+1}.log').write_text(text)
            markers=[line for line in text.splitlines() if line.startswith('LADYBIRD|')]
            results.append(markers);stop();print(f'PASS disposable native GC cold boot {boot+1}',flush=True)
        (stage/'validation.json').write_text(json.dumps(dict(passed=True,saved_data_used=False,pixel_wifi_touched=False,network=False,storage=False,loader_sha256=m['artifacts']['loader.img'],harness_sha256=sha(Path(__file__)),expected_checks=expected,boots=results),indent=2)+'\n')
    finally:
        if started:
            try:stop()
            except Exception:
                if q:q.close();q=None
                ctl('stop',tag,'--force')
        elif q:q.close()
        if registered:
            assert ctl('status',tag).stdout.strip()=='stopped','refuse to delete a running fixture'
            r=ctl('delete',tag);assert r.returncode==0,r.stderr
if __name__=='__main__':main()
