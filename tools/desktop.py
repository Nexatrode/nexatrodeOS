#!/usr/bin/env python3
"""Canonical entry point for the disposable ARM64 NexatrodeOS desktop in UTM.

Default unified profile (platforms/utm-desktop.json): four vCPUs, 2x VirGL +
dynamic resize, CNode-18 composer SDK, passphrase-wrapped OS session lock,
SimpleX, NexaWal, experimental bounded native Ladybird (with encrypted
localStorage + persistent cookies), offline Maps, and trusted Files picker.
NetSurf remains available via the explicit --netsurf fallback flag.
Never imports a regular VM disk, saved personal data, or an installation key.
"""
import argparse
import atexit
import hashlib
import json
import os
from pathlib import Path
import plistlib
import shutil
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
PROFILE = ROOT / 'platforms/utm-desktop.json'
DEFAULT_CNODE18_SDK = ROOT / 'build/mobile-browser/ladybird-sdk-cnode18-4e/microkit/release/microkit-sdk-2.3.1'
CTL = '/Applications/UTM.app/Contents/MacOS/utmctl'
_awake_assertion = None
sys.path.insert(0, str(ROOT / 'tests'))
sys.path.insert(0, str(ROOT / 'experiments/desktop-apps'))


def run(*args):
    subprocess.run([str(a) for a in args], cwd=ROOT, check=True)


def _release_awake_assertion():
    global _awake_assertion
    if _awake_assertion is None:
        return
    if _awake_assertion.poll() is None:
        _awake_assertion.terminate()
        try:
            _awake_assertion.wait(timeout=2)
        except subprocess.TimeoutExpired:
            _awake_assertion.kill()
            _awake_assertion.wait(timeout=2)
    _awake_assertion = None


def hold_host_awake_for_check():
    """Keep macOS from idle-locking during long live UTM validation."""
    global _awake_assertion
    if sys.platform != 'darwin':
        return
    if _awake_assertion is not None and _awake_assertion.poll() is None:
        return
    caffeinate = Path('/usr/bin/caffeinate')
    if not caffeinate.is_file():
        raise ValueError('macOS caffeinate is required to keep the host awake during live UTM checks')
    _awake_assertion = subprocess.Popen(
        [str(caffeinate), '-d', '-i', '-u', '-t', '3600'],
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    atexit.register(_release_awake_assertion)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def built(guest):
    guest = guest.resolve()
    if not guest.is_relative_to(ROOT / 'build/desktop-apps'):
        raise ValueError('use a worktree build/desktop-apps directory')
    if not (guest / '.disposable-build').is_file():
        raise ValueError('not a disposable desktop build')
    manifest = json.loads((guest / 'build.json').read_text())
    if (manifest['saved_data_used'] or manifest['development_storage_key'] == bool(manifest.get('wrapped_session')) or
            not all(manifest.get(k) for k in ('browser', 'virgl', 'desktop_resize'))):
        raise ValueError('not the current disposable desktop GPU/resize profile')
    if manifest.get('ladybird') and int(manifest.get('composer_sdk', {}).get('root_cnode_size_bits', 0)) < 18:
        raise ValueError('Ladybird desktop requires a CNode-18 composer SDK')
    if digest(guest / 'loader.img') != manifest['loader_sha256']:
        raise ValueError('loader differs from build manifest')
    if (digest(guest / 'desktop-apps.system') != manifest['system_sha256'] or
            digest(guest / 'runtime.json') != manifest['runtime_sha256']):
        raise ValueError('system or runtime inventory differs from build manifest')
    for path, expected in manifest['sources'].items():
        if digest(ROOT / path) != expected:
            raise ValueError('source changed since build: ' + path)
    from runtime_manifest import inventory
    actual = inventory(
        guest / 'desktop-apps.system',
        maps=manifest.get('maps', False),
        locked=manifest.get('wrapped_session', False),
    )
    if actual != json.loads((guest / 'runtime.json').read_text()):
        raise ValueError('runtime inventory differs from the assembled system')
    return guest, manifest, actual


def session(guest, *, installed=True):
    guest, manifest, runtime = built(guest)
    state = json.loads((guest / 'session.json').read_text())
    bundle = Path(state['bundle']).resolve()
    if state['saved_data_used'] or bundle.parent != guest or not bundle.name.startswith('Desktop-Apps-'):
        raise ValueError("not this build directory's disposable VM")
    config = plistlib.loads((bundle / 'config.plist').read_bytes())
    if config['Information']['UUID'] != state['uuid'] or len(config['Drive']) != (2 if manifest.get('map_storage') else 1):
        raise ValueError('VM identity or drive count changed')
    if config['Drive'][0].get('ImageName') != 'blank.img':
        raise ValueError('only the fixture blank.img drive is allowed')
    if manifest.get('map_storage') and (not manifest.get('maps') or config['Drive'][1].get('ImageName') != 'maps.img'):
        raise ValueError('the extra disposable drive must be the public maps.img')
    # Never follow a disk/image link out into an installation or another VM.
    data = bundle / 'Data'
    if (data / 'build-manifest.json').is_file():
        deployed_format = json.loads((data / 'build-manifest.json').read_text())
        if any(bool(deployed_format.get(k)) != bool(manifest.get(k)) for k in (
            'wrapped_session', 'ladybird', 'ladybird_storage',
            'map_storage', 'map_import', 'map_files', 'map_large_import',
        )):
            raise ValueError('use a fresh disposable VM for a different vault/key format or map format')
    if not data.resolve().is_relative_to(bundle):
        raise ValueError('disposable VM data directory must stay inside its bundle')
    if any((data / n).is_symlink() for n in ('blank.img', 'loader.img', *(['maps.img'] if manifest.get('map_storage') else []))):
        raise ValueError('disposable drive/loader must not be symbolic links')
    if config['System']['CPUCount'] != 4 or not config['QEMU']['Hypervisor']:
        raise ValueError('expected four-vCPU accelerated UTM')
    if installed:
        if config['System']['MemorySize'] != manifest.get('guest_memory_mib', 2048):
            raise ValueError('VM RAM differs from the assembled kernel memory map')
        deployed = json.loads((data / 'build-manifest.json').read_text())
        if deployed != manifest or state['loader_sha256'] != manifest['loader_sha256'] or digest(data / 'loader.img') != manifest['loader_sha256']:
            raise ValueError('running fixture needs this build installed first')
    return guest, manifest, runtime, state, data


def ensure_retina_viewport(q, data, uuid_str, wrapped_session=False, desktop_resize=True):
    from desktop_boot_ready import gpu_boot_state
    if desktop_resize:
        end_agent = time.monotonic() + 60
        while time.monotonic() < end_agent:
            trace = (data / 'trace.log').read_text(errors='replace') if (data / 'trace.log').exists() else ''
            if 'DISPLAY_AGENT|READY|' in trace:
                break
            time.sleep(.2)
    status = gpu_boot_state(q, data, wrapped_session)
    if status.get('gpu') and status['gpu'][9] >= 2444 and status['gpu'][10] >= 1560:
        return status
    short_id = uuid_str.split('-')[0]
    subprocess.run([
        'osascript', '-e',
        f'tell application "UTM" to set bounds of (first window whose name contains "{short_id}") to {{0, 26, 1280, 866}}',
    ], capture_output=True, text=True, timeout=10)
    end = time.monotonic() + 30
    while time.monotonic() < end:
        status = gpu_boot_state(q, data, wrapped_session)
        if status.get('gpu') and status['gpu'][9] >= 2444 and status['gpu'][10] >= 1560 and status['ready']:
            time.sleep(1.0)
            return gpu_boot_state(q, data, wrapped_session)
        time.sleep(.2)
    raise RuntimeError(f'UTM viewport did not settle to Retina >=2444x1560: {status.get("gpu")}')


def install(guest, background=False, reset_disk=False):
    guest, manifest, runtime, state, data = session(guest, installed=False)
    from desktop_gpu_motion import MotionQmp, host_locked
    if host_locked() and not background:
        raise ValueError('unlock the Mac before installing in disposable UTM')
    # Stop only the UUID and bundle verified above; never rebuild or replace its
    # disk unless --reset-disk is explicitly requested on this verified disposable fixture.
    cur_status = subprocess.run([CTL, 'status', state['uuid']], capture_output=True, text=True, check=True, timeout=30).stdout.strip()
    if cur_status != 'stopped':
        run(CTL, 'stop', state['uuid'], '--force')
    stopped = subprocess.run([CTL, 'status', state['uuid']], capture_output=True, text=True, check=True, timeout=30)
    if stopped.stdout.strip() != 'stopped':
        raise RuntimeError('UTM did not confirm this disposable VM stopped; loader was not changed')
    from desktop_apps_run import configure_guest_memory
    configure_guest_memory(data.parent / 'config.plist', state['uuid'], manifest.get('guest_memory_mib', 2048))
    state.update(test_passed=False, validation_scope='new build installed; checks pending')
    state.pop('boot_readiness', None)
    (guest / 'session.json').write_text(json.dumps(state, indent=2) + '\n')
    if reset_disk:
        if manifest.get('saved_data_used') is not False or state.get('saved_data_used') is not False:
            raise ValueError('--reset-disk is only allowed for a verified disposable fixture with saved_data_used=False')
        with (data / 'blank.img').open('wb') as f:
            f.truncate(64 * 1024 * 1024)
        subprocess.run(
            ['sgdisk', '--clear', '--new=1:2048:0', '--typecode=1:0700', str(data / 'blank.img')],
            check=True, stdout=subprocess.DEVNULL,
        )
        if (guest / 'maps.img').is_file():
            shutil.copyfile(guest / 'maps.img', data / 'maps.img')
        shutil.rmtree(data / 'peer', ignore_errors=True)
        if (data / 'trace.log').exists():
            (data / 'trace.log').write_text('')
    shutil.copyfile(guest / 'loader.img', data / 'loader.img')
    shutil.copyfile(guest / 'build.json', data / 'build-manifest.json')
    shutil.copyfile(guest / 'runtime.json', data / 'runtime.json')
    if (data / 'trace.log').is_file():
        (data / 'trace.log').write_text('')
    state.update(loader_sha256=manifest['loader_sha256'], gpu_verify=manifest['gpu_verify'])
    (guest / 'session.json').write_text(json.dumps(state, indent=2) + '\n')
    from desktop_apps_run import start_vm
    start_vm(state['uuid'], background)
    from desktop_boot_ready import boot_readiness_timeout_seconds, gpu_boot_state, locked_boot_serial_ready

    def record_locked_boot():
        state['boot_readiness'] = {
            'scope': 'locked-screen-and-gpu-frames',
            'apps_started': False,
            'apps_pending_unlock': True,
        }
        state['validation_scope'] = 'locked desktop boot and GPU frames; app checks pending unlock'
        (guest / 'session.json').write_text(json.dumps(state, indent=2) + '\n')
        print('PASS disposable desktop locked boot/GPU readiness; app checks remain pending unlock:', state['uuid'], flush=True)

    q = MotionQmp(data / 'monitor')
    try:
        # A first wrapped boot scrubs roughly 1 GiB of app pages before its
        # locked GPU frame appears. Give that security work a longer bound;
        # the ordinary desktop boot retains the shorter startup deadline.
        end = time.monotonic() + boot_readiness_timeout_seconds(manifest.get('wrapped_session', False))
        # Defer QMP memory reads until CapDL initialization has yielded.
        while time.monotonic() < end:
            trace = (data / 'trace.log').read_text(errors='replace') if (data / 'trace.log').exists() else ''
            if any(x in trace for x in ('DESKTOP_GPU|FAIL|', 'DISPLAY_AGENT|FAIL|', 'VMFault', 'MON|ERROR', 'panicked at')):
                raise RuntimeError('guest fault during boot: ' + trace[-2000:])
            if background and manifest.get('wrapped_session') and locked_boot_serial_ready(trace):
                record_locked_boot()
                return
            if 'DESKTOP_GPU|READY|' in trace or 'DESKTOP_GPU|frame=' in trace:
                # A locked wrapped guest may publish GPU readiness before the
                # compositor's first frame and lock-complete markers. Keep
                # reading serial in that case; QMP readback can stall while the
                # lock screen is active, and no app UI is available to probe.
                if background and manifest.get('wrapped_session'):
                    time.sleep(.2)
                    continue
                q.connect()
                break
            time.sleep(.2)
        else:
            raise RuntimeError('boot did not reach GPU initialization')
        while time.monotonic() < end:
            status = gpu_boot_state(q, data, manifest.get('wrapped_session', False))
            if status['ready']:
                ensure_retina_viewport(q, data, state['uuid'], manifest.get('wrapped_session', False))
                print('PASS disposable desktop boot:', state['uuid'], flush=True)
                return
            time.sleep(.2)
        raise RuntimeError('desktop frontends or GPU did not become ready')
    finally:
        q.close()


def launch(guest, template, keep_running=False, background=False):
    guest, _, _ = built(guest)
    if (guest / 'session.json').exists():
        raise ValueError('this build already has a VM session; use install instead of creating another VM')
    command = [sys.executable, ROOT / 'tests/desktop_apps_run.py', '--guest', guest,
               '--template', template, '--boot-only']
    if background:
        command.append('--boot-hidden')
    if keep_running:
        command.append('--leave-running')
    run(*command)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest='action', required=True)
    b = sub.add_parser('build', help='build the canonical 2x unified 4-app + Files + wrapped-lock GPU/resize profile')
    for name in ('inputs', 'storage', 'shell-base', 'composer', 'output'):
        b.add_argument('--' + name, type=Path, required=True)
    b.add_argument('--composer-sdk', type=Path, help='CNode-18 Microkit SDK for Ladybird composition')
    b.add_argument('--ladybird-storage-stage', type=Path, help='verified vault-backed Ladybird storage stage')
    b.add_argument('--ladybird-workers', action='store_true', help='include the opt-in Ladybird dedicated-worker candidate')
    b.add_argument('--netsurf', action='store_true', help='explicit fallback to windowed NetSurf instead of Ladybird')
    b.add_argument('--unlocked', action='store_true', help='explicit fallback to development-key unlocked session')
    b.add_argument('--three-app', action='store_true', help='explicit fallback to three-app desktop without Maps/Files')
    b.add_argument('--maps', action='store_true', help='enable fourth offline Maps window (enabled by default unless --three-app)')
    b.add_argument('--map-storage', action='store_true', help='two public offline regions on a separate disposable Maps disk')
    b.add_argument('--map-import', action='store_true', help='local region import/update format')
    b.add_argument('--map-files', action='store_true', help='trusted selected-file picker with public sample files')
    b.add_argument('--map-files-fixture', action='store_true', help='seed disposable public sample packs in Files')
    b.add_argument('--ladybird-storage', action='store_true', help='encrypted Ladybird origin/cookie storage in wrapped session')
    b.add_argument('--resume', action='store_true', help='rebuild a marked disposable staging directory; no VM/disk changes')
    b.add_argument('--diagnostic', action='store_true', help='GPU readback/pixel checks; slower than the normal image')
    b.add_argument('--locked', action='store_true', help='passphrase-wrapped session (enabled by default unless --unlocked)')
    b.add_argument('--idle-ms', type=int, default=60000)
    for action in ('inspect', 'install', 'check'):
        c = sub.add_parser(action)
        c.add_argument('--guest', type=Path, required=True)
        if action in ('install', 'check'):
            c.add_argument('--background', action='store_true', help='run QMP/GPU-readback checks in a hidden disposable VM without visible macOS window requirements')
        if action == 'install':
            c.add_argument('--reset-disk', action='store_true', help='recreate fresh blank.img + maps.img on this verified disposable VM before booting')
        if action == 'check':
            c.add_argument('--label', required=True)
            c.add_argument('--live', action='store_true', help='diagnostic build: fresh relay peer/photo, wallet scan, browser HTTPS/storage, and Maps/Files')
            c.add_argument('--lock-cycle', action='store_true', help='fresh --locked diagnostic disk: enrollment, all-app + Files recovery, idle lock and cold reboot')
            c.add_argument('--bounded-wallet-scan', action='store_true', help='verify wallet scanning advances during app/lock recovery without waiting for full blockchain catch-up')
            c.add_argument('--ladybird-resource-queue', action='store_true', help='check HTTPS resource admission, Stop and replacement navigation in the enrolled disposable VM')
    r = sub.add_parser('run', help='create a fresh disposable VM/disk from a sanitized public template')
    r.add_argument('--guest', type=Path, required=True)
    r.add_argument('--template', type=Path, required=True)
    r.add_argument('--keep-running', action='store_true')
    r.add_argument('--background', action='store_true', help='boot disposable VM in hidden QMP mode')
    a = p.parse_args()
    if a.action == 'build':
        use_ladybird = not a.netsurf
        use_locked = not a.unlocked
        use_maps = not a.three_app
        use_map_storage = use_maps and (use_locked or a.map_storage or not a.unlocked)
        use_map_files = use_maps and use_locked and (not a.three_app)
        use_ladybird_storage = use_ladybird and use_locked
        command = [
            sys.executable, ROOT / 'tests/desktop_apps_utm.py',
            '--ladybird' if use_ladybird else '--browser',
            '--virgl', '--desktop-resize',
        ]
        if a.ladybird_workers:
            if not use_ladybird or not use_locked:
                p.error('--ladybird-workers requires the wrapped Ladybird profile')
            command.append('--ladybird-workers')
        for name in ('inputs', 'storage', 'shell_base', 'composer', 'output'):
            command += ['--' + name.replace('_', '-'), getattr(a, name)]
        composer_sdk = a.composer_sdk or (DEFAULT_CNODE18_SDK if use_ladybird and DEFAULT_CNODE18_SDK.is_dir() else None)
        if composer_sdk is not None:
            command += ['--composer-sdk', composer_sdk]
        if use_ladybird_storage:
            command.append('--ladybird-storage')
            if a.ladybird_storage_stage is not None:
                command += ['--ladybird-storage-stage', a.ladybird_storage_stage]
        if use_maps:
            command.append('--maps')
            if use_map_storage:
                command.append('--map-storage')
            if use_locked:
                command.append('--map-private')
            if use_map_files or a.map_import:
                command.append('--map-import')
            if use_map_files or a.map_files:
                command += ['--map-files', '--map-files-fixture']
        if a.resume:
            command.append('--resume')
        if a.diagnostic:
            command.append('--gpu-verify')
        if use_locked:
            command += ['--wrapped-session', '--lock-idle-ms', str(a.idle_ms)]
        run(*command)
        built(a.output)
    elif a.action == 'inspect':
        _, manifest, runtime = built(a.guest)
        profile = json.loads(PROFILE.read_text())
        profile['apps'] = [name.lower() for name in manifest.get('apps', [])]
        profile['full_session_lock'] = bool(manifest.get('wrapped_session'))
        profile['storage'] = ('disposable-passphrase-wrapped-key'
                              if profile['full_session_lock'] else 'disposable-development-key')
        profile['browser_profile'] = ('experimental-bounded-native-ladybird'
                                      if manifest.get('ladybird') else 'windowed-netsurf-fallback')
        print(json.dumps(dict(
            profile=profile,
            loader_sha256=manifest['loader_sha256'],
            composer_sdk=manifest.get('composer_sdk'),
            runtime=runtime,
        ), indent=2))
    elif a.action == 'install':
        install(a.guest, a.background, a.reset_disk)
    elif a.action == 'run':
        launch(a.guest, a.template, a.keep_running, a.background)
    else:
        guest, manifest, runtime, state, data = session(a.guest)
        if not a.label.replace('-', '').isalnum():
            raise ValueError('use a short alphanumeric/hyphen test label')
        if a.bounded_wallet_scan and not (a.live or a.lock_cycle):
            raise ValueError('--bounded-wallet-scan requires --live or --lock-cycle')
        if a.live or a.lock_cycle or a.ladybird_resource_queue:
            from desktop_gpu_motion import host_locked
            if host_locked():
                raise ValueError('unlock the Mac before desktop live app checks; live QMP input needs an active host session')
            hold_host_awake_for_check()
        state.update(test_passed=False, validation_scope='desktop checks in progress')
        (guest / 'session.json').write_text(json.dumps(state, indent=2) + '\n')
        if a.ladybird_resource_queue:
            if not manifest.get('ladybird_storage') or not manifest.get('wrapped_session'):
                raise ValueError('resource queue checks require the wrapped Ladybird profile')
            for directory in ('ladybird-native-sites', 'ladybird-native-network-next', 'ladybird-native-fragments'):
                sys.path.insert(0, str(ROOT / 'experiments' / directory))
            from desktop_apps_input import gpu_viewport
            from desktop_gpu_motion import MotionQmp
            from desktop_ladybird_storage_input import verify_browser_resource_queue
            from desktop_trio_lock_input import Lifecycle
            from net_fixture_server import serving

            stage = ROOT / 'build/ladybird-native-sites'
            q = MotionQmp(data / 'monitor')
            try:
                q.connect()
                life = Lifecycle(q, data, guest, map_files=manifest.get('map_files', False))
                status = life.until(lambda: (value if (value := life.status())[0] else None))
                if status[1]:
                    life.until(lambda: life.locked(status[2]))
                    life.unlock(status[2], status[8] + 1)
                with serving(stage, trusted_secondary=True):
                    verify_browser_resource_queue(q, data / 'trace.log', stage, life,
                                                  gpu_viewport(q, data), len(manifest['apps']))
            finally:
                q.close()
            scope = 'Ladybird HTTPS resource burst, Stop and replacement navigation'
        elif manifest.get('maps') and not (a.live or a.lock_cycle):
            from desktop_gpu_motion import MotionQmp, host_locked
            if host_locked() and not (a.background and manifest['gpu_verify']):
                raise ValueError('unlock the Mac for four-app input checks')
            from desktop_maps_input import exercise
            q = MotionQmp(data / 'monitor')
            try:
                q.input = os.open(str(q.path) + '.in', os.O_WRONLY | os.O_NONBLOCK)
                try:
                    q.send('query-status')
                except RuntimeError as error:
                    if 'Expecting capabilities negotiation' not in str(error):
                        raise
                    q.send('qmp_capabilities')
                exercise(q, data, guest / ('maps-' + a.label), gpu=manifest['gpu_verify'], functional=manifest['gpu_verify'], load=True)
            finally:
                q.close()
            scope = 'disposable four-app Maps input/GPU-pixel checks and bounded map profiling' if manifest['gpu_verify'] else 'disposable four-app normal GPU map profiling; no readback or lock guarantee'
        elif a.live or a.lock_cycle:
            if not manifest['gpu_verify']:
                raise ValueError('live app pixel checks require a --diagnostic build')
            if a.lock_cycle and not manifest.get('wrapped_session'):
                raise ValueError('lock-cycle requires the fresh passphrase-wrapped profile')
            from desktop_gpu_motion import MotionQmp
            evidence = guest / ('live-' + a.label)
            shutil.rmtree(evidence, ignore_errors=True)
            evidence.mkdir(exist_ok=True)
            if (guest / 'report.txt').is_file():
                shutil.copyfile(guest / 'report.txt', evidence / 'report.txt')
            fixture_context = None
            storage_stage = None
            if manifest.get('ladybird_storage'):
                sys.path.insert(0, str(ROOT / 'experiments/ladybird-native-network-next'))
                sys.path.insert(0, str(ROOT / 'experiments/ladybird-native-fragments'))
                from desktop_ladybird_storage_input import storage_fixture_stage
                from net_fixture_server import serving
                storage_stage = storage_fixture_stage()
                fixture_context = serving(storage_stage, trusted_secondary=True)
                fixture_context.__enter__()
            q = MotionQmp(data / 'monitor')
            try:
                q.input = os.open(str(q.path) + '.in', os.O_WRONLY | os.O_NONBLOCK)
                try:
                    q.send('query-status')
                except RuntimeError as error:
                    if 'Expecting capabilities negotiation' not in str(error):
                        raise
                    q.send('qmp_capabilities')
                from desktop_boot_ready import gpu_boot_state
                ensure_retina_viewport(q, data, state['uuid'], manifest.get('wrapped_session', False))
                lifecycle = None
                if a.lock_cycle:
                    from desktop_trio_lock_input import Lifecycle
                    lifecycle = Lifecycle(q, data, evidence, map_files=bool(manifest.get('map_files')))
                    lifecycle.enroll()
                if lifecycle:
                    boot = lifecycle.until(lambda: b if (b := gpu_boot_state(q, data))['ready'] else None, awake=True)
                else:
                    boot = gpu_boot_state(q, data)
                if not boot['ready']:
                    raise ValueError('desktop frontends are not ready')
                viewport = tuple(boot['gpu'][9:11])
                from desktop_apps_input import exercise
                exercise(
                    q, data / 'trace.log', data, evidence,
                    browser=True,
                    ladybird=bool(manifest.get('ladybird')),
                    ladybird_storage=bool(manifest.get('ladybird_storage')),
                    storage_stage=storage_stage,
                    maps=bool(manifest.get('maps')),
                    map_files=bool(manifest.get('map_files')),
                    gpu=True,
                    viewport=viewport,
                    lifecycle=lifecycle,
                    app_count=len(manifest.get('apps', [])) or 3,
                    bounded_wallet_scan=a.bounded_wallet_scan,
                    ladybird_workers=bool(manifest.get('ladybird_workers')),
                )
            finally:
                try:
                    if q.input is not None:
                        q.send('input-send-event', {'events': [{'type': 'btn', 'data': {'button': 'left', 'down': False}}]})
                except (OSError, RuntimeError, TimeoutError):
                    pass
                q.close()
                if fixture_context is not None:
                    fixture_context.__exit__(None, None, None)
            if manifest.get('maps') and a.lock_cycle:
                scope = ('disposable unified 4-app + Files wrapped-key enrollment, Ladybird HTTPS + encrypted storage/cookies, SimpleX live relay/photo, NexaWal scan, Maps + Files import/saved-place, manual/idle lock scrub, and cold locked reboot recovery'
                         + (' with bounded wallet scan progress' if a.bounded_wallet_scan else ' through full wallet sync'))
            elif a.lock_cycle:
                scope = ('disposable three-app wrapped-key enrollment, manual/idle lock, live scan/relay/photo recovery and locked reboot'
                         + (' with bounded wallet scan progress' if a.bounded_wallet_scan else ' through full wallet sync'))
            else:
                scope = 'disposable live relay/photo, wallet scan and browser HTTPS; no session-lock guarantee'
        else:
            run(sys.executable, ROOT / 'tests/desktop_damage_load.py', '--guest', guest, '--label', a.label)
            scope = 'disposable damage/focus/held drag under six CPU workers; no session-lock guarantee'
        state.update(test_passed=True, validation_scope=scope)
        (guest / 'session.json').write_text(json.dumps(state, indent=2) + '\n')


if __name__ == '__main__':
    try:
        main()
    except (ValueError, RuntimeError, OSError, subprocess.CalledProcessError) as e:
        raise SystemExit(str(e))
