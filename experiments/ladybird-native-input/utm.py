#!/usr/bin/env python3
"""Validate real scanout for the isolated visible-page fixture; never open saved VMs."""
import argparse,hashlib,json,os,plistlib,re,shutil,subprocess,sys,time,uuid
from pathlib import Path
from prepare import ROOT,HERE,BASE,STAGE,sha
from exercise import exercise
from contract import validate
sys.path.insert(0,str(ROOT/'tests'))
from utm_vault_key_storage import QmpPipe
CTL='/Applications/UTM.app/Contents/MacOS/utmctl'
def ctl(*args,timeout=10):return subprocess.run([CTL,*args],capture_output=True,text=True,timeout=timeout)
def terminate_disposable_qemu(tag):
    """Last-resort stop scoped to the UUID of the fixture this run created."""
    try:rows=subprocess.run(['ps','-axo','pid=,command='],capture_output=True,text=True,timeout=5,check=True).stdout
    except (OSError,subprocess.SubprocessError):return False
    for line in rows.splitlines():
        pid,sep,command=line.strip().partition(' ')
        if not sep or tag not in command or 'QEMULauncher' not in command:continue
        try:os.kill(int(pid),15)
        except ProcessLookupError:return True
        deadline=time.monotonic()+5
        while time.monotonic()<deadline:
            try:os.kill(int(pid),0)
            except ProcessLookupError:return True
            time.sleep(.1)
        try:os.kill(int(pid),9)
        except ProcessLookupError:pass
        return True
    return False
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--template',type=Path,required=True);ap.add_argument('--boots',type=int,choices=(1,2),default=2);ap.add_argument('--keep-running',action='store_true');a=ap.parse_args()
    m=json.loads((STAGE/'build.json').read_text());assert not any(m[k] for k in ('saved_data_used','storage','network','regular_vm_touched','pixel_wifi_touched'))
    for group in ('inputs','port_sources'):
        for name,h in m[group].items():assert sha(Path(name))==h,name
    for name,h in m['artifacts'].items():assert sha(STAGE/name)==h,name
    validate((STAGE/'input.system').read_text())
    tag=str(uuid.uuid4()).upper();bundle=STAGE/('Ladybird-'+tag[:8]+'.utm');data=bundle/'Data';data.mkdir(parents=True)
    shutil.copyfile(STAGE/'loader.img',data/'loader.img')
    cfg=plistlib.loads(a.template.read_bytes());assert cfg['System']['Architecture']=='aarch64' and cfg['System']['CPUCount']==4 and cfg['QEMU']['Hypervisor']
    cfg['Information'].update(UUID=tag,Name='NexatrodeOS Ladybird Input — Disposable '+tag[:8],Notes='Native interactive local pages. No wallet, chats, disk, shares or network.')
    cfg['Drive']=[];cfg['Network']=[];cfg['Serial']=[];cfg['Sharing']=dict(ClipboardSharing=False,DirectoryShareMode='None',DirectoryShareReadOnly=True)
    cfg['Input']=dict(MaximumUsbShare=0,UsbBusSupport='Disabled',UsbSharing=False)
    cfg['Display'][0].update(Hardware='virtio-gpu-device',DynamicResolution=False)
    cfg['QEMU'].update(UEFIBoot=False,DebugLog=False,AdditionalArguments=['-global virtio-mmio.force-legacy=false',f'-device loader,file={data}/loader.img,addr=0x70000000,cpu-num=0',f'-serial file:{data}/trace.log',f'-qmp pipe:{data}/monitor','-device virtio-keyboard-device,bus=virtio-mmio-bus.30,indirect_desc=off,event_idx=off','-device virtio-tablet-device,bus=virtio-mmio-bus.29,indirect_desc=off,event_idx=off'])
    for suffix in ('.in','.out'):os.mkfifo(str(data/'monitor')+suffix,0o600)
    config=plistlib.dumps(cfg);(bundle/'config.plist').write_bytes(config);(STAGE/'config-visible.plist').write_bytes(config)
    result=dict(passed=False,uuid=tag,bundle=str(bundle),saved_data_used=False,regular_vm_touched=False,pixel_wifi_touched=False,storage=False,network=False,loader_sha256=m['artifacts']['loader.img'],harness_sha256=sha(Path(__file__)),configuration_sha256=hashlib.sha256(config).hexdigest(),boots=[])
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
            evidence=exercise(q,data/'trace.log',STAGE,boot+1)
            text=(data/'trace.log').read_text(errors='replace');(STAGE/f'boot-{boot+1}.log').write_text(text)
            result['boots'].append(evidence)
            print('PASS native interactive browser boot '+str(boot+1)+'; real VirtIO input and scanout checks',flush=True)
            if boot==a.boots-1 and a.keep_running:retain=True
            else:stop()
        result['passed']=True
    finally:
        if (data/'trace.log').exists():(STAGE/'last-trace.log').write_bytes((data/'trace.log').read_bytes())
        if retain and result['passed']:
            if q:q.close();q=None
            result['retained_running']=True
        else:
            cleanup_errors=[]
            if started:
                try:stop()
                except Exception as error:
                    cleanup_errors.append('QMP stop: '+str(error))
                    if q:q.close();q=None
                    try:ctl('stop',tag,'--force',timeout=5)
                    except (OSError,subprocess.SubprocessError) as stop_error:
                        cleanup_errors.append('UTM stop: '+str(stop_error))
                    terminate_disposable_qemu(tag)
                    started=False
            elif q:q.close();q=None
            if registered:
                try:
                    status=ctl('status',tag,timeout=5)
                    if status.returncode==0 and status.stdout.strip()=='stopped':
                        deleted=ctl('delete',tag,timeout=5)
                        if deleted.returncode==0:registered=False
                        else:cleanup_errors.append('UTM delete: '+deleted.stderr.strip())
                    else:cleanup_errors.append('UTM did not confirm stopped state')
                except (OSError,subprocess.SubprocessError) as delete_error:
                    cleanup_errors.append('UTM cleanup: '+str(delete_error))
            result['disposable_fixture_deleted']=not registered
            if cleanup_errors:result['cleanup_errors']=cleanup_errors
        (STAGE/'validation.json').write_text(json.dumps(result,indent=2)+'\n')
if __name__=='__main__':main()
