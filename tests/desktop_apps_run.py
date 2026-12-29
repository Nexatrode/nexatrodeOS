#!/usr/bin/env python3
"""Boot only a new desktop-apps build with a blank GPT disk and fresh relay peer."""
import argparse, hashlib, json, os, sys
from pathlib import Path
import plistlib, shutil, subprocess, time, uuid
from utm_vault_key_storage import QmpPipe
from desktop_gpu_capture import capture
from desktop_display_config import configure_display
from desktop_boot_ready import gpu_boot_state, gpu_serial_ready, cpu_boot_readiness, qemu_process_has_vm_uuid, browser_frame_address_from_report
from desktop_apps_run_policy import hidden_mode_allowed, disposable_storage_reuse_allowed
ROOT=Path(__file__).resolve().parents[1]
CTL='/Applications/UTM.app/Contents/MacOS/utmctl'
def ctl(*args):return subprocess.run([CTL,*map(str,args)],capture_output=True,text=True,timeout=30)

def qemu_vm_started(tag):
    try:
        processes=subprocess.run(['ps','-axo','command='],capture_output=True,text=True,timeout=5)
    except subprocess.TimeoutExpired:
        return False
    return qemu_process_has_vm_uuid(tag,processes.stdout)

def start_vm(tag,hidden):
    try:
        result=ctl('start',*(['--hide'] if hidden else []),tag)
    except subprocess.TimeoutExpired:
        # UTM can time out its CLI response while QEMU has already started,
        # especially for a hidden HVF VM. Confirm the authoritative VM state
        # before failing so callers do not restore the loader under a live VM.
        deadline=time.monotonic()+75
        while time.monotonic()<deadline:
            try:
                state=ctl('status',tag)
            except subprocess.TimeoutExpired:
                # UTM's status RPC can remain blocked after its start request
                # timed out. The tagged QEMU process is sufficient evidence
                # to proceed to the QMP and guest-readiness checks.
                if qemu_vm_started(tag):
                    return
                time.sleep(.5)
                continue
            if state.returncode==0 and state.stdout.strip()=='started':
                return
            # UTM may return a transitional status after QEMU has already
            # spawned. The tagged QEMU process is authoritative here too;
            # continuing to poll the UTM RPC can time out while the guest is
            # already booting.
            if qemu_vm_started(tag):
                return
            if state.returncode==0 and state.stdout.strip()=='stopped':
                raise RuntimeError('UTM start timed out and the VM is stopped')
            time.sleep(.5)
        if qemu_vm_started(tag):
            return
        raise RuntimeError('UTM start timed out and VM state did not settle')
    assert result.returncode==0,result.stderr

def stop_vm(tag):
    try:
        result=ctl('stop',tag)
    except subprocess.TimeoutExpired:
        result=None
    if result is not None and result.returncode==0:
        return True
    # As with start, UTM may complete the state change but time out its CLI
    # reply. Only report stopped after checking UTM's authoritative state.
    for _ in range(3):
        try:
            state=ctl('status',tag)
        except subprocess.TimeoutExpired:
            continue
        if state.returncode==0 and state.stdout.strip()=='stopped':
            return True
        if state.returncode==0 and state.stdout.strip()=='started':
            try:ctl('stop',tag)
            except subprocess.TimeoutExpired:pass
    try:
        state=ctl('status',tag)
        return state.returncode==0 and state.stdout.strip()=='stopped'
    except subprocess.TimeoutExpired:
        return False

def atomic_copy(source,destination):
    """Replace a staged VM artifact only after its complete copy is on disk."""
    source=Path(source);destination=Path(destination)
    temporary=destination.with_name(destination.name+f'.refresh-{os.getpid()}')
    if temporary.exists() or temporary.is_symlink():temporary.unlink()
    shutil.copyfile(source,temporary)
    with temporary.open('rb') as copied:os.fsync(copied.fileno())
    os.replace(temporary,destination)

def atomic_write(destination,contents):
    destination=Path(destination)
    temporary=destination.with_name(destination.name+f'.restore-{os.getpid()}')
    if temporary.exists() or temporary.is_symlink():temporary.unlink()
    with temporary.open('xb') as restored:
        restored.write(contents);restored.flush();os.fsync(restored.fileno())
    os.replace(temporary,destination)


def configure_guest_memory(config_path, tag, memory_mib):
    """Apply the assembled kernel's RAM map to the stopped fixture."""
    old_config = config_path.read_bytes()
    cfg = plistlib.loads(old_config)
    if cfg['Information']['UUID'] != tag:
        raise ValueError('cannot change RAM for a different VM')
    if cfg['System']['MemorySize'] == memory_mib:
        return
    cfg['System']['MemorySize'] = memory_mib
    atomic_write(config_path, plistlib.dumps(cfg))
    try:
        reload_configuration(tag)
    except (OSError, subprocess.SubprocessError):
        atomic_write(config_path, old_config)
        raise


def reload_configuration(tag):
    subprocess.run(['/usr/bin/osascript', '-e', 'on run argv', '-e',
                    'tell application id "com.utmapp.UTM" to reload configuration of virtual machine id (item 1 of argv)',
                    '-e', 'end run', tag], check=True, timeout=35)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--guest',type=Path,required=True);p.add_argument('--template',type=Path,required=True);p.add_argument('--boot-only',action='store_true');p.add_argument('--boot-timeout',type=int,default=120,help='seconds to wait for guest readiness (large CapDL images may need longer)');p.add_argument('--profile-frozen-runtime',action='store_true',help='benchmark an archived disposable profiling runtime while its sources evolve');p.add_argument('--leave-running',action='store_true');p.add_argument('--reuse',action='store_true',help='update only this build stage’s recorded blank-data disposable VM in place');p.add_argument('--gpu-navigation',action='store_true');p.add_argument('--ladybird-storage-e2e',action='store_true',help='exercise JavaScript storage through enrollment, OS lock, and cold reboot using a disposable wrapped vault');p.add_argument('--ladybird-smoke-only',action='store_true',help='test Ladybird packaged navigation and HTTPS without SimpleX or wallet workload');p.add_argument('--ladybird-wasm-smoke',action='store_true',help='exercise upstream WebAssembly on a controlled HTTPS page in a disposable desktop VM');p.add_argument('--ladybird-cookie-smoke',action='store_true',help='exercise the actual desktop window adapter against controlled session-cookie fixtures');p.add_argument('--ladybird-cookie-stage',type=Path,help='opt-in CookieJar candidate stage used only by --ladybird-cookie-smoke');p.add_argument('--boot-hidden',action='store_true',help='run only automated QMP checks in a background disposable VM; no visible interaction');p.add_argument('--native-input-probe',action='store_true',help='display-only agent mouse bypass and host event trace in this disposable VM');p.add_argument('--gpu-command-trace',action='store_true',help='timestamped GPU command/fence diagnostics in this disposable VM; never input events');p.add_argument('--vault-mib',type=int,choices=(64,128,256),default=64,help='size of a fresh disposable vault disk; never resize an existing vault');a=p.parse_args()
    guest=a.guest.resolve();assert guest.is_relative_to(ROOT/'build/desktop-apps')
    m=json.loads((guest/'build.json').read_text());assert m['saved_data_used'] is False and m['development_storage_key'] is not bool(m.get('wrapped_session'))
    assert hashlib.sha256((guest/'loader.img').read_bytes()).hexdigest()==m['loader_sha256']
    composer_sdk=m.get('composer_sdk')
    assert isinstance(composer_sdk,dict),'composer SDK provenance is missing'
    sdk_root=Path(composer_sdk['path']);sdk_config=sdk_root/'board/qemu_virt_aarch64_el1/smp-debug/include/kernel/gen_config.json';sdk_init=sdk_root/'board/qemu_virt_aarch64_el1/smp-debug/elf/initialiser.elf'
    assert hashlib.sha256(sdk_config.read_bytes()).hexdigest()==composer_sdk['config_sha256'],'composer SDK config changed'
    assert hashlib.sha256(sdk_init.read_bytes()).hexdigest()==composer_sdk['initializer_sha256'],'composer SDK initializer changed'
    assert int(json.loads(sdk_config.read_text())['ROOT_CNODE_SIZE_BITS'])==composer_sdk['root_cnode_size_bits'],'composer SDK CNode provenance mismatch'
    if a.profile_frozen_runtime:
        assert guest.name=='maps-import-profile' and (guest/'.disposable-build').is_file() and a.boot_only
        assert hashlib.sha256((guest/'profile-baseline-runtime/loader.img').read_bytes()).hexdigest()==m['loader_sha256']
        snapshot=json.loads((guest/'profile-baseline-runtime/source-snapshot.json').read_text())
        assert snapshot and all(hashlib.sha256((guest/'profile-baseline-runtime'/Path(n).name).read_bytes()).hexdigest()==h for n,h in snapshot.items())
        assert all(hashlib.sha256((guest/n).read_bytes()).hexdigest()==h for n,h in m['artifacts'].items())
    else:
        for path,h in m['sources'].items():assert hashlib.sha256((ROOT/path).read_bytes()).hexdigest()==h,path
    if a.ladybird_smoke_only:assert m.get('ladybird') and not m.get('saved_data_used'),'Ladybird smoke-only requires a fresh disposable native-browser profile'
    if a.ladybird_wasm_smoke:assert a.ladybird_smoke_only and m.get('ladybird') and not m.get('saved_data_used'),'desktop Wasm smoke requires a fresh Ladybird smoke-only image'
    cookie_stage=None
    if a.ladybird_cookie_smoke:
        assert a.ladybird_smoke_only and m.get('ladybird') and not m.get('saved_data_used'),'desktop cookie smoke requires a fresh Ladybird smoke-only image'
        assert a.ladybird_cookie_stage,'desktop cookie smoke requires its candidate build stage'
        cookie_stage=a.ladybird_cookie_stage.resolve()
        assert cookie_stage.is_relative_to(ROOT/'build') and (cookie_stage/'build.json').is_file()
        cookie_manifest=json.loads((cookie_stage/'build.json').read_text())
        cookie_profile=cookie_manifest.get('cookie_profile',{})
        assert cookie_profile.get('document_cookie') and cookie_profile.get('same_site_context_validation')
        assert cookie_profile.get('saved_data_used') is False
        for name in ('ladybird_desktop.elf','https-worker.elf'):
            assert hashlib.sha256((cookie_stage/name).read_bytes()).hexdigest()==cookie_manifest['artifacts'][name]
    elif a.ladybird_cookie_stage:
        raise ValueError('--ladybird-cookie-stage is only valid with --ladybird-cookie-smoke')
    if a.boot_hidden:assert hidden_mode_allowed(m,boot_only=a.boot_only,ladybird_storage_e2e=a.ladybird_storage_e2e,ladybird_smoke_only=a.ladybird_smoke_only),'hidden app input requires a fresh native Ladybird profile'
    if a.ladybird_storage_e2e:
        assert not a.boot_only
        assert m.get('ladybird') and m.get('ladybird_storage') and m.get('wrapped_session'),'Ladybird storage E2E needs the wrapped Ladybird storage build'
    state=plistlib.loads(subprocess.check_output(['ioreg','-n','Root','-d','1','-a'],timeout=10));state=[state] if isinstance(state,dict) else state
    if not a.boot_hidden:
        assert not any(u.get('CGSSessionScreenIsLocked',False) for row in state for u in row.get('IOConsoleUsers',[])),'Mac must be unlocked'
    os.umask(0o077);old_loader=old_manifest=old_config=None
    if a.reuse:
        assert not a.profile_frozen_runtime, 'reuse cannot run against the frozen profiling snapshot'
        prior_path=guest/'session.json';assert prior_path.is_file(),'this build stage has no recorded disposable VM'
        prior=json.loads(prior_path.read_text());tag=prior['uuid'];bundle=Path(prior['bundle']).resolve()
        assert prior.get('saved_data_used') is False and bundle.parent==guest and bundle.name=='Desktop-Apps-'+tag[:8]+'.utm'
        if a.ladybird_storage_e2e:
            assert disposable_storage_reuse_allowed(prior,m), 'storage E2E reuse requires an unpassed disposable Ladybird storage VM'
        data=bundle/'Data';assert data.is_dir() and not data.is_symlink()
        disk=data/'blank.img';loader=data/'loader.img';disk_manifest=data/'build-manifest.json';config_path=bundle/'config.plist'
        assert disk.is_file() and not disk.is_symlink() and disk.stat().st_size==a.vault_mib*1024*1024
        assert loader.is_file() and not loader.is_symlink() and disk_manifest.is_file() and not disk_manifest.is_symlink()
        installed=json.loads(disk_manifest.read_text())
        compatible=('apps','browser','ladybird','maps','virgl','desktop_resize','wrapped_session','map_storage','ladybird_storage','resolution','saved_data_used','development_storage_key')
        assert installed.get('saved_data_used') is False and all(installed.get(k)==m.get(k) for k in compatible),'refuse cross-profile or personal-data VM reuse'
        cfg=plistlib.loads(config_path.read_bytes());assert cfg['Information']['UUID']==tag and cfg['System']['CPUCount']==4 and cfg['QEMU']['Hypervisor'] is True
        assert cfg['Network']==[] and len(cfg['Drive'])==(2 if m.get('map_storage') else 1) and cfg['Drive'][0]['ImageName']=='blank.img'
        current=ctl('status',tag);assert current.returncode==0,current.stderr
        if current.stdout.strip()!='stopped':
            result=ctl('stop',tag);assert result.returncode==0,result.stderr
            deadline=time.monotonic()+60
            while time.monotonic()<deadline and ctl('status',tag).stdout.strip()!='stopped':time.sleep(.25)
            assert ctl('status',tag).stdout.strip()=='stopped','cannot replace the loader until the existing VM is stopped'
        old_loader=loader.read_bytes();old_manifest=disk_manifest.read_bytes();old_config=config_path.read_bytes()
    else:
        assert not (guest/'session.json').exists(),'use --reuse for this build stage’s recorded VM'
        tag=str(uuid.uuid4()).upper();bundle=guest/('Desktop-Apps-'+tag[:8]+'.utm');data=bundle/'Data';data.mkdir(parents=True)
        cfg=plistlib.loads(a.template.read_bytes())
    change_memory = cfg['System']['MemorySize'] != m.get('guest_memory_mib', 2048)
    cfg['System']['MemorySize'] = m.get('guest_memory_mib', 2048)
    assert cfg['System']['CPUCount']==4 and cfg['QEMU']['Hypervisor'] is True
    assert cfg['Network']==[] and len(cfg['Drive'])==(2 if a.reuse and m.get('map_storage') else 1)
    cfg['Information'].update(UUID=tag,Name=('NexatrodeOS Desktop Trio — Disposable ' if m.get('browser') else 'NexatrodeOS Apps — Disposable ')+tag[:8]);cfg['Serial']=[];cfg['Sharing'].update(ClipboardSharing=False,DirectoryShareMode='None');cfg['QEMU']['DebugLog']=False
    cfg['Information']['Notes']='Disposable desktop fixture. Blank test disk; no saved wallet or chats imported.'
    if m.get('virgl'):
        cfg['Display'][0]['Hardware']='virtio-gpu-gl-device'
        cfg['Information']['Name']='NexatrodeOS GPU Desktop — Disposable '+tag[:8]
        assert a.boot_only or a.gpu_navigation or a.ladybird_storage_e2e or a.ladybird_smoke_only or m.get('gpu_verify'),'pixel tests require a diagnostic readback build'
    if m.get('desktop_resize'):assert a.boot_only or a.ladybird_storage_e2e or a.ladybird_smoke_only,'fixed-coordinate app tests do not exercise desktop resize'
    if a.gpu_navigation:assert m.get('virgl'),'GPU navigation requires a GPU image'
    # UTM's generated accelerated profiles also require this bounded-machine
    # option and disable the SPICE mouse agent so tablet events remain native.
    # Keep these exact exceptions: the reused bundle must not smuggle arbitrary
    # QEMU arguments into a disposable image refresh.
    allowed=('-global virtio-','-device loader,','-device virtio-','-netdev user,id=net0',
             '-machine highmem-ecam=off','-spice agent-mouse=off')
    opts=cfg['QEMU']['AdditionalArguments']
    if a.reuse:
        opts[:]=[x for x in opts if not x.startswith(('-serial file:','-qmp pipe:','-msg timestamp=on','-D ','-d trace:'))]
    assert all(x.startswith(allowed) for x in opts)
    assert sum(x.startswith('-device loader,') for x in opts)==1
    if not a.reuse:
        old=cfg['Drive'][0]['Identifier'];drive=str(uuid.uuid4()).upper();cfg['Drive'][0].update(Identifier=drive,ImageName='blank.img')
    for i,v in enumerate(opts):
        if v.startswith('-device loader,'):opts[i]=f'-device loader,file={data}/loader.img,addr=0x70000000,cpu-num=0'
        elif not a.reuse and v.startswith('-device virtio-blk-device,'):opts[i]=v.replace(old,drive)
        elif not a.reuse and v.startswith('-netdev user,id=net0'):opts[i]='-netdev user,id=net0'
    configure_display(cfg,opts,m)
    if not a.reuse:
        shutil.copyfile(guest/'loader.img',data/'loader.img')
        shutil.copyfile(guest/'build.json',data/'build-manifest.json')
    else:
        # Refresh the loader referenced by the existing UTM bundle, not just
        # the candidate stage. Keep atomic old/new files so an interrupted
        # replacement cannot leave a partial loader or manifest behind.
        atomic_copy(guest/'loader.img',data/'loader.img')
        atomic_copy(guest/'build.json',data/'build-manifest.json')
    if (guest/'runtime.json').is_file():shutil.copyfile(guest/'runtime.json',data/'runtime.json')
    if not a.reuse:
        with (data/'blank.img').open('wb') as f:f.truncate(a.vault_mib*1024*1024)
        subprocess.run(['sgdisk','--clear','--new=1:2048:0','--typecode=1:0700',str(data/'blank.img')],check=True,stdout=subprocess.DEVNULL)
    elif a.ladybird_storage_e2e:
        # Storage E2E must enroll against a clean vault every run. Reuse only
        # the UTM bundle identity; its explicitly disposable blank disk is
        # recreated after the provenance and unpassed-session checks above.
        with (data/'blank.img').open('wb') as f:f.truncate(a.vault_mib*1024*1024)
        subprocess.run(['sgdisk','--clear','--new=1:2048:0','--typecode=1:0700',str(data/'blank.img')],check=True,stdout=subprocess.DEVNULL)
    if m.get('map_storage'):
        from map_storage_fixture import configure
        configure(guest,data,cfg,m,reuse=a.reuse)
    trace=data/'trace.log';mp=data/'monitor'
    if a.reuse:
        assert not trace.is_symlink(),'refuse to truncate a redirected serial log'
        trace.write_text('')
    for suffix in ('.in','.out'):
        pipe=Path(str(mp)+suffix)
        if pipe.exists():
            assert pipe.is_fifo(),'refuse to replace a non-pipe QMP path'
            pipe.unlink()
        os.mkfifo(str(pipe),0o600)
    opts.extend(['-serial file:'+str(trace),'-qmp pipe:'+str(mp)])
    assert not (a.native_input_probe and a.gpu_command_trace),'use one bounded trace at a time'
    if a.gpu_command_trace:
        assert m.get('virgl')
        opts.extend(['-msg timestamp=on','-D '+str(data/'gpu-command.trace'),'-d trace:virtio_gpu_fence_*,trace:virtio_gpu_cmd_suspended,trace:virtio_gpu_cmd_ctx_submit,trace:virtio_gpu_cmd_set_scanout,trace:virtio_gpu_cmd_res_flush,trace:qemu_spice_gl_*'])
    if a.native_input_probe:
        assert m.get('desktop_resize')
        opts.extend(['-D '+str(data/'native-input.trace'),'-d trace:input_event_*'])
    (bundle/'config.plist').write_bytes(plistlib.dumps(cfg));monitor=QmpPipe(mp)
    if a.reuse and change_memory:
        reload_configuration(tag)
    session={'uuid':tag,'bundle':str(bundle),'saved_data_used':False,'test_passed':False,
             'validation_scope':'boot only; native input not checked' if a.boot_only else 'automated QMP app input',
             'profile_frozen_runtime':a.profile_frozen_runtime,'native_input_trace':a.native_input_probe,'gpu_command_trace':a.gpu_command_trace,'loader_sha256':m['loader_sha256'],'gpu_verify':m.get('gpu_verify',False),'reused_existing_vm':a.reuse};(guest/'session.json').write_text(json.dumps(session,indent=2)+'\n')
    registered=started=success=False;fixture_context=None
    try:
        cookie_fixture_origin=None;cookie_log_offset=0
        if a.ladybird_wasm_smoke:
            sys.path.insert(0,str(ROOT/'experiments/ladybird-native-sites'))
            from fixture_server import serving
            fixture_stage=ROOT/'build/ladybird-native-sites'
            fixture_context=serving(fixture_stage);fixture_cfg=fixture_context.__enter__()
            cookie_fixture_origin=f"https://10.0.2.2:{fixture_cfg['good_port']}"
        elif a.ladybird_cookie_smoke:
            sys.path.insert(0,str(ROOT/'experiments/ladybird-native-sites'))
            from fixture_server import serving
            fixture_context=serving(cookie_stage);fixture_cfg=fixture_context.__enter__()
            cookie_fixture_origin=f"https://10.0.2.2:{fixture_cfg['good_port']}"
            request_log=cookie_stage/'requests.jsonl'
            cookie_log_offset=request_log.stat().st_size if request_log.exists() else 0
        elif a.ladybird_storage_e2e:
            sys.path.insert(0,str(ROOT/'experiments/ladybird-native-network-next'))
            sys.path.insert(0,str(ROOT/'experiments/ladybird-native-fragments'))
            from desktop_ladybird_storage_input import storage_fixture_stage
            from net_fixture_server import serving
            fixture_context=serving(storage_fixture_stage(),trusted_secondary=True);fixture_context.__enter__()
        print('Disposable desktop apps VM '+tag,flush=True)
        if a.reuse and a.boot_hidden:
            # Reuse has already confirmed this UUID through `utmctl status`.
            # Reopening UTM and polling `utmctl list` can hang when the host
            # session is locked, even though the VM remains controllable.
            registered=True
        else:
            subprocess.run(['open','-g','-a','UTM',str(bundle)],check=True)
            end=time.monotonic()+45
            while time.monotonic()<end:
                try:
                    rows=ctl('list').stdout.splitlines()
                except subprocess.TimeoutExpired:
                    if a.reuse:
                        state=ctl('status',tag)
                        registered=state.returncode==0
                        if registered:break
                    raise
                if any(tag in row and 'stopped'in row for row in rows):registered=True;break
                time.sleep(.25)
            if not registered:raise RuntimeError('VM did not register')
        start_vm(tag,a.boot_hidden);started=True;monitor.connect()
        browser_frame=(browser_frame_address_from_report(guest/'report.txt')
                       if m.get('browser') and not m.get('virgl') else None)
        next_cpu_shared_probe=0.0;next_gpu_probe=0.0;last_gpu_probe_error=None
        end=time.monotonic()+a.boot_timeout
        while time.monotonic()<end:
            text=trace.read_text(errors='replace') if trace.exists() else ''
            if any(s in text for s in ('MON|ERROR','panicked at','VMFault','Data Abort','Prefetch Abort','DESKTOP_GPU|FAIL|','DISPLAY_AGENT|FAIL|')):raise RuntimeError(text[-4500:])
            if m.get('virgl'):
                # Avoid QMP pmemsave probes while CapDL and the GPU device are
                # still starting. Those snapshots can block a busy guest and
                # time out the monitor before it reaches its own ready state.
                now=time.monotonic()
                if gpu_serial_ready(text) and now>=next_gpu_probe:
                    try:
                        state=gpu_boot_state(monitor,data,m.get('wrapped_session',False))
                    except RuntimeError as error:
                        if 'QMP command timed out' not in str(error):raise
                        # A slow guest may miss one snapshot while loading. Keep
                        # watching serial readiness and retry after a short gap.
                        last_gpu_probe_error=str(error)
                        next_gpu_probe=now+2.0
                    else:
                        if state['ready']:
                            session['boot_readiness']=state
                            break
                        next_gpu_probe=now+.5
            else:
                if cpu_boot_readiness(None,data,text,m.get('browser',False),browser_frame):
                    session['boot_readiness']={'source':'serial-ready','browser':m.get('browser',False)}
                    break
                now=time.monotonic()
                if now>=next_cpu_shared_probe:
                    state=cpu_boot_readiness(monitor,data,'',m.get('browser',False),browser_frame)
                    next_cpu_shared_probe=now+1.0
                    if state:
                        session['boot_readiness']=state
                        break
            time.sleep(.2)
        else:
            detail=('; last GPU readiness probe: '+last_gpu_probe_error
                    if last_gpu_probe_error else '')
            raise RuntimeError('boot timeout'+detail+': '+text[-4500:])
        time.sleep(1)
        if (not m.get('virgl') or m.get('gpu_verify')) and not a.ladybird_cookie_smoke:
            capture(monitor,data/'initial.ppm',m.get('gpu_verify',False));shutil.copyfile(data/'initial.ppm',guest/'initial.ppm');subprocess.run(['magick',str(guest/'initial.ppm'),str(guest/'initial.png')],check=True)
        if a.ladybird_storage_e2e:
            from desktop_ladybird_storage_input import exercise
            exercise(monitor,trace,data,guest)
        elif a.gpu_navigation:
            from desktop_gpu_navigation import exercise
            exercise(monitor,trace,data,guest,m.get('gpu_verify',False))
        elif not a.boot_only:
            from desktop_apps_input import exercise
            exercise(monitor,trace,data,guest,browser=m.get('browser',False),ladybird=m.get('ladybird',False),gpu=m.get('gpu_verify',False),ladybird_smoke_only=a.ladybird_smoke_only,ladybird_wasm_smoke=a.ladybird_wasm_smoke,ladybird_cookie_smoke=a.ladybird_cookie_smoke,cookie_fixture_origin=cookie_fixture_origin,app_count=len(m.get('apps',[])) or 3)
        if a.ladybird_cookie_smoke:
            rows=[json.loads(line) for line in (cookie_stage/'requests.jsonl').read_text()[cookie_log_offset:].splitlines()]
            def cookies_for(path):
                matching=[row for row in rows if row['path'].split('?',1)[0]==path]
                assert len(matching)==1,(path,matching)
                return set(item.strip() for item in (matching[0].get('cookie') or '').split(';') if item.strip())
            assert {'server=visible','script=written','secret=hidden'}<=cookies_for('/cookie-resource.js'),rows
            assert {'resource=returned','server=visible','script=written','secret=hidden'}<=cookies_for('/cookie-return.html'),rows
            report=json.loads((guest/'validation.json').read_text())
            report['server_cookie_headers_verified']=True
            report['cookie_headers']={
                '/cookie-resource.js':sorted(cookies_for('/cookie-resource.js')),
                '/cookie-return.html':sorted(cookies_for('/cookie-return.html')),
            }
            (guest/'validation.json').write_text(json.dumps(report,indent=2)+'\n')
        if (guest/'validation.json').is_file() and not a.boot_only and not a.gpu_navigation:
            validation=json.loads((guest/'validation.json').read_text())
            session['wallet_full_sync_completed']=validation.get('wallet_full_sync_completed',False)
        success=True;session['test_passed']=True;(guest/'session.json').write_text(json.dumps(session,indent=2)+'\n')
    except BaseException:
        if started:
            try:
                monitor.send('screendump',{'filename':str(data/'failed.ppm')});shutil.copyfile(data/'failed.ppm',guest/'failed.ppm')
                subprocess.run(['magick',str(guest/'failed.ppm'),str(guest/'failed.png')],check=True)
            except Exception:pass
        raise
    finally:
        monitor.close()
        if fixture_context is not None:fixture_context.__exit__(None,None,None)
        if trace.exists():shutil.copyfile(trace,guest/'serial.log')
        vm_stopped=not started
        if not(a.leave_running and success):
            if started:vm_stopped=stop_vm(tag)
            if registered and not a.reuse and vm_stopped:ctl('delete',tag)
        if a.reuse and not success:
            if started and not vm_stopped:vm_stopped=stop_vm(tag)
            if old_loader is not None and vm_stopped:
                atomic_write(data/'loader.img',old_loader)
                atomic_write(data/'build-manifest.json',old_manifest)
                atomic_write(bundle/'config.plist',old_config)
            elif old_loader is not None:
                print('Cleanup deferred: disposable VM is still running; loader was left untouched',flush=True)
        if success:print('Desktop app test passed'+('; VM left running' if a.leave_running else ''),flush=True)
if __name__=='__main__':main()
