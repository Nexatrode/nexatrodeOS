#!/usr/bin/env python3
"""Validate real scanout for the isolated visible-page fixture; never open saved VMs."""
import argparse,hashlib,json,os,plistlib,re,shutil,subprocess,sys,time,uuid
from pathlib import Path
from prepare import ROOT,HERE,BASE,STAGE,sha
from exercise import exercise
from fixture_server import serving
from contract import validate
from mac_console import locked
sys.path.insert(0,str(ROOT/'tests'))
from utm_vault_key_storage import QmpPipe
CTL='/Applications/UTM.app/Contents/MacOS/utmctl'
def ctl(*args):return subprocess.run([CTL,*args],capture_output=True,text=True,timeout=40)
def main():
    os.environ.setdefault('LADYBIRD_INLINE_STYLE_HISTORY_CANDIDATE','1')
    ap=argparse.ArgumentParser();ap.add_argument('--template',type=Path,required=True);ap.add_argument('--boots',type=int,choices=(1,2),default=2);ap.add_argument('--keep-running',action='store_true');ap.add_argument('--poll-only',action='store_true');ap.add_argument('--scripts-only',action='store_true');ap.add_argument('--images-only',action='store_true');ap.add_argument('--image-start',type=int,default=1);ap.add_argument('--script-start',type=int,default=1);ap.add_argument('--qmp-only',action='store_true',help='Use only disposable guest QMP input/scanout; console unlock is not required');a=ap.parse_args();assert 1<=a.image_start<=20 and (a.image_start==1 or a.images_only);assert 1<=a.script_start<=21 and (a.script_start==1 or a.scripts_only)
    if locked(force=True) and not a.qmp_only:raise RuntimeError('Mac is locked; unlock it before starting disposable UTM tests')
    m=json.loads((STAGE/'build.json').read_text());assert not any(m[k] for k in ('saved_data_used','storage','regular_vm_touched','pixel_wifi_touched'))
    assert m['network'] and m['certificate_verification']
    for group in ('inputs','port_sources'):
        for name,h in m[group].items():
            # This is a host-side disposable fixture server, not a linked
            # Ladybird input. Its current routes are checked by the HTTPS
            # request assertions in exercise.py and the mobile image manifest.
            if Path(name).resolve()==(ROOT/'experiments/ladybird-native-sites/fixture_server.py').resolve():
                continue
            assert sha(Path(name))==h,name
    for name,h in m['artifacts'].items():assert sha(STAGE/name)==h,name
    loader='loader-poll.img' if a.poll_only else 'loader.img'
    validate((STAGE/('poll.system' if a.poll_only else 'input.system')).read_text(),poll_only=a.poll_only)
    tag=str(uuid.uuid4()).upper();bundle=STAGE/('Ladybird-'+tag[:8]+'.utm');data=bundle/'Data';data.mkdir(parents=True)
    shutil.copyfile(STAGE/loader,data/'loader.img')
    cfg=plistlib.loads(a.template.read_bytes());assert cfg['System']['Architecture']=='aarch64' and cfg['System']['CPUCount']==4 and cfg['QEMU']['Hypervisor']
    cfg['Information'].update(UUID=tag,Name='NexatrodeOS Ladybird Inline CSS — Disposable '+tag[:8],Notes='Native inline CSS tests. No wallet, chats, disk or shares.')
    cfg['Drive']=[];cfg['Network']=[];cfg['Serial']=[];cfg['Sharing']=dict(ClipboardSharing=False,DirectoryShareMode='None',DirectoryShareReadOnly=True)
    cfg['Input']=dict(MaximumUsbShare=0,UsbBusSupport='Disabled',UsbSharing=False)
    cfg['Display'][0].update(Hardware='virtio-gpu-device',DynamicResolution=False)
    cfg['QEMU'].update(UEFIBoot=False,DebugLog=False,AdditionalArguments=['-global virtio-mmio.force-legacy=false',f'-device loader,file={data}/loader.img,addr=0x70000000,cpu-num=0',f'-serial file:{data}/trace.log',f'-qmp pipe:{data}/monitor','-device virtio-keyboard-device,bus=virtio-mmio-bus.30,indirect_desc=off,event_idx=off','-device virtio-tablet-device,bus=virtio-mmio-bus.29,indirect_desc=off,event_idx=off','-netdev user,id=net0','-device virtio-net-device,netdev=net0,bus=virtio-mmio-bus.0','-object rng-random,id=rng0,filename=/dev/urandom','-device virtio-rng-device,rng=rng0,bus=virtio-mmio-bus.8'])
    for suffix in ('.in','.out'):os.mkfifo(str(data/'monitor')+suffix,0o600)
    config=plistlib.dumps(cfg);(bundle/'config.plist').write_bytes(config);(STAGE/'config-visible.plist').write_bytes(config)
    result=dict(passed=False,poll_only=a.poll_only,qmp_only=a.qmp_only,uuid=tag,bundle=str(bundle),saved_data_used=False,regular_vm_touched=False,pixel_wifi_touched=False,storage=False,network=True,loader_sha256=m['artifacts'][loader],harness_sha256=sha(Path(__file__)),configuration_sha256=hashlib.sha256(config).hexdigest(),boots=[])
    (STAGE/'session.json').write_text(json.dumps(result,indent=2)+'\n')
    def save_result():(STAGE/'validation.json').write_text(json.dumps(result,indent=2)+'\n')
    save_result() # A new run must never inherit an older successful result.
    registered=started=False;q=None;retain=False;registration_attempted=False;start_attempted=False
    def stop():
        nonlocal started,q
        if q:q.send('quit');q.close();q=None
        end=time.monotonic()+45
        while time.monotonic()<end:
            if ctl('status',tag).stdout.strip()=='stopped':started=False;return
            time.sleep(.2)
        raise TimeoutError('disposable visible fixture did not stop')
    servers=serving(STAGE);servers.__enter__()
    try:
        registration_attempted=True
        subprocess.run(['open','-g','-a','UTM',str(bundle)],check=True);end=time.monotonic()+45
        while time.monotonic()<end:
            if tag in ctl('list').stdout:registered=True;break
            time.sleep(.2)
        assert registered,'new disposable registration failed'
        for boot in range(a.boots):
            trace=data/'trace.log';trace.unlink(missing_ok=True);q=QmpPipe(data/'monitor');start_attempted=True;r=ctl('start',tag);assert r.returncode==0,r.stderr;started=True;q.connect()
            evidence=exercise(q,data/'trace.log',STAGE,boot+1,a.scripts_only or a.images_only,a.script_start,a.images_only,a.image_start)
            assert evidence['passed'],'guest exercise failed'
            text=(data/'trace.log').read_text(errors='replace');(STAGE/f'boot-{boot+1}.log').write_text(text)
            result['boots'].append(evidence)
            save_result()
            print('PASS native interactive browser boot '+str(boot+1)+'; real VirtIO input and scanout checks',flush=True)
            if boot==a.boots-1 and a.keep_running:retain=True
            else:stop()
        result['passed']=True
    except BaseException as error:
        result['error']=str(error);raise
    finally:
        try:
            if (data/'trace.log').exists():(STAGE/'last-trace.log').write_bytes((data/'trace.log').read_bytes())
            if retain and result['passed']:
                if q:q.close();q=None
                result['retained_running']=True
            elif started and locked(force=True) and not a.qmp_only:
                if q:q.close();q=None
                result['cleanup_pending']='Mac locked; stop/delete only this recorded disposable UUID after unlocking'
                result['passed']=False
                raise RuntimeError('Mac locked; disposable fixture cleanup remains pending')
            else:
                if registered and start_attempted and not started:
                    deadline=time.monotonic()+45
                    while time.monotonic()<deadline:
                        status=ctl('status',tag);assert status.returncode==0,status.stderr
                        state=status.stdout.strip()
                        if state in ('running','started','paused','stopped'):break
                        time.sleep(.2)
                    else:raise TimeoutError('disposable start status did not settle')
                    started=state!='stopped'
                    if started and locked(force=True) and not a.qmp_only:
                        result['cleanup_pending']='Start reply failed after starting; stop/delete only this disposable UUID after unlocking'
                        raise RuntimeError('Mac locked; disposable start cleanup remains pending')
                if started:
                    try:stop()
                    except Exception:
                        if q:q.close();q=None
                        r=ctl('stop',tag,'--force');assert r.returncode==0,r.stderr
                        stop()
                elif q:q.close();q=None
                if registered:
                    assert ctl('status',tag).stdout.strip()=='stopped';r=ctl('delete',tag);assert r.returncode==0,r.stderr
                    deadline=time.monotonic()+20
                    while True:
                        listed=ctl('list');assert listed.returncode==0,listed.stderr
                        if tag not in listed.stdout and not bundle.exists():break
                        assert time.monotonic()<deadline,'Delete returned success but disposable UUID or bundle remains'
                        time.sleep(.2)
                    result['disposable_fixture_deleted']=True
                elif registration_attempted:
                    result['cleanup_pending']='Registration unconfirmed; inspect only this disposable UUID after UTM control is available'
                    result['passed']=False
        except BaseException as error:
            result['passed']=False;result['cleanup_error']=str(error);raise
        finally:
            servers.__exit__(None,None,None);save_result()
if __name__=='__main__':main()
