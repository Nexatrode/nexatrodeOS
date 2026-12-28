#!/usr/bin/env python3
"""Create only a new, blank-data mobile browser UTM fixture and test it."""
import argparse,hashlib,json,os,plistlib,re,shutil,struct,subprocess,time,uuid
from pathlib import Path
from desktop_gpu_motion import MotionQmp,host_locked
ROOT=Path(__file__).resolve().parents[1]
CTL='/Applications/UTM.app/Contents/MacOS/utmctl'
FOCUSED_LADYBIRD_ENV=(
    'LADYBIRD_MOBILE_IMPORT_MAP_ONLY',
    'LADYBIRD_MOBILE_SUBGRID_ONLY',
    'LADYBIRD_MOBILE_GRID_ONLY',
    'LADYBIRD_MOBILE_INLINE_STYLE_ONLY',
    'LADYBIRD_MOBILE_FLEX_ONLY',
    'LADYBIRD_MOBILE_HISTORY_ONLY',
    'LADYBIRD_MOBILE_MUTATION_OBSERVER_ONLY',
    'LADYBIRD_MOBILE_RESIZE_OBSERVER_ONLY',
    'LADYBIRD_MOBILE_SVG_IMAGE_ONLY',
    'LADYBIRD_MOBILE_PATH_GRADIENT_ONLY',
    'LADYBIRD_MOBILE_TABLE_ONLY',
    'LADYBIRD_MOBILE_GEOMETRY_ONLY',
    'LADYBIRD_MOBILE_DOCUMENT_FACTORIES_ONLY',
    'LADYBIRD_MOBILE_NATIVE_POINTER_ONLY',
    'LADYBIRD_MOBILE_POINTER_CAPTURE_ONLY',
    'LADYBIRD_MOBILE_TEXTAREA_POINTER_ONLY',
    'LADYBIRD_MOBILE_SELECT_CONTROLS_ONLY',
    'LADYBIRD_MOBILE_NUMBER_CONTROLS_ONLY',
    'LADYBIRD_MOBILE_RANGE_CONTROLS_ONLY',
    'LADYBIRD_MOBILE_TOGGLE_CONTROLS_ONLY',
    'LADYBIRD_MOBILE_DECLARATIVE_SHADOW_ONLY',
    'LADYBIRD_MOBILE_CUSTOM_ELEMENTS_ONLY',
    'LADYBIRD_MOBILE_UNICODE_TEXT_ONLY',
    'LADYBIRD_MOBILE_PARSER_LIFECYCLE_ONLY',
    'LADYBIRD_MOBILE_ANIMATION_FRAME_ONLY',
    'LADYBIRD_MOBILE_TRUSTED_TYPES_ONLY',
    'LADYBIRD_MOBILE_NATIVE_BROWSER_ONLY',
    'LADYBIRD_MOBILE_HISTORY_API_ONLY',
    'LADYBIRD_MOBILE_COOKIE_ONLY',
    'LADYBIRD_MOBILE_FETCH_API_ONLY',
    'LADYBIRD_MOBILE_APP_SWITCH_ONLY',
    'LADYBIRD_MOBILE_GET_FORM_ONLY',
    'LADYBIRD_MOBILE_DOMPARSER_ONLY',
    'LADYBIRD_MOBILE_WASM_ONLY',
    'LADYBIRD_MOBILE_BLEND_ONLY',
)
def ctl(*args):return subprocess.run([CTL,*map(str,args)],capture_output=True,text=True,timeout=35)

def qemu_process_has_vm_uuid(tag, process_listing):
    """Recognize only this VM after UTM's control RPC stops responding."""
    return any(tag in line and 'qemu-aarch64-softmmu' in line
               for line in process_listing.splitlines())

def qemu_process_listing():
    try:
        result=subprocess.run(['ps','-axo','command='],capture_output=True,text=True,timeout=5)
    except (OSError,subprocess.SubprocessError):
        return None
    return result.stdout if result.returncode==0 else None

def qemu_has_vm(tag):
    listing=qemu_process_listing()
    return None if listing is None else qemu_process_has_vm_uuid(tag,listing)

def prepare_serial_log(data):
    """Start each disposable VM boot with a fresh, non-aliased UART trace."""
    data=Path(data).resolve()
    trace=data/'trace.log'
    if trace.is_symlink():
        raise RuntimeError('refusing to follow disposable VM trace symlink')
    trace.write_bytes(b'')
    return trace

def listed_status(tag):
    try:
        result=ctl('list')
    except (OSError,subprocess.SubprocessError):
        active=qemu_has_vm(tag)
        return 'running' if active is True else 'stopped' if active is False else 'unknown'
    if not result.returncode:
        for line in result.stdout.splitlines()[1:]:
            fields=line.split(None,2)
            if len(fields)>=2 and fields[0]==tag:
                # UTM can report stopped while its QEMU launcher still owns
                # the live guest. Never start or delete that exact VM based
                # on the stale library status alone.
                active=qemu_has_vm(tag)
                if fields[1]=='stopped' and active is True:return 'running'
                return fields[1]
    active=qemu_has_vm(tag)
    if active is True:return 'running'
    return 'missing'

def start_vm(tag, hidden=False):
    """Accept a timed-out start only when this exact QEMU process exists."""
    try:
        result=ctl('start',tag)
    except (OSError,subprocess.SubprocessError) as error:
        if qemu_has_vm(tag):return
        raise RuntimeError(f'UTM start failed and no QEMU process exists for {tag}: {error}') from error
    if result.returncode and not qemu_has_vm(tag):
        raise RuntimeError(f'UTM could not start disposable VM {tag}: {result.stderr}')

def resume_qmp_prelaunch(q):
    status=q.send('query-status').get('return',{}).get('status')
    if status=='prelaunch':
        q.send('cont')
        return 'running'
    return status
def require_unlocked_host(locked):
    if locked:raise RuntimeError('Mac is locked; UTM cannot start a new disposable VM while the host is locked')

def choose_input_suite(manifest, environment=None):
    environment=os.environ if environment is None else environment
    if manifest.get('ladybird') and any(environment.get(name) for name in FOCUSED_LADYBIRD_ENV):
        return 'ladybird'
    if manifest.get('maps'):
        return 'maps'
    if manifest.get('ladybird'):
        return 'ladybird'
    return 'netsurf'

def expected_fixture_paths(environment, manifest):
    if environment.get('LADYBIRD_MOBILE_TOGGLE_CONTROLS_ONLY'):
        return ('/toggle-controls.html',)
    if environment.get('LADYBIRD_MOBILE_DECLARATIVE_SHADOW_ONLY'):
        return ('/declarative-shadow.html',)
    if environment.get('LADYBIRD_MOBILE_CUSTOM_ELEMENTS_ONLY'):
        return ('/custom-elements.html',)
    if environment.get('LADYBIRD_MOBILE_BLEND_ONLY'):
        return ('/displaylist-gradient.html','/vector-stroke.svg')
    if environment.get('LADYBIRD_MOBILE_IMPORT_MAP_ONLY'):
        return ()
    if environment.get('LADYBIRD_MOBILE_SUBGRID_ONLY'):
        return ('/grid-subgrid.html',)
    if environment.get('LADYBIRD_MOBILE_COOKIE_ONLY'):
        return ('/cookie-start.html', '/cookie-resource.html', '/cookie-resource.js', '/cookie-return.html', '/url-blob.html')
    if environment.get('LADYBIRD_MOBILE_FETCH_API_ONLY'):
        return ('/fetch-api.html', '/xhr-native.html', '/xhr-native-response.txt', '/xhr-native-slow.txt', '/xhr-native-post.txt', '/xhr-native-json.json', '/text-encoding.html', '/module-cors-anonymous.html', '/module-cors-credentials.html', '/module-cors-fixture.js', '/module-sri.html', '/module-sri-good.js', '/module-sri-bad.js', '/fetch-api-data.txt', '/fetch-post.txt', '/cross-style.css', '/cross-script.js', '/photo.png', '/cors-allow.txt', '/cors-no-allow.txt', '/cors-credentials.txt', '/cors-credentials-wildcard.txt', '/cors-credentials-no-acac.txt', '/cors-preflight.txt', '/cors-preflight-denied-method.txt', '/cors-preflight-denied-header.txt', '/module-cors-allowed.js', '/module-cors-dependency.js', '/module-cors-wildcard.js', '/module-cors-missing.js', '/module-cors-mismatch.js', '/module-cors-redirect.js', '/module-cors-redirect-final.js', '/module-cors-credentialed.js', '/module-cors-credentialed-dependency.js', '/module-cors-credentialed-wildcard.js', '/module-cors-credentialed-no-acac.js')
    if environment.get('LADYBIRD_MOBILE_APP_SWITCH_ONLY'):
        return ()
    if environment.get('LADYBIRD_MOBILE_GET_FORM_ONLY'):
        return ()
    if environment.get('LADYBIRD_MOBILE_DOMPARSER_ONLY'):
        return ('/native-domparser.html',)
    if environment.get('LADYBIRD_MOBILE_WASM_ONLY'):
        return ('/native-wasm.html',)
    if environment.get('LADYBIRD_MOBILE_TEXTAREA_POINTER_ONLY'):
        return ('/textarea-pointer.html',)
    if environment.get('LADYBIRD_MOBILE_SELECT_CONTROLS_ONLY'):
        return ('/select-controls.html',)
    if environment.get('LADYBIRD_MOBILE_RANGE_CONTROLS_ONLY'):
        return ('/range-controls.html',)
    if environment.get('LADYBIRD_MOBILE_NUMBER_CONTROLS_ONLY'):
        return ('/number-controls.html',)
    if environment.get('LADYBIRD_MOBILE_UNICODE_TEXT_ONLY'):
        return ('/unicode-text.html',)
    if environment.get('LADYBIRD_MOBILE_ANIMATION_FRAME_ONLY'):
        return ('/animation-frame.html',)
    if environment.get('LADYBIRD_MOBILE_RESIZE_OBSERVER_ONLY'):
        return ('/resize-observer.html',)
    if environment.get('LADYBIRD_MOBILE_TRUSTED_TYPES_ONLY'):
        return ('/trusted-inner-html.html',)
    if environment.get('LADYBIRD_MOBILE_HISTORY_API_ONLY'):
        return ('/history-api.html',)
    if environment.get('LADYBIRD_MOBILE_PARSER_LIFECYCLE_ONLY'):
        return ('/index.html','/style.css','/script.js','/photo.png','/photo.jpg')
    if environment.get('LADYBIRD_MOBILE_HISTORY_ONLY'):
        return ()
    if environment.get('LADYBIRD_MOBILE_SVG_IMAGE_ONLY'):
        return ('/svg-image.html','/vector.svg')
    if environment.get('LADYBIRD_MOBILE_PATH_GRADIENT_ONLY'):
        return ('/path-fill-gradient.html',)
    if environment.get('LADYBIRD_MOBILE_MUTATION_OBSERVER_ONLY'):
        return ('/mutation-observer.html',)
    if environment.get('LADYBIRD_MOBILE_TABLE_ONLY'):
        return ('/table-layout.html','/stylesheet-table-layout.html','/table-layout.css')
    if environment.get('LADYBIRD_MOBILE_GEOMETRY_ONLY'):
        return ('/geometry.html','/position-layout.html')
    if environment.get('LADYBIRD_MOBILE_DOCUMENT_FACTORIES_ONLY'):
        return ('/document-factories.html',)
    if environment.get('LADYBIRD_MOBILE_NATIVE_POINTER_ONLY'):
        return ('/native-pointer.html',)
    if environment.get('LADYBIRD_MOBILE_POINTER_CAPTURE_ONLY'):
        return ('/native-pointer-capture.html',)
    if environment.get('LADYBIRD_MOBILE_GRID_ONLY'):
        return ('/grid-layout.html','/stylesheet-grid-layout.html','/grid-layout.css','/grid-fr-layout.html','/stylesheet-grid-fr-layout.html','/grid-fr-layout.css','/grid-areas-layout.html','/stylesheet-grid-areas-layout.html','/grid-areas-layout.css','/grid-subgrid.html','/media-query-inline.html','/media-query-linked.html','/media-query.css')
    if environment.get('LADYBIRD_MOBILE_INLINE_STYLE_ONLY'):
        return ('/inline-cssom-candidate.html',)
    if environment.get('LADYBIRD_MOBILE_FLEX_ONLY'):
        return ('/stylesheet-flex-layout.html','/flex-layout.css','/calc-layout.html','/calc-layout.css')
    # Cancellation may win before the worker starts transport, so the slow
    # endpoint is intentionally optional; the recovery request must arrive.
    redirect_paths=tuple(path for status in (301,302,303,307,308) for path in (f'/post-redirect-form-{status}.html',f'/post-redirect-{status}'))
    expected=('/fetch-api.html','/xhr-native.html','/xhr-native-response.txt','/xhr-native-slow.txt','/xhr-native-post.txt','/xhr-native-json.json','/text-encoding.html','/module-sri.html','/module-sri-good.js','/module-sri-bad.js','/fetch-api-data.txt','/cors-allow.txt','/cors-no-allow.txt','/cors-preflight.txt','/cors-preflight-denied-method.txt','/cors-preflight-denied-header.txt','/fetch-post.txt','/fetch-cancel.html','/fetch-api-recovery.txt','/post-form.html','/post-result.html',*redirect_paths,'/post-redirect-result.html')
    if manifest.get('native_trusted_types_candidate'):
        expected+=('/trusted-inner-html.html',)
    return expected

def stage(path):
    path=path.resolve();assert path.is_relative_to(ROOT/'build/mobile-browser') and (path/'.disposable-build').is_file()
    manifest=json.loads((path/'build.json').read_text())
    storage_profiles=('mobile-ladybird-storage','mobile-ladybird-storage-os-unlock',
                      'mobile-ladybird-workers-storage-os-unlock')
    worker_profiles=('mobile-ladybird-workers','mobile-ladybird-workers-os-unlock',
                     'mobile-ladybird-workers-storage-os-unlock')
    assert manifest['profile'] in ('mobile-netsurf','mobile-netsurf-maps','mobile-maps-os-unlock','mobile-ladybird','mobile-ladybird-maps',*storage_profiles,*worker_profiles) and manifest['saved_data_used'] is False
    assert manifest.get('ladybird',False)==(manifest.get('browser_engine')=='Ladybird'),'browser engine/profile mismatch'
    validate_cnode_manifest(manifest)
    assert manifest.get('encrypted_browser_storage',False)==(manifest['profile'] in storage_profiles),'browser storage profile mismatch'
    workers=manifest.get('ladybird_workers',False)
    assert workers==(manifest['profile'] in worker_profiles),'browser worker profile mismatch'
    assert manifest['development_storage_key'] is (not manifest.get('maps_os_unlock',False))
    digest=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
    if manifest.get('ladybird'):
        overlay_source=path/'ladybird-sdk-overlay-source.json'
        assert overlay_source.is_file(),'Ladybird phone image is missing its CNode-18 SDK provenance'
        assert digest(overlay_source)==manifest['sdk_overlay_manifest_sha256'],'Ladybird SDK overlay provenance hash mismatch'
        overlay=json.loads(overlay_source.read_text())
        assert overlay.get('format')=='nexatrode-mobile-ladybird-sdk-overlay-v1'
        assert (overlay.get('sdk_root_cnode_size_bits'),overlay.get('sdk_max_num_nodes'))==validate_cnode_manifest(manifest)
        assert overlay.get('composer_sha256') and overlay.get('sdk_config_sha256')
    else:
        assert manifest.get('sdk_overlay_manifest_sha256') is None,'NetSurf profile must not claim Ladybird SDK overlay provenance'
    if manifest.get('encrypted_browser_storage'):
        candidate=manifest.get('browser_storage_candidate',{})
        source=path/'browser-storage-source.json'
        assert candidate.get('profile')=='disposable-encrypted-browser-storage' and source.is_file()
        assert digest(source)==candidate.get('manifest_sha256')
        source_manifest=json.loads(source.read_text())
        assert source_manifest.get('mobile_window_adapter') is True
        assert source_manifest.get('artifacts',{}).get('ladybird_mobile_storage.elf')==candidate.get('mobile_elf_sha256')
        assert source_manifest.get('mobile_https_worker',{}).get('tcp_layout')=='private-slot-4'
        assert source_manifest.get('artifacts',{}).get('https-worker-mobile.elf')==candidate.get('mobile_https_worker_sha256')
        if workers:
            worker_source=path/'browser-worker-storage-source.json'
            assert digest(worker_source)==candidate.get('worker_storage_manifest_sha256')
            worker_manifest=json.loads(worker_source.read_text())
            assert worker_manifest.get('encrypted_storage') is True and worker_manifest.get('target')=='mobile'
            assert worker_manifest.get('storage_manifest_sha256')==candidate.get('manifest_sha256')
            assert worker_manifest.get('sha256')==manifest['ladybird_worker_runtime']['browser_candidate_sha256']
        else:
            assert digest(path/'browser.elf')==candidate.get('mobile_elf_sha256')
            assert digest(path/'https-worker.elf')==candidate.get('mobile_https_worker_sha256')
    if workers:
        runtime=manifest['ladybird_worker_runtime']
        for artifact,key in (('browser.elf','browser_candidate_sha256'),
                             ('browser-worker.elf','worker_image_sha256'),
                             ('https-worker.elf','broker_image_sha256')):
            assert digest(path/artifact)==runtime[key],f'worker profile artifact mismatch: {artifact}'
    assert not (path/'loader.img').is_symlink(),'linked loader forbidden'
    assert digest(path/'loader.img')==manifest['loader_sha256']
    for name,sha in manifest['sources'].items():assert digest(ROOT/name)==sha,'rebuild changed source: '+name
    return path,manifest

def validate_cnode_manifest(manifest):
    if not manifest.get('ladybird'):
        assert manifest.get('sdk_root_cnode_size_bits') is None, 'NetSurf profile must not claim Ladybird CNode size provenance'
        assert manifest.get('sdk_max_num_nodes') is None, 'NetSurf profile must not claim Ladybird CPU-topology provenance'
        return None
    bits=manifest.get('sdk_root_cnode_size_bits')
    assert isinstance(bits,int), 'CNode size provenance is missing from the Ladybird image manifest'
    assert bits>=18, f'Ladybird disposable phone image requires CNode-18 or larger; manifest records CNode-{bits}'
    cores=manifest.get('sdk_max_num_nodes')
    assert isinstance(cores,int), 'Ladybird phone CPU-topology provenance is missing from the image manifest'
    assert cores>=4, f'Ladybird disposable phone image requires a four-core SDK; manifest records {cores} cores'
    provenance=manifest.get('sdk_overlay_manifest_sha256')
    assert isinstance(provenance,str) and len(provenance)==64, 'Ladybird SDK overlay provenance is missing from the image manifest'
    return bits,cores

def validate_previous_fixture_cleanup(guest):
    """Allow a new one-shot fixture only after the previous one was deleted."""
    session=Path(guest)/'session.json'
    if not session.exists():return
    state=json.loads(session.read_text())
    if state.get('disposable_fixture_deleted') is not True:
        raise AssertionError('previous disposable fixture was not confirmed deleted; inspect it or use --reuse')
    bundle=Path(state.get('bundle','')).resolve()
    if bundle.parent!=Path(guest).resolve() or bundle.name!='Mobile-Browser-'+str(state.get('uuid',''))[:8]+'.utm':
        raise AssertionError('previous disposable fixture path is not the exact generated child')
    if bundle.exists():
        raise AssertionError('previous fixture is marked deleted but its UTM bundle still exists')

def exercise_input(manifest, exercise, q, data, evidence, fetch_fixture_origin=None):
    """Dispatch only Ladybird-specific candidate arguments to its input harness."""
    if manifest.get('ladybird') and manifest.get('maps'):
        return exercise(q,data,evidence,
            fetch_candidate=bool(manifest.get('native_fetch_candidate',False)),
            fetch_https_probe_candidate=bool(manifest.get('native_fetch_https_probe_candidate',False)),
            fetch_fixture_origin=fetch_fixture_origin,
            svg_images_candidate=bool(manifest.get('native_svg_images_candidate',False)),
            trusted_types_candidate=bool(manifest.get('native_trusted_types_candidate',False)))
    if manifest.get('ladybird') and not manifest.get('maps'):
        return exercise(q,data,evidence,
            fetch_candidate=bool(manifest.get('native_fetch_candidate',False)),
            fetch_https_probe_candidate=bool(manifest.get('native_fetch_https_probe_candidate',False)),
            fetch_fixture_origin=fetch_fixture_origin,
            svg_images_candidate=bool(manifest.get('native_svg_images_candidate',False)),
            trusted_types_candidate=bool(manifest.get('native_trusted_types_candidate',False)))
    return exercise(q,data,evidence)

def serial_marker(marker, text):
    if marker in text:
        return True
    for split in range(1, len(marker)):
        prefix, suffix = marker[:split], marker[split:]
        start = 0
        while (idx := text.find(prefix, start)) >= 0:
            if suffix in text[idx + len(prefix):idx + len(prefix) + 192]:
                return True
            start = idx + 1
    return False

def boot_ready(manifest,text,reuse=False,observed=False):
    """Check only services expected to be running at this profile's boot phase."""
    # Serial records from separate Microkit components can interleave at byte
    # boundaries. The frame-ready record is emitted by the same UI after
    # scanout is live and is a stable fallback when FIRST FRAME is split.
    frame_ready=any(serial_marker(marker,text) for marker in ('SLINT FIRST FRAME','SLINT UTM FRAME READY'))
    observed_frame=(observed and manifest.get('observation') and manifest.get('maps')
                    and manifest.get('ladybird') and manifest.get('native_fetch_candidate')
                    and not manifest.get('encrypted_browser_storage'))
    frame_ready=frame_ready or observed_frame
    if manifest.get('native_fetch_candidate'):
        # The Fetch candidate uses the Ladybird renderer's mobile surface as
        # its boot witness; this experimental route may start before the
        # shell's separate Slint frame-ready record is emitted.
        frame_ready=frame_ready or (serial_marker('BROWSER|READY|interactive-local-forms',text) and serial_marker('PAINT|MOBILE-FRAME|',text))
    if not frame_ready:return False
    if manifest.get('maps_os_unlock'):
        # Managed apps, including Ladybird, intentionally remain stopped until
        # a successful OS passphrase unlock. The lock manager owns readiness.
        if not manifest.get('maps') or not (serial_marker('MAPS_LOCK|BOOT_LOCKED',text) or serial_marker('SIMPLEX_SESSION|BOOT_LOCKED',text)):return False
        return True
    if observed_frame:
        # In the combined phone image each PD writes to the same UART, so
        # byte-level output can split every textual ready marker. For this
        # one opt-in profile, the runner also checks the stable UI and Maps
        # observation pages over QMP. The following interaction suite still
        # exercises the actual browser tile and page before passing.
        return True
    if (manifest.get('maps') and manifest.get('ladybird')
            and not manifest.get('encrypted_browser_storage')
            and not manifest.get('native_fetch_candidate')):
        # The browser is started by its launcher tile in this combined image;
        # requiring its application-ready marker before QMP can launch it
        # deadlocks the runner. Maps READY plus a visible frame is the boot
        # boundary; the following native input scenario verifies Ladybird.
        return 'COMAPS|READY|' in text
    browser='BROWSER|READY|interactive-local-forms' if manifest.get('ladybird') else 'NETSURF|BOOT|'
    if browser not in text:return False
    if manifest.get('encrypted_browser_storage'):
        expected='BROWSER_STORAGE|JS-RECOVERED|localStorage' if reuse else 'BROWSER_STORAGE|JS-STORED|localStorage'
        cookie_expected='BROWSER_STORAGE|JS-COOKIE-RECOVERED' if reuse else 'BROWSER_STORAGE|JS-COOKIE-STORED'
        required=(expected,'BROWSER_STORAGE|JS-ISOLATED|localStorage',
                  'BROWSER_STORAGE|JS-QUOTA-ATOMIC','BROWSER_STORAGE|JS-COOKIE-ISOLATED|origin',cookie_expected)
        if reuse:required+=('BROWSER_STORAGE|JS-SESSION-EVICTED',)
        if not all(marker in text for marker in required):return False
    if manifest.get('maps') and 'COMAPS|READY|' not in text:return False
    return True

def observed_mobile_maps_boot(q,data):
    """Check the opt-in phone UI and Maps frame observations via guest RAM."""
    scratch=data/'mobile-boot-observation.bin'
    def read(address,size):
        try:
            q.send('pmemsave',{'val':address,'size':size,'filename':str(scratch)})
            return scratch.read_bytes()
        finally:
            scratch.unlink(missing_ok=True)
    try:
        ui_first=read(0x5fb92000,104)
        ui_second=read(0x5fb92000,104)
        if ui_first!=ui_second:return False
        ui=struct.unpack('<13Q',ui_first)
        if ui[0]!=0x4e584445534b3031 or not 0<=ui[1]<=19:return False
        map_first=read(0x5fb96000,4096)
        sequence=struct.unpack_from('<Q',map_first)[0]
        if sequence==0 or sequence&1:return False
        map_state=struct.unpack('<512Q',map_first)
        map_last=struct.unpack('<Q',read(0x5fb96000,8))[0]
        return (sequence==map_last and map_state[1]==0x4e584d4150303031
                and map_state[3]>0)
    except (OSError,RuntimeError,ValueError,struct.error,subprocess.SubprocessError):
        return False

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--guest',type=Path,required=True);p.add_argument('--template',type=Path,required=True);p.add_argument('--leave-running',action='store_true');p.add_argument('--boot-only',action='store_true');p.add_argument('--reuse',action='store_true',help='reuse only this verified generated disposable VM');p.add_argument('--reset-disk',action='store_true',help='reinitialize only this disposable VM blank.img and maps.img disks during --reuse');p.add_argument('--qmp-only',action='store_true',help='use guest QMP only without visible-screen checks; still requires an awake Mac to start UTM');p.add_argument('--full-suite',action='store_true',help='clear inherited mobile Ladybird focused-test selectors and run the broad launcher/input/navigation/app-switching suite');p.add_argument('--vault-mib',type=int,choices=(64,128,256),default=64,help='size of a fresh disposable vault disk; never resize an existing vault');a=p.parse_args()
    if a.reset_disk and not a.reuse:
        p.error('--reset-disk requires --reuse')
    if a.full_suite:
        for name in FOCUSED_LADYBIRD_ENV:os.environ.pop(name,None)
        remaining=[name for name in FOCUSED_LADYBIRD_ENV if os.getenv(name)]
        if remaining:raise AssertionError(f'--full-suite retained focused selectors: {remaining}')
    guest,m=stage(a.guest)
    if os.getenv('LADYBIRD_MOBILE_HISTORY_API_ONLY'):
        assert m.get('ladybird') and m.get('native_history_api_candidate'), 'upstream History API mobile check requires the candidate binary'
    if os.getenv('LADYBIRD_MOBILE_WASM_ONLY'):
        assert m.get('ladybird') and m.get('native_wasm_candidate'), 'upstream WebAssembly mobile check requires the native interpreter candidate'
    if not a.reuse:validate_previous_fixture_cleanup(guest)
    # QMP-only skips visible-screen assertions, not the host wake requirement:
    # UTM cannot reliably start or expose its guest channel while macOS is locked.
    # This runner resets/reconfigures and starts the disposable VM even in
    # QMP-only mode. That mode skips visible-screen checks, but cannot launch
    # UTM from a locked host; fail before modifying the fixture or waiting for
    # a QMP pipe with no QEMU writer.
    require_unlocked_host(host_locked())
    os.umask(0o077)
    if a.reuse:
        old_state=json.loads((guest/'session.json').read_text());tag=old_state['uuid'];bundle=Path(old_state['bundle']).resolve();data=bundle/'Data'
        assert not old_state['saved_data_used'] and bundle.parent==guest and bundle.name=='Mobile-Browser-'+tag[:8]+'.utm'
        if m.get('encrypted_browser_storage') and not a.reset_disk:
            assert old_state.get('test_passed') and old_state.get('encrypted_browser_storage') is True,'storage recovery requires a successful first boot of this same disposable profile'
        assert (data/'blank.img').stat().st_size==a.vault_mib*1024*1024,'existing disposable size differs; do not grow a populated vault'
        installed=json.loads((data/'build-manifest.json').read_text())
        assert installed.get('maps_os_unlock',False)==m.get('maps_os_unlock',False) and installed.get('map_import',False)==m.get('map_import',False) and installed.get('map_files',False)==m.get('map_files',False) and installed.get('map_large_import',False)==m.get('map_large_import',False) and installed.get('ladybird',False)==m.get('ladybird',False) and installed.get('browser_engine')==m.get('browser_engine') and installed.get('encrypted_browser_storage',False)==m.get('encrypted_browser_storage',False),'refuse cross-format or browser-engine disk reuse'
        old_cfg=plistlib.loads((bundle/'config.plist').read_bytes())
        assert old_cfg['Information']['UUID']==tag and len(old_cfg['Drive'])==(2 if m.get('map_storage') else 1) and old_cfg['Drive'][0]['ImageName']=='blank.img'
        assert data.resolve()==data and not any((data/n).is_symlink() for n in ('blank.img','loader.img'))
        if listed_status(tag)=='missing':
            subprocess.run(['open','-g','-a','UTM',str(bundle)],check=True)
        end=time.monotonic()+45
        last_force=0.0;quit_sent=False
        while time.monotonic()<end:
            status=listed_status(tag)
            if status=='stopped':break
            if status in ('started','running','paused'):
                if not quit_sent and (Path(str(data/'monitor')+'.in')).exists():
                    try:
                        fd=os.open(str(data/'monitor')+'.in',os.O_WRONLY|os.O_NONBLOCK)
                        try:os.write(fd,b'{"execute":"qmp_capabilities"}\n{"execute":"quit"}\n')
                        finally:os.close(fd)
                        quit_sent=True
                    except OSError:pass
                elif time.monotonic()-last_force>=5.0:
                    last_force=time.monotonic()
                    try:ctl('stop',tag,'--force')
                    except (OSError,subprocess.SubprocessError):pass
            time.sleep(.25)
        else:raise RuntimeError('cannot confirm the disposable VM stopped; loader unchanged')
    else:
        tag=str(uuid.uuid4()).upper();bundle=guest/('Mobile-Browser-'+tag[:8]+'.utm');data=bundle/'Data';data.mkdir(parents=True)
    # A reused disposable VM appends UART output across boots. Clear it only
    # after the previous QEMU process has been confirmed stopped above, so
    # current-run decisions cannot be satisfied by stale browser markers.
    prepare_serial_log(data)
    cfg=old_cfg if a.reuse else plistlib.loads(a.template.read_bytes());assert cfg['System']['CPUCount']==4 and cfg['QEMU']['Hypervisor'] and cfg['Network']==[] and len(cfg['Drive'])==(2 if a.reuse and m.get('map_storage') else 1)
    cfg['Information'].update(UUID=tag,Name=('NexatrodeOS Mobile Maps' if m.get('maps') else 'NexatrodeOS Mobile Browser')+' — Disposable '+tag[:8]);cfg['Serial']=[];cfg['Sharing'].update(ClipboardSharing=False,DirectoryShareMode='None');cfg['QEMU']['DebugLog']=False
    old=cfg['Drive'][0]['Identifier'];drive=old if a.reuse else str(uuid.uuid4()).upper();cfg['Drive'][0].update(Identifier=drive,ImageName='blank.img')
    opts=cfg['QEMU']['AdditionalArguments']
    if a.reuse:opts[:]=[x for x in opts if not x.startswith(('-spice agent-mouse=off','-serial file:','-qmp pipe:'))]
    # Match the constrained options emitted by the accelerated UTM profile.
    # SPICE's mouse agent stays disabled so guest input continues through the
    # native tablet path; reject other unrelated arguments during VM reuse.
    allowed=('-global virtio-','-device loader,','-device virtio-','-netdev user,id=net0',
             '-machine highmem-ecam=off','-spice agent-mouse=off')
    assert all(x.startswith(allowed) for x in opts)
    assert sum(x.startswith('-device loader,') for x in opts)==1 and sum(x.startswith('-device virtio-blk-device,') for x in opts)==(2 if a.reuse and m.get('map_storage') else 1)
    for i,x in enumerate(opts):
        if x.startswith('-device loader,'):opts[i]=f'-device loader,file={data}/loader.img,addr=0x70000000,cpu-num=0'
        elif x.startswith('-device virtio-blk-device,'):opts[i]=x.replace(old,drive)
        elif x.startswith('-netdev user,id=net0'):opts[i]='-netdev user,id=net0'
    shutil.copyfile(guest/'loader.img',data/'loader.img')
    shutil.copyfile(guest/'build.json',data/'build-manifest.json')
    if not a.reuse or a.reset_disk:
        # Reusing a fixed-size disposable image and truncating it to the same
        # length leaves its old encrypted vault records intact. Drop the old
        # file extent first so the fresh image reads as zeroes before making a
        # new partition table.
        with (data/'blank.img').open('wb') as f:
            f.truncate(0)
            f.truncate(a.vault_mib*1024*1024)
        subprocess.run(['sgdisk','--clear','--new=1:2048:0','--typecode=1:0700',str(data/'blank.img')],stdout=subprocess.DEVNULL,check=True)
    if m.get('map_storage'):
        from map_storage_fixture import configure
        configure(guest,data,cfg,m,reuse=a.reuse)
        if a.reset_disk:
            shutil.copyfile(guest/'maps.img',data/'maps.img')
    for suffix in ('.in','.out'):
        if not Path(str(data/'monitor')+suffix).exists():os.mkfifo(str(data/'monitor')+suffix,0o600)
    opts+=['-spice agent-mouse=off','-serial file:'+str(data/'trace.log'),'-qmp pipe:'+str(data/'monitor')]
    (bundle/'config.plist').write_bytes(plistlib.dumps(cfg));q=MotionQmp(data/'monitor');passed=False
    state=dict(uuid=tag,bundle=str(bundle),saved_data_used=False,test_passed=False,qmp_only=a.qmp_only,loader_sha256=m['loader_sha256'])
    (guest/'session.json').write_text(json.dumps(state,indent=2)+'\n')
    fixture_context=None;fetch_fixture_origin=None;fixture_request_log=None;fixture_request_offset=0
    site_route_flag='LADYBIRD_SITE_DISPLAYLIST_GRADIENT_CANDIDATE'
    old_site_route_flag=os.environ.get(site_route_flag)
    # The comprehensive shell/navigation run uses public HTTPS and packaged
    # local pages. Keep the stateful CORS/POST/Abort fixture for its dedicated
    # focused run so it cannot leave a probe page in the keyboard/history flow.
    if m.get('native_fetch_candidate') and not a.full_suite:
        import sys
        sys.path.insert(0,str(ROOT/'experiments/ladybird-native-sites'))
        from fixture_server import serving
        site_stage=ROOT/'build/ladybird-native-sites'
        site_manifest=json.loads((site_stage/'build.json').read_text())
        assert site_manifest.get('fetch_api_candidate') and site_manifest.get('mobile_window_adapter')
        # The SVG path-gradient URL is part of the same opt-in display-list
        # fixture catalog used by desktop. Enable that route only for this
        # focused run, before the fixture server snapshots its route table.
        if os.getenv('LADYBIRD_MOBILE_PATH_GRADIENT_ONLY'):
            os.environ[site_route_flag]='1'
        fixture_context=serving(site_stage);fixture_config=fixture_context.__enter__()
        fetch_fixture_origin=f"https://10.0.2.2:{fixture_config['good_port']}"
        fixture_request_log=site_stage/'requests.jsonl'
        fixture_request_offset=fixture_request_log.stat().st_size if fixture_request_log.exists() else 0
    registered=a.reuse
    try:
        if listed_status(tag)=='missing':
            subprocess.run(['open','-g','-a','UTM',str(bundle)],check=True)
        end=time.monotonic()+45
        while time.monotonic()<end:
            vm_status=listed_status(tag)
            registered=registered or vm_status in ('running','started','paused','stopped')
            if registered and vm_status in ('running','started','paused'):
                break
            if registered and vm_status=='stopped':break
            time.sleep(.25)
        else:raise RuntimeError('disposable VM did not register')
        if vm_status=='stopped' and not qemu_has_vm(tag):start_vm(tag,a.qmp_only)
        q.connect()
        resume_qmp_prelaunch(q)
        end=time.monotonic()+180;observed=False;next_observation=0.0
        while time.monotonic()<end:
            text=(data/'trace.log').read_text(errors='replace') if (data/'trace.log').exists() else ''
            assert not any(x in text for x in ('VMFault','panicked at','MON|ERROR','Data Abort')),text[-3500:]
            now=time.monotonic()
            if (not observed and now>=next_observation and m.get('observation')
                    and m.get('maps') and m.get('ladybird') and m.get('native_fetch_candidate')
                    and not m.get('encrypted_browser_storage')):
                observed=observed_mobile_maps_boot(q,data)
                next_observation=now+1.0
            if boot_ready(m,text,a.reuse,observed=observed):break
            time.sleep(.2)
        else:raise RuntimeError('mobile boot timeout: '+text[-3500:]+f'\nQMP UI+Maps observations ready: {observed}')
        evidence=guest/'interaction'
        if not a.boot_only:
            assert not m.get('maps_os_unlock'),'use --boot-only for the locked fixture, then tests/mobile_maps_session_utm.py for interactive enrollment and lock recovery'
            assert m['observation'],'use the disposable --observe build for the input test'
            suite=choose_input_suite(m)
            if suite=='maps':
                from mobile_maps_input import exercise
            elif suite=='ladybird':
                from mobile_ladybird_input import exercise
            else:
                from mobile_browser_input import exercise
            evidence.mkdir(exist_ok=True);exercise_input(m,exercise,q,data,evidence,fetch_fixture_origin=fetch_fixture_origin)
            if m.get('upstream_displaylist_candidate'):
                display_list_trace=(data/'trace.log').read_text(errors='replace')
                queued=re.findall(r'LADYBIRD.*DISPLAY-LIST-PLAYER.*queued.*commands=(\d+)',display_list_trace)
                assert queued and any(int(count)>0 for count in queued), 'mobile display-list candidate never queued paint commands'
                validation=evidence/'validation.json'
                report=json.loads(validation.read_text()) if validation.is_file() else {'checks':[]}
                report.setdefault('checks',[]).append('upstream display-list renderer queued paint commands during the mobile HTTPS fixture')
                report['upstream_displaylist_candidate']={'queued_frames':len(queued),'painted_commands':[int(count) for count in queued]}
                validation.write_text(json.dumps(report,indent=2)+'\n')
            if fetch_fixture_origin:
                fixture_rows=[json.loads(line) for line in fixture_request_log.read_text()[fixture_request_offset:].splitlines()]
                fixture_paths=[row['path'].split('?',1)[0] for row in fixture_rows]
                expected_paths=expected_fixture_paths(os.environ,m)
                for path in expected_paths:
                    assert path in fixture_paths,(path,fixture_rows)
                if (m.get('browser_engine')=='Ladybird' and fetch_fixture_origin
                        and (not any(os.getenv(name) for name in FOCUSED_LADYBIRD_ENV)
                             or os.getenv('LADYBIRD_MOBILE_NATIVE_BROWSER_ONLY'))):
                    preflight=[row for row in fixture_rows if row['path'].split('?',1)[0]=='/cors-preflight.txt']
                    assert [row['method'] for row in preflight]==['OPTIONS','PATCH'],preflight
                    assert preflight[0]['acr_method']=='PATCH' and preflight[0]['acr_headers'].lower()=='x-nexa-test',preflight
                    assert preflight[1]['test_header']=='preflight',preflight
                    denied_method=[row for row in fixture_rows if row['path'].split('?',1)[0]=='/cors-preflight-denied-method.txt']
                    denied_header=[row for row in fixture_rows if row['path'].split('?',1)[0]=='/cors-preflight-denied-header.txt']
                    assert [row['method'] for row in denied_method]==['OPTIONS'],denied_method
                    assert [row['method'] for row in denied_header]==['OPTIONS'],denied_header
                    post=[row for row in fixture_rows if row['path'].split('?',1)[0]=='/fetch-post.txt']
                    assert len(post)==1 and post[0]['method']=='POST' and post[0]['body']=='hello from Ladybird',post
                    form_post=[row for row in fixture_rows if row['path'].split('?',1)[0]=='/post-result.html']
                    assert len(form_post)==1 and form_post[0]['method']=='POST' and form_post[0]['body']=='secret=Ladybird+native',form_post
                    for redirect_status in (301,302,303,307,308):
                        initial=[row for row in fixture_rows if row['path'].split('?',1)[0]==f'/post-redirect-{redirect_status}']
                        final=[row for row in fixture_rows if row['path']==f'/post-redirect-result.html?status={redirect_status}']
                        method='GET' if redirect_status in (301,302,303) else 'POST'
                        assert len(initial)==1 and initial[0]['method']=='POST' and initial[0]['body']=='secret=Ladybird+native',initial
                        assert len(final)==1 and final[0]['method']==method,final
                        assert final[0]['body']==('' if method=='GET' else 'secret=Ladybird+native'),final
                        assert final[0]['content_type']==(None if method=='GET' else 'application/x-www-form-urlencoded'),final
                if os.getenv('LADYBIRD_MOBILE_FETCH_API_ONLY'):
                    no_cors_paths={'/cross-style.css','/cross-script.js','/photo.png'}
                    no_cors=[row for row in fixture_rows if row['path'].split('?',1)[0] in no_cors_paths]
                    assert {row['path'].split('?',1)[0] for row in no_cors}==no_cors_paths,no_cors
                    assert all(row['port']==fixture_config['cors_port'] and row['origin'] is None and 'cors-session=present' in (row['cookie'] or '') for row in no_cors),no_cors
                    simple=[row for row in fixture_rows if row['path'].split('?',1)[0]=='/cors-allow.txt']
                    assert len(simple)==1 and simple[0]['origin']==fetch_fixture_origin and simple[0]['cookie'] is None,simple
                    credentialed=[row for row in fixture_rows if row['path'].split('?',1)[0] in {'/cors-credentials.txt','/cors-credentials-wildcard.txt','/cors-credentials-no-acac.txt'}]
                    assert len(credentialed)==3 and all(row['origin']==fetch_fixture_origin and 'cors-session=present' in (row['cookie'] or '') for row in credentialed),credentialed
                    preflight=[row for row in fixture_rows if row['path'].split('?',1)[0]=='/cors-preflight.txt']
                    assert [row['method'] for row in preflight]==['OPTIONS','PATCH'],preflight
                if os.getenv('LADYBIRD_MOBILE_COOKIE_ONLY'):
                    def cookie_values(path):
                        rows=[row for row in fixture_rows if row['path'].split('?',1)[0]==path]
                        assert len(rows)==1,(path,rows)
                        return set(part.strip() for part in (rows[0].get('cookie') or '').split(';') if part.strip())
                    assert {'server=visible','script=written','secret=hidden'}<=cookie_values('/cookie-resource.js'),fixture_rows
                    assert {'server=visible','script=written','secret=hidden','resource=returned'}<=cookie_values('/cookie-return.html'),fixture_rows
        passed=True
        focused_scope='phone Ladybird focused '+next((name.removeprefix('LADYBIRD_MOBILE_').removesuffix('_ONLY').lower().replace('_',' ') for name in FOCUSED_LADYBIRD_ENV if os.getenv(name)), 'browser scenario')
        suite=choose_input_suite(m)
        scope=focused_scope if any(os.getenv(name) for name in FOCUSED_LADYBIRD_ENV) and suite=='ladybird' else 'boot only' if a.boot_only else 'phone Maps, touch pan/zoom, labels, Home and four-app private routing' if suite=='maps' else 'phone Ladybird encrypted origin storage, local navigation, keyboard and app routing' if m.get('encrypted_browser_storage') else 'phone Ladybird launch, local navigation, keyboard and app routing' if suite=='ladybird' else 'phone launcher, forms, keyboard, touch scrolling, images, JavaScript, HTTPS and app routing'
        interaction_report=evidence/'validation.json'
        if interaction_report.is_file():
            report=json.loads(interaction_report.read_text())
            state.update(interaction_checks=report.get('checks',[]),interaction_scope=report.get('scope'))
        state.update(test_passed=True,encrypted_browser_storage=m.get('encrypted_browser_storage',False),storage_recovery_verified=bool(m.get('encrypted_browser_storage') and a.reuse),scope=scope,input_suite=suite,full_suite_requested=bool(a.full_suite),focused_selectors_active=[name for name in FOCUSED_LADYBIRD_ENV if os.getenv(name)])
        (guest/'session.json').write_text(json.dumps(state,indent=2)+'\n');print('PASS disposable mobile browser',tag,flush=True)
    finally:
        if not (a.leave_running and passed):
            try:
                if getattr(q,'input',None) is not None:q.send('quit')
                else:ctl('stop',tag)
            except Exception:ctl('stop',tag)
        q.close()
        if fixture_context:fixture_context.__exit__(None,None,None)
        if old_site_route_flag is None:
            os.environ.pop(site_route_flag,None)
        else:
            os.environ[site_route_flag]=old_site_route_flag
        # New one-shot tests are disposable fixtures: unregister and remove
        # their exact generated bundle so repeated browser runs do not fill
        # the UTM library. A named --reuse fixture remains available to reuse.
        if registered and not a.reuse and not (a.leave_running and passed):
            assert bundle.parent==guest and bundle.name=='Mobile-Browser-'+tag[:8]+'.utm'
            if (not passed or os.getenv('LADYBIRD_KEEP_TRACE')) and (data/'trace.log').is_file():
                trace_name=('failed-' if not passed else 'captured-')+tag+'-trace.log'
                shutil.copy2(data/'trace.log',guest/trace_name)
            status=listed_status(tag)
            if status!='stopped':
                stopped=ctl('stop',tag,'--force')
                assert stopped.returncode==0,stopped.stderr
                deadline=time.monotonic()+45
                while time.monotonic()<deadline:
                    status=listed_status(tag)
                    if status=='stopped':break
                    time.sleep(.25)
                else:raise TimeoutError('new disposable browser VM did not stop for cleanup')
            deleted=ctl('delete',tag)
            assert deleted.returncode==0,deleted.stderr
            if bundle.exists():shutil.rmtree(bundle)
            state['disposable_fixture_deleted']=True
            (guest/'session.json').write_text(json.dumps(state,indent=2)+'\n')
if __name__=='__main__':main()
