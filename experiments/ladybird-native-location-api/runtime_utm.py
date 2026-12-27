# SPDX-License-Identifier: BSD-2-Clause
"""Diskless cold boots using UTM's real QEMU runtime without app automation."""
import argparse,json,os,plistlib,re,shutil,subprocess,sys,uuid
from pathlib import Path
from prepare import ROOT,HERE,STAGE,sha
from contract import validate
from exercise import exercise
from input_ack import AcknowledgedInput
from fixture_server import serving
sys.path.insert(0,str(ROOT/'tests'))
from utm_vault_key_storage import QmpPipe
FRAMEWORKS=Path('/Applications/UTM.app/Contents/Frameworks')
ENGINE=FRAMEWORKS/'qemu-aarch64-softmmu.framework/Versions/A/qemu-aarch64-softmmu'
SOURCE_LAUNCHER=Path('/Applications/UTM.app/Contents/XPCServices/QEMUHelper.xpc/Contents/MacOS/QEMULauncher.app/Contents/MacOS/QEMULauncher')
CACHE=Path.home()/'Library/Containers/com.utmapp.UTM/Data/Library/Caches/qemu'

def command(launcher,engine,bundle,tag,boot):
 data=bundle/f'boot-{boot}'
 return [str(launcher),str(engine),'-L',str(CACHE),'-nodefaults','-vga','none','-nic','none','-display','none','-device','virtio-gpu-device','-cpu','host','-smp','cpus=4,sockets=1,cores=4,threads=1','-machine','virt,virtualization=off,gic-version=3,kernel-irqchip=on','-accel','hvf','-m','2048','-audio','none','-name','NexatrodeOS Ladybird Location API Disposable '+tag,'-uuid',tag,'-global','virtio-mmio.force-legacy=false','-device',f'loader,file={bundle}/loader.img,addr=0x70000000,cpu-num=0','-serial',f'file:{data}/trace.log','-qmp',f'pipe:{data}/monitor','-device','virtio-keyboard-device,bus=virtio-mmio-bus.30,indirect_desc=off,event_idx=off','-device','virtio-tablet-device,bus=virtio-mmio-bus.29,indirect_desc=off,event_idx=off','-netdev','user,id=net0','-device','virtio-net-device,netdev=net0,bus=virtio-mmio-bus.0','-object','rng-random,id=rng0,filename=/dev/urandom','-device','virtio-rng-device,rng=rng0,bus=virtio-mmio-bus.8']

def validate_command(args,launcher,engine,bundle,tag,boot):
 # Validate actual authority separately from the command constructor.
 assert args[:2]==[str(launcher),str(engine)]
 data=bundle/f'boot-{boot}'
 expected={'-L':str(CACHE),'-vga':'none','-nic':'none','-display':'none','-cpu':'host','-smp':'cpus=4,sockets=1,cores=4,threads=1','-machine':'virt,virtualization=off,gic-version=3,kernel-irqchip=on','-accel':'hvf','-m':'2048','-audio':'none','-name':'NexatrodeOS Ladybird Location API Disposable '+tag,'-uuid':tag,'-global':'virtio-mmio.force-legacy=false','-serial':f'file:{data}/trace.log','-qmp':f'pipe:{data}/monitor','-netdev':'user,id=net0','-object':'rng-random,id=rng0,filename=/dev/urandom'}
 devices={'virtio-gpu-device',f'loader,file={bundle}/loader.img,addr=0x70000000,cpu-num=0','virtio-keyboard-device,bus=virtio-mmio-bus.30,indirect_desc=off,event_idx=off','virtio-tablet-device,bus=virtio-mmio-bus.29,indirect_desc=off,event_idx=off','virtio-net-device,netdev=net0,bus=virtio-mmio-bus.0','virtio-rng-device,rng=rng0,bus=virtio-mmio-bus.8'}
 seen={};actual_devices=[];nodefaults=0;i=2
 while i<len(args):
  key=args[i];i+=1
  if key=='-nodefaults':nodefaults+=1;continue
  assert i<len(args),key
  value=args[i];i+=1
  if key=='-device':actual_devices.append(value)
  else:assert key in expected and key not in seen,key;seen[key]=value
 assert nodefaults==1 and seen==expected and len(actual_devices)==len(devices) and set(actual_devices)==devices

def configuration(commands):
 return dict(RuntimeOnly=True,System=dict(Architecture='aarch64',CPUCount=4,MemorySize=2048,Hypervisor=True),Drive=[],Sharing=dict(ClipboardSharing=False,DirectoryShareMode='None',UsbSharing=False),Commands=commands)

def registry_has(tag):
 p=Path.home()/'Library/Containers/com.utmapp.UTM/Data/Library/Preferences/com.utmapp.UTM.plist'
 if not p.exists():return False
 return tag in plistlib.loads(p.read_bytes()).get('VMEntryList',[])

def clean_bundle(stage,bundle,tag,processes):
 assert str(uuid.UUID(tag)).upper()==tag
 assert bundle.absolute()==stage.absolute()/('Runtime-'+tag) and not bundle.is_symlink()
 assert all(p.poll() is not None for p in processes),'refusing to delete a live guest'
 shutil.rmtree(bundle);assert not bundle.exists()

def require_runtime(v,stage):
 assert v.get('passed') is True and v.get('disposable_fixture_deleted') is True
 assert v.get('runtime_only') is True and v.get('utm_application_used') is False and v.get('utm_registered') is False
 tag=v['uuid'];assert str(uuid.UUID(tag)).upper()==tag and not registry_has(tag)
 bundle=stage/('Runtime-'+tag);assert v['bundle']==str(bundle) and not bundle.exists()
 identity=v['runtime_identity'];launcher=stage/'runtime-tools/QEMULauncher'
 for name,path in (('engine',ENGINE),('launcher',launcher),('source_launcher',SOURCE_LAUNCHER)):
  assert identity[name]==str(path) and identity[name+'_sha256']==sha(path),name
 assert len(v['boots'])==2 and len(v['process_cleanup'])==2
 cfg=plistlib.loads((stage/'config-visible.plist').read_bytes());commands=[]
 for boot in (1,2):
  args=json.loads((stage/f'runtime-command-{boot}.json').read_text());validate_command(args,launcher,ENGINE,bundle,tag,boot);commands.append(args)
  p=v['process_cleanup'][boot-1];assert p['boot']==boot and p['exited'] is True and type(p['exit_code']) is int and p['exit_code']==0 and type(p['pid']) is int and p['pid']>0
  assert not subprocess.run(['ps','-p',str(p['pid']),'-o','command='],capture_output=True,text=True,check=False).stdout.strip(),'guest process remains'
 assert cfg==configuration(commands) and v['configuration_sha256']==sha(stage/'config-visible.plist')

def prepare_launcher(stage):
 tools=stage/'runtime-tools';tools.mkdir(exist_ok=True)
 target=tools/'QEMULauncher';shutil.copy2(SOURCE_LAUNCHER,target)
 entitlements=tools/'entitlements.plist';entitlements.write_bytes(plistlib.dumps({'com.apple.security.hypervisor':True,'com.apple.security.cs.allow-jit':True}))
 subprocess.run(['codesign','--force','--sign','-','--entitlements',str(entitlements),str(target)],check=True,capture_output=True)
 subprocess.run(['codesign','--verify',str(target)],check=True,capture_output=True)
 return target

def capture_failure(q,stage,boot,pid=None):
 # Only this diskless synthetic fixture: status, visible page and12 counter bytes.
 result={'host_load':os.getloadavg(),'host_cpu_count':os.cpu_count()}
 if pid:
  result['host_process']=subprocess.run(['ps','-p',str(pid),'-o','pid,etime,time,pcpu,state'],capture_output=True,text=True).stdout
 result['host_swap']=subprocess.run(['sysctl','vm.swapusage'],capture_output=True,text=True).stdout
 for name in ('status','scanout','cpus','registers','registers_second','input_ring'):
  try:
   if name=='status':reply=q.send('query-status')
   elif name=='scanout':reply=q.send('screendump',{'filename':str(stage/f'boot-{boot}-failure.ppm')})
   elif name=='cpus':reply=q.send('query-cpus-fast')
   elif name in ('registers','registers_second'):reply=q.send('human-monitor-command',{'command-line':'info registers -a'})
   else:
    matches=re.findall(r"'frame_mr_input_handoff_000000000' @ (0x[0-9a-fA-F]+)",(stage/'normal-report.txt').read_text())
    assert len(matches)==1,'input-ring physical allocation is not unique'
    reply=q.send('human-monitor-command',{'command-line':f'xp /3wx {hex(int(matches[0],16))}'})
   result[name]=reply
  except Exception as error:result[name]={'error':str(error)}
 (stage/f'boot-{boot}-failure.json').write_text(json.dumps(result,indent=2)+'\n')

def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--boots',type=int,choices=(1,2),default=2);a=ap.parse_args()
 result=dict(passed=False,poll_only=False,qmp_only=True,runtime_only=True,utm_application_used=False,utm_registered=False,saved_data_used=False,storage=False,network=True,certificate_verification=True,regular_vm_touched=False,pixel_wifi_touched=False,boots=[],process_cleanup=[],harness_sha256=sha(Path(__file__)))
 def save():(STAGE/'validation.json').write_text(json.dumps(result,indent=2)+'\n')
 save();bundle=None;processes=[]
 try:
  m=json.loads((STAGE/'build.json').read_text());assert all(m[k] is False for k in ('saved_data_used','storage','regular_vm_touched','pixel_wifi_touched')) and m['network'] and m['certificate_verification']
  for group in ('inputs','port_sources'):
   for name,digest in m[group].items():assert sha(Path(name))==digest,name
  for name,digest in m['artifacts'].items():assert sha(STAGE/name)==digest,name
  validate((STAGE/'input.system').read_text())
  launcher=prepare_launcher(STAGE);tag=str(uuid.uuid4()).upper();assert not registry_has(tag)
  candidate=STAGE/('Runtime-'+tag);candidate.mkdir();bundle=candidate
  result.update(uuid=tag,bundle=str(bundle));save()
  shutil.copy2(STAGE/'loader.img',bundle/'loader.img')
  commands=[command(launcher,ENGINE,bundle,tag,i) for i in range(1,a.boots+1)]
  for i,args in enumerate(commands,1):validate_command(args,launcher,ENGINE,bundle,tag,i);(STAGE/f'runtime-command-{i}.json').write_text(json.dumps(args,indent=2)+'\n')
  (STAGE/'config-visible.plist').write_bytes(plistlib.dumps(configuration(commands)))
  result.update(uuid=tag,bundle=str(bundle),configuration_sha256=sha(STAGE/'config-visible.plist'),loader_sha256=m['artifacts']['loader.img'],runtime_identity={key:value for name,path in (('engine',ENGINE),('launcher',launcher),('source_launcher',SOURCE_LAUNCHER)) for key,value in ((name,str(path)),(name+'_sha256',sha(path)))})
  env=dict(os.environ,DYLD_FRAMEWORK_PATH=str(FRAMEWORKS));version=subprocess.run([str(launcher),str(ENGINE),'--version'],env=env,capture_output=True,text=True,check=True,timeout=10);result['runtime_version']=version.stdout.strip();save()
  with serving(STAGE):
   for boot,args in enumerate(commands,1):
    data=bundle/f'boot-{boot}';data.mkdir()
    for suffix in ('.in','.out'):os.mkfifo(str(data/'monitor')+suffix,0o600)
    q=None
    with (STAGE/f'boot-{boot}-runtime.log').open('w') as log:
     p=subprocess.Popen(args,env=env,stdout=log,stderr=subprocess.STDOUT);processes.append(p)
     try:
      q=QmpPipe(data/'monitor');q.connect();q=AcknowledgedInput(q,data/'trace.log');evidence=exercise(q,data/'trace.log',STAGE,boot);assert evidence['passed'];result['boots'].append(evidence);save()
      print(f'PASS UTM runtime cold boot {boot}: {len(evidence["checks"])} interaction groups',flush=True)
     except BaseException:
      if q and p.poll() is None:
       try:capture_failure(q,STAGE,boot,p.pid)
       except Exception as error:result['failure_capture_error']=str(error)
      raise
     finally:
      if p.poll() is None:
       if q:
        try:q.send('quit')
        except Exception:pass
       try:p.wait(timeout=15)
       except subprocess.TimeoutExpired:
        p.terminate()
        try:p.wait(timeout=10)
        except subprocess.TimeoutExpired:p.kill();p.wait(timeout=10)
      if q:q.close()
      if (data/'trace.log').exists():(STAGE/f'boot-{boot}.log').write_bytes((data/'trace.log').read_bytes())
      result['process_cleanup'].append(dict(boot=boot,pid=p.pid,exited=p.poll() is not None,exit_code=p.returncode));save()
     assert p.returncode==0,(p.returncode,(STAGE/f'boot-{boot}-runtime.log').read_text()[-3000:])
  result['passed']=True
 except BaseException as error:result['error']=str(error);raise
 finally:
  try:
   if bundle:
    clean_bundle(STAGE,bundle,result['uuid'],processes);assert not registry_has(result['uuid']);result['disposable_fixture_deleted']=True
  except BaseException as error:result['passed']=False;result['cleanup_error']=str(error);raise
  finally:save()
if __name__=='__main__':main()
