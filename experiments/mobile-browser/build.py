#!/usr/bin/env python3
"""Opt-in phone NetSurf + existing phone apps, fresh disposable disks only.

Public SDK, driver code and block configuration are read-only inputs. Never read
the installation manifest, installed vault ELF, any VM disk or personal app data.
"""
import argparse,hashlib,importlib.util,json,os,shutil,struct,subprocess,sys
from pathlib import Path
import xml.etree.ElementTree as ET
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'tests'),str(ROOT/'experiments/netsurf-native'),str(ROOT/'experiments/mobile-browser')]
from build import frontend,export_licenses,run as browser_run
from network import build_worker
import desktop_simplex_network
import input_driver_build
from prepare_ladybird_sdk import resolve_mobile_inputs,validate_overlay_inputs
sys.path.insert(0, str(ROOT/'experiments/ladybird-native-sites'))
from elf_contract import require_initialized_setvar_symbols
from worker_slots import WORKER_DOMAINS, worker_region

def validate_ladybird_root_cnode(inputs):
    config_path=Path(inputs)/'sdk/board/qemu_virt_aarch64_el1/smp-debug/include/kernel/gen_config.json'
    config=json.loads(config_path.read_text())
    bits=int(config.get('ROOT_CNODE_SIZE_BITS',0))
    assert bits>=18,f'Ladybird phone profile requires CNode-18 or larger (found {bits}); prepare the dedicated phone SDK with experiments/mobile-browser/prepare_ladybird_sdk.py'
    cores=int(config.get('MAX_NUM_NODES',0))
    assert cores>=4,f'Ladybird phone profile requires an SDK configured for four CPU cores; rebuild with experiments/hvf-smp/build.py 4 --root-cnode-bits 18 (found {cores})'
    return bits,cores

def validate_mobile_https_worker_manifest(manifest, artifact_name, artifact_sha256):
    """Reject a browser worker built for NetSurf's shared TCP page layout."""
    worker = manifest.get('mobile_https_worker')
    assert isinstance(worker, dict), 'mobile HTTPS worker contract is missing'
    assert worker.get('artifact') == artifact_name, 'mobile HTTPS worker artifact name mismatch'
    assert worker.get('tcp_layout') == 'private-slot-4', 'mobile HTTPS worker must use private-slot-4'
    assert 'desktop-tcp' in worker.get('features', []), 'mobile HTTPS worker must enable desktop-tcp'
    assert manifest.get('artifacts', {}).get(artifact_name) == artifact_sha256, 'mobile HTTPS worker artifact hash mismatch'

def has_upstream_webassembly(manifest):
    """Expose the linked upstream interpreter capability in the phone image manifest."""
    return bool(manifest.get('native_webassembly_candidate',False))

def attach_browser_tick(system):
    """Give Ladybird a timer-driven wake source without a polling loop."""
    tick=ET.SubElement(system,'protection_domain',name='browser_tick',priority='96',budget='100',period='10000',stack_size='0x4000')
    ET.SubElement(tick,'program_image',path='ticker.elf')
    return ('browser_tick',0,False)

def validate_browser_tick(system):
    tick=system.find("protection_domain[@name='browser_tick']")
    assert tick is not None and tick.get('priority')=='96' and tick.get('budget')=='100' and tick.get('period')=='10000'
    assert tick.find('program_image').get('path')=='ticker.elf' and tick.findall('map')==[]
    links=[]
    for channel in system.findall('channel'):
        ends={(end.get('pd'),end.get('id')) for end in channel.findall('end')}
        if ('native_browser','2') in ends:links.append(ends)
    assert links==[{('native_browser','2'),('browser_tick','0')}],links
    timer_links=[]
    for channel in system.findall('channel'):
        ends={(end.get('pd'),end.get('id')) for end in channel.findall('end')}
        if ('browser_tick','1') in ends:
            caller=channel.find("end[@pd='browser_tick']")
            timer_links.append((ends,caller.get('pp')))
    assert timer_links==[({('browser_tick','1'),('timer_driver','9')},'true')],timer_links

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--inputs',type=Path,help='prepared public UTM inputs; for Ladybird these must include the recorded CNode-18 overlay')
    p.add_argument('--ladybird-base-inputs',type=Path,help='public UTM inputs before the CNode-18 overlay; enables one-step Ladybird SDK preparation')
    p.add_argument('--ladybird-sdk-build',type=Path,default=ROOT/'build/mobile-browser/ladybird-sdk-cnode18-4')
    p.add_argument('--ladybird-sdk-overlay',type=Path,default=ROOT/'build/mobile-browser/ladybird-cnode18-env')
    p.add_argument('--build-ladybird-sdk',action='store_true',help='build the pinned CNode-18/four-core SDK if it is not already available')
    for name in ('storage','composer','output'):p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--ladybird',action='store_true',help='use the native Ladybird mobile renderer and its HTTPS worker')
    p.add_argument('--ladybird-workers',action='store_true',help='include the isolated one-slot native dedicated-worker service')
    p.add_argument('--ladybird-stage',type=Path,help='Ladybird build stage to embed (defaults to native-sites); use a disposable candidate stage for experiments')
    p.add_argument('--browser-storage',action='store_true',help='opt in to upstream origin storage backed by the isolated encrypted vault service')
    p.add_argument('--browser-storage-stage',type=Path,help='candidate stage produced by experiments/ladybird-native-sites/storage_profile.py')
    p.add_argument('--resume',action='store_true');p.add_argument('--observe',action='store_true',help='disposable-only UI observation; never personal data')
    p.add_argument('--maps',action='store_true',help='add the shared offline map renderer and private phone adapter')
    p.add_argument('--map-storage',action='store_true',help='two pinned public regions on a separate disposable disk')
    p.add_argument('--map-private',action='store_true',help='opt-in app-scoped encrypted saved places; disposable data only')
    p.add_argument('--maps-os-unlock',action='store_true',help='fresh wrapped OS vault; supervised Maps key/memory lock lifecycle')
    p.add_argument('--gated-agent',type=Path,help='public test-only SimpleX ELF with simplex_wait_for_vault; required for the OS-unlock profile')
    p.add_argument('--map-import',action='store_true',help='fresh local-pack import and transactional update fixture')
    p.add_argument('--map-walk-graph',type=Path,help='public bounded walking graph for the disposable local region')
    p.add_argument('--map-address-index',type=Path,help='public NXADDR01 index for disposable Liechtenstein Files fixtures')
    p.add_argument('--map-large-import',action='store_true',help='stream bounded paged-region bundles through Files on a fresh 384 MiB map disk')
    p.add_argument('--map-files-fixture',action='store_true',help='seed only public disposable sample packs; never personal data')
    p.add_argument('--map-files',action='store_true',help='trusted selected-file picker with public disposable sample files')
    a=p.parse_args();out=a.output.resolve()
    ladybird_stage=(a.ladybird_stage or ROOT/'build/ladybird-native-sites').resolve()
    if a.ladybird_stage and not ladybird_stage.is_relative_to(ROOT/'build'):
        p.error('--ladybird-stage must be a build stage inside this worktree')
    if a.ladybird_stage and not a.ladybird:
        p.error('--ladybird-stage requires --ladybird')
    if not a.ladybird_sdk_overlay.resolve().is_relative_to(ROOT/'build/mobile-browser'):
        p.error('Ladybird SDK overlay output must stay under this worktree build/mobile-browser directory')
    try:
        inputs,_=resolve_mobile_inputs(a.inputs,a.ladybird,a.ladybird_base_inputs,
            a.ladybird_sdk_build,a.ladybird_sdk_overlay,a.build_ladybird_sdk)
    except ValueError as error:
        p.error(str(error))
    sdk_configuration=validate_ladybird_root_cnode(inputs) if a.ladybird else None
    sdk_root_cnode_size_bits=sdk_configuration[0] if sdk_configuration else None
    sdk_max_num_nodes=sdk_configuration[1] if sdk_configuration else None
    sdk_overlay_path=inputs.parent/'ladybird-sdk-overlay.json' if a.ladybird else None
    sdk_overlay_manifest=None
    sdk_overlay_manifest_sha256=None
    if a.ladybird:
        try:
            sdk_overlay_manifest=validate_overlay_inputs(inputs)
        except ValueError as error:
            p.error(str(error))
        assert sdk_overlay_manifest.get('sdk_root_cnode_size_bits')==sdk_root_cnode_size_bits
        assert sdk_overlay_manifest.get('sdk_max_num_nodes')==sdk_max_num_nodes
        assert Path(sdk_overlay_manifest.get('sdk_path','')).resolve()==(inputs/'sdk').resolve()
        assert hashlib.sha256((inputs/'sdk/bin/microkit').read_bytes()).hexdigest()==sdk_overlay_manifest.get('composer_sha256')
        assert hashlib.sha256((inputs/'sdk/board/qemu_virt_aarch64_el1/smp-debug/include/kernel/gen_config.json').read_bytes()).hexdigest()==sdk_overlay_manifest.get('sdk_config_sha256')
        sdk_overlay_manifest_sha256=hashlib.sha256(sdk_overlay_path.read_bytes()).hexdigest()
    if a.browser_storage and not a.ladybird:p.error('--browser-storage requires --ladybird')
    if a.ladybird_workers and not a.ladybird:p.error('--ladybird-workers requires --ladybird')
    if a.ladybird_workers and a.browser_storage and not a.maps_os_unlock:
        p.error('the worker-enabled storage profile requires OS unlock supervision')
    if a.browser_storage and not a.browser_storage_stage:p.error('--browser-storage requires --browser-storage-stage')
    if a.browser_storage_stage and not a.browser_storage:p.error('--browser-storage-stage requires --browser-storage')
    browser_storage_manifest=None
    if a.browser_storage:
        browser_storage_stage=a.browser_storage_stage.resolve()
        if not browser_storage_stage.is_relative_to(ROOT/'build'):
            p.error('--browser-storage-stage must stay inside this worktree build directory')
        sys.path.insert(0,str(ROOT/'experiments/ladybird-native-sites'))
        from storage_freshness import validate_storage_freshness
        try:
            validate_storage_freshness(browser_storage_stage,ROOT/'build/ladybird-native-sites')
        except (OSError,ValueError,json.JSONDecodeError) as error:
            p.error(str(error))
        browser_storage_manifest=json.loads((browser_storage_stage/'browser-storage-build.json').read_text())
        assert browser_storage_manifest.get('profile')=='disposable-encrypted-browser-storage'
        assert browser_storage_manifest.get('key')=='storage-test-only'
        assert browser_storage_manifest.get('desktop_window_adapter') is True
        assert browser_storage_manifest.get('mobile_window_adapter') is True
        assert browser_storage_manifest.get('saved_data_used') is False
        assert browser_storage_manifest.get('regular_vm_touched') is False
        assert browser_storage_manifest.get('pixel_wifi_touched') is False
        assert browser_storage_manifest.get('runtime_verified') is False
        for name in ('ladybird_desktop.elf','ladybird_mobile_storage.elf','https-worker.elf','https-worker-mobile.elf'):
            artifact_sha256=hashlib.sha256((browser_storage_stage/name).read_bytes()).hexdigest()
            assert artifact_sha256==browser_storage_manifest['artifacts'][name]
            if name == 'https-worker-mobile.elf':
                validate_mobile_https_worker_manifest(browser_storage_manifest, name, artifact_sha256)
    if a.map_walk_graph and not a.map_address_index:p.error('--map-walk-graph requires --map-address-index')
    if a.map_address_index and not a.map_large_import:p.error('--map-address-index requires --map-large-import')
    if a.map_large_import and not a.map_files:p.error('--map-large-import requires --map-files')
    if a.map_files_fixture and not a.map_files:p.error('--map-files-fixture requires --map-files')
    if a.map_files and not a.map_import:p.error('--map-files requires --map-import')
    if a.map_import and not a.maps_os_unlock:p.error('--map-import requires --maps-os-unlock')
    if a.maps_os_unlock and (not a.gated_agent or not a.gated_agent.is_file()):p.error('--maps-os-unlock requires a public --gated-agent ELF')
    if a.maps_os_unlock:
        provenance=json.loads((a.composer.resolve().parents[2]/'provenance.json').read_text())
        if a.ladybird and not provenance.get('arm64_initialiser_copy_slot'):
            p.error('rebuild the mobile composer with the ARM64 CapDL copy-slot fix and pass its path via --composer')
        managed=['offline_map','map_store']+(['files_picker'] if a.map_files else [])+['messages_app','simplex_agent','photo_reader','photo_worker','transcript_worker']+(['native_browser','browser_https','image_decoder'] if a.ladybird else [])+(list(WORKER_DOMAINS) if a.ladybird_workers else [])
        assert provenance.get('mobile_maps_session') and provenance.get('mobile_browser_storage',False)==a.browser_storage and provenance['service_names']==managed
        assert provenance.get('mobile_ladybird',False)==a.ladybird
        assert provenance['composer_sha256']==hashlib.sha256(a.composer.read_bytes()).hexdigest()
    if a.maps_os_unlock and not a.map_private:p.error('--maps-os-unlock requires --map-private')
    if a.map_storage and not a.maps:p.error('--map-storage requires --maps')
    if a.map_private and not a.map_storage:p.error('--map-private requires --map-storage')
    if not out.is_relative_to(ROOT/'build/mobile-browser') or '.utm' in str(out):p.error('use a worktree build/mobile-browser staging directory')
    if out.exists() and any(out.iterdir()) and not (a.resume and (out/'.disposable-build').is_file()):p.error('use a fresh stage or --resume on a marked stage')
    if (out/'build.json').exists():
        old=json.loads((out/'build.json').read_text());assert old.get('maps_os_unlock',False)==a.maps_os_unlock and old.get('map_import',False)==a.map_import and old.get('map_files',False)==a.map_files and old.get('map_large_import',False)==a.map_large_import and old.get('ladybird',False)==a.ladybird and old.get('encrypted_browser_storage',False)==a.browser_storage,'use a fresh stage when changing key format or browser engine'
    out.mkdir(parents=True,exist_ok=True);(out/'.disposable-build').touch()
    if a.ladybird:shutil.copyfile(sdk_overlay_path,out/'ladybird-sdk-overlay-source.json')
    env=dict(os.environ,PATH='/opt/homebrew/opt/llvm/bin:/opt/homebrew/bin:'+os.environ['PATH'],
        SEL4_PREFIX=str(inputs/'sel4-install'),SEL4_INCLUDE_DIRS=str(inputs/'sdk/board/qemu_virt_aarch64_el1/smp-debug/include'),
        CARGO_TARGET_DIR=str(ROOT/'build/mobile-browser-cargo'),CARGO_BUILD_JOBS='2')
    def run(*args,**kw):subprocess.run(list(map(str,args)),cwd=ROOT,env=kw.pop('env',env),check=True,**kw)
    def cargo(manifest,features,bins,target):
        e=dict(env,CARGO_TARGET_DIR=str(ROOT/'build'/target),CC_aarch64_sel4_microkit='clang',AR_aarch64_sel4_microkit='llvm-ar',ARFLAGS_aarch64_sel4_microkit='--format=gnu',CFLAGS_aarch64_sel4_microkit=f'--target=aarch64-none-elf -ffreestanding -I{ROOT}/experiments/ghc-microkit/freestanding-headers')
        cmd=['cargo','+nightly-2026-09-25','build','--locked','--offline','--release','-Zjson-target-spec','--config',ROOT/'rust/.cargo/config.toml','--manifest-path',ROOT/manifest,'--target',ROOT/'rust/targets/aarch64-sel4-microkit.json','--features',features]
        for name in bins:cmd+=['--bin',name]
        run(*cmd,env=e);return ROOT/'build'/target/'aarch64-sel4-microkit/release'
    system=ET.parse(ROOT/'experiments/hvf-smp/accelerated.system').getroot()
    demo={'client','crasher','server','c_reference'}
    for domain in list(system.findall('protection_domain')):
        if domain.get('name') in demo:system.remove(domain)
    for link in list(system.findall('channel')):
        if any(e.get('pd') in demo for e in link):system.remove(link)
    # Copy public code only; the vault is always newly compiled with a disposable
    # development key or newly enrolled wrapped key. No installed vault ELF or
    # installation.json is inspected.
    for image in {p.get('path') for p in system.iter('program_image')} - {'rust_vault_disk.elf','slint_notes_utm.elf','slint_photo_worker.elf','slint_photo_reader.elf','slint_transcript_worker.elf','rust_messages_agent_app.elf','rust_entropy_rng.elf','rust_clock.elf','input_service.elf'}:
        shutil.copyfile(inputs/'pds'/image,out/image)
    ui_features=('mobile-ladybird' if a.ladybird else 'mobile-netsurf')+',simplex-agent-ui,utm-photo-worker,utm-transcript-worker,utm-device-lock'+(',mobile-maps-os-unlock' if a.maps_os_unlock else ',mobile-maps' if a.maps else '')+(',mobile-map-files' if a.map_files else '')+(',mobile-browser-test' if a.observe else '')
    ui=cargo('experiments/slint-notes/Cargo.toml',ui_features,['slint_notes_utm','slint_photo_worker','slint_photo_reader','slint_transcript_worker'],'mobile-browser-cargo')
    for name in ('slint_notes_utm','slint_photo_worker','slint_photo_reader','slint_transcript_worker'):shutil.copyfile(ui/(name+'.elf'),out/(name+'.elf'))
    backend=cargo('rust/Cargo.toml','storage-test,simplex-agent-vault,utm-slint-input,utm-photo-reader,utm-transcript-worker,utm-device-lock'+(',utm-mobile-browser-storage' if a.browser_storage else '')+(',utm-maps-vault-key' if a.maps_os_unlock else ',utm-maps-private' if a.map_private else '')+(',utm-files-picker-fixture' if a.map_files_fixture else ',utm-files-picker' if a.map_files else '')+(',utm-files-large' if a.map_large_import else ''),['rust_vault_disk','rust_messages_agent_app','rust_entropy_rng','rust_input_service','rust_clock'],'mobile-browser-backends')
    for name in ('rust_vault_disk','rust_messages_agent_app','rust_entropy_rng','rust_clock'):shutil.copyfile(backend/(name+'.elf'),out/(name+'.elf'))
    shutil.copyfile(backend/'rust_input_service.elf',out/'input_service.elf')
    sections=subprocess.check_output(['llvm-readelf','-S',out/'rust_vault_disk.elf'],text=True,env=env)
    assert '.utm_vault_key' not in sections,'installed vault keys are forbidden'
    if a.maps_os_unlock:
        assert a.gated_agent and a.gated_agent.is_file(),'OS-unlock profile requires --gated-agent'
        symbols=subprocess.check_output(['llvm-nm',a.gated_agent],text=True,env=env)
        assert ' simplex_wait_for_vault' in symbols,'SimpleX startup gate missing'
        shutil.copyfile(a.gated_agent,out/'agentstore_probe.elf')
    storage=a.storage.resolve()
    for name in ('blk_driver.elf','blk_virt.elf'):shutil.copyfile(storage/name,out/name)
    config=bytearray((storage/'blk_client_vault.data').read_bytes());assert len(config)==80 and config[:5]==b'sDDF\x02'
    for offset,address in ((8,0x48001000),(24,0x48002000),(40,0x48003000),(64,0x48004000)):struct.pack_into('<Q',config,offset,address)
    cfg=out/'public-block-config.data';cfg.write_bytes(config)
    run('llvm-objcopy','--update-section',f'.blk_client_config={cfg}',out/'rust_vault_disk.elf')
    run(ROOT/'experiments/ghc-microkit/build_wallet_scan_workers.sh',inputs/'sel4-install',out,'--handoff-prime-m1-100',env=dict(env,CARGO_TARGET_DIR=str(ROOT/'build/desktop-apps-wallet')))
    if not (out/'network').exists():desktop_simplex_network.prepare(ROOT,out,inputs,run)
    for name in ('dhcp_client.o','haskell_tcp_service.o','dhcp_client.elf'):(out/'network'/name).unlink(missing_ok=True)
    run('make','-C',out/'network','-j4','dhcp_client.elf',f'NET_SRC={ROOT}/tests/net',f'NET_INCLUDE={ROOT}/tests/net/include',f'MICROKIT_SDK={out}/network/sdk','MICROKIT_BOARD=qemu_virt_aarch64','MICROKIT_CONFIG=smp-debug',f'SDDF={inputs.parent}/sddf-personal-os',f'MBEDTLS_DIR={inputs.parent}/mbedtls-3.6.2','EXTRA_CFLAGS=-DDNS_SERVER_PORT=53 -DDESKTOP_BROWSER_NETWORK=1 -DDESKTOP_PRIVATE_TCP=1'+(' -DLADYBIRD_WORKER_TCP=1' if a.ladybird_workers else ''),'NEXAWAL_UTM_WIDE_RX=1','NEXAWAL_UTM_RX_NOTIFY=1','NEXAWAL_UTM_RX_AHEAD=1')
    for section in ('timer_client_config','net_client_config','lib_sddf_lwip_config'):run('llvm-objcopy','--update-section',f'.{section}={out}/network/{section}.data',out/'network/dhcp_client.elf')
    shutil.copyfile(out/'network/dhcp_client.elf',out/'dhcp_client.elf')
    input_driver_build.build(ROOT,out,inputs,run)
    # Match the phone framebuffer contract by rebuilding the display client.
    import importlib.util
    spec=importlib.util.spec_from_file_location('accelerated_public_gpu',ROOT/'experiments/hvf-smp/accelerated.py');gpu=importlib.util.module_from_spec(spec);spec.loader.exec_module(gpu)
    os.environ['NEXATRODE_SDDF']=str(inputs.parent/'sddf-personal-os')
    gpu_stage=out/'display';gpu_stage.mkdir(exist_ok=True)
    if not (gpu_stage/'gpu/gpu_client.elf').is_file():gpu.build_gpu_from_source(inputs,gpu_stage)
    shutil.copyfile(gpu_stage/'gpu/gpu_client.elf',out/'gpu_client.elf')
    native_fetch_candidate=False
    native_svg_images_candidate=False
    native_trusted_types_candidate=False
    native_history_api_candidate=False
    native_wasm_candidate=False
    upstream_displaylist_candidate=False
    native_fetch_https_probe_candidate=False
    cookie_profile_candidate=None
    mobile_worker_candidate=None
    mobile_worker_image_candidate=None
    mobile_worker_broker_candidate=None
    if a.ladybird:
        ladybird_manifest=json.loads((ladybird_stage/'build.json').read_text())
        # The mobile composer embeds an already-linked native-sites ELF. Its
        # artifact hash alone cannot show whether that ELF was built from the
        # current Ladybird port sources, so reject stale stages before copying
        # them into a phone image.
        stale=[]
        for source_path,expected_sha256 in ladybird_manifest.get('port_sources',{}).items():
            source=Path(source_path)
            if not source.is_file() or hashlib.sha256(source.read_bytes()).hexdigest()!=expected_sha256:
                stale.append(source_path)
        if stale:
            p.error('Ladybird stage is stale; rebuild experiments/ladybird-native-sites/build.py before mobile packaging (first changed input: '+stale[0]+')')
        native_fetch_candidate=bool(ladybird_manifest.get('fetch_api_candidate',False))
        native_svg_images_candidate=bool(ladybird_manifest.get('svg_images_candidate',False))
        native_trusted_types_candidate=bool(ladybird_manifest.get('trusted_types_candidate',False))
        native_history_api_candidate=bool(ladybird_manifest.get('native_history_api_candidate',False))
        native_wasm_candidate=has_upstream_webassembly(ladybird_manifest)
        upstream_displaylist_candidate=bool(ladybird_manifest.get('upstream_displaylist_candidate',False))
        native_fetch_https_probe_candidate=bool(ladybird_manifest.get('native_fetch_https_probe_candidate',False))
        cookie_profile_candidate=ladybird_manifest.get('cookie_profile')
        assert ladybird_manifest.get('mobile_window_adapter') and ladybird_manifest.get('mobile_css_width')==360 and ladybird_manifest.get('mobile_scale')==3
        if a.ladybird_workers:
            image_path=ladybird_stage/'worker-agent-image-candidate.json'
            broker_path=ladybird_stage/'https-worker-multiclient-candidate.json'
            if not image_path.is_file() or not broker_path.is_file():
                p.error('build the mobile worker candidate and service images before packaging')
            if a.browser_storage:
                from storage_freshness import storage_worker_candidate
                try:
                    _, mobile_worker_candidate=storage_worker_candidate(browser_storage_stage,ladybird_stage,'mobile')
                except (OSError,ValueError) as error:
                    p.error(str(error))
            else:
                candidate_path=ladybird_stage/'worker-agent-mobile-browser-candidate.json'
                if not candidate_path.is_file():
                    p.error('build the mobile worker browser candidate before packaging')
                mobile_worker_candidate=json.loads(candidate_path.read_text())
            mobile_worker_image_candidate=json.loads(image_path.read_text())
            mobile_worker_broker_candidate=json.loads(broker_path.read_text())
            if mobile_worker_broker_candidate.get('worker_slots') != len(WORKER_DOMAINS):
                p.error('mobile worker pool requires a matching HTTPS broker build')
            if (mobile_worker_candidate.get('target')!='mobile' or
                mobile_worker_candidate.get('base_build_manifest_sha256')!=hashlib.sha256((ladybird_stage/'build.json').read_bytes()).hexdigest()):
                p.error('stale mobile worker browser candidate; rebuild it from this Ladybird stage')
            for record,name in ((mobile_worker_candidate,'mobile worker browser'),
                                (mobile_worker_image_candidate,'worker service'),
                                (mobile_worker_broker_candidate,'multi-client HTTPS broker')):
                artifact=Path(record['artifact'])
                if hashlib.sha256(artifact.read_bytes()).hexdigest()!=record.get('sha256'):
                    p.error('stale '+name+' artifact')
            shutil.copyfile(Path(mobile_worker_candidate['artifact']),out/'browser.elf')
            shutil.copyfile(Path(mobile_worker_image_candidate['artifact']),out/'browser-worker.elf')
            shutil.copyfile(Path(mobile_worker_broker_candidate['artifact']),out/'https-worker.elf')
        elif a.browser_storage:
            shutil.copyfile(browser_storage_stage/'ladybird_mobile_storage.elf',out/'browser.elf')
            shutil.copyfile(browser_storage_stage/'https-worker-mobile.elf',out/'https-worker.elf')
        else:
            validate_mobile_https_worker_manifest(
                ladybird_manifest, 'https-worker-mobile.elf',
                hashlib.sha256((ladybird_stage/'https-worker-mobile.elf').read_bytes()).hexdigest())
            for name in ('ladybird_mobile.elf','https-worker-mobile.elf'):
                assert hashlib.sha256((ladybird_stage/name).read_bytes()).hexdigest()==ladybird_manifest['artifacts'][name]
            shutil.copyfile(ladybird_stage/'ladybird_mobile.elf',out/'browser.elf');shutil.copyfile(ladybird_stage/'https-worker-mobile.elf',out/'https-worker.elf')
        require_initialized_setvar_symbols(out/'browser.elf',(
            'paint_frame','mobile_browser_frame','mobile_browser_input',
            'mobile_browser_state','https_upload','image_decode_slot','native_gc_pool_size','native_heap_size'))
        if a.ladybird_workers:
            require_initialized_setvar_symbols(out/'browser.elf',('browser_worker_agent_page','browser_worker_agent_page_2'))
            require_initialized_setvar_symbols(out/'browser-worker.elf',('browser_worker_agent_page','https_upload','native_gc_pool_size'))
        image_decoder=ladybird_stage/'image_decoder.elf'
        assert image_decoder.is_file() and hashlib.sha256(image_decoder.read_bytes()).hexdigest()==ladybird_manifest['artifacts']['image_decoder.elf']
        shutil.copyfile(image_decoder,out/'image_decoder.elf')
        require_initialized_setvar_symbols(out/'image_decoder.elf',('image_decode_slot',))
        tick_stage=ROOT/'build/ladybird-native-window'
        tick_manifest=json.loads((tick_stage/'build.json').read_text())
        ticker=tick_stage/'ticker.elf'
        assert hashlib.sha256(ticker.read_bytes()).hexdigest()==tick_manifest['artifacts']['ticker.elf']
        shutil.copyfile(ticker,out/'ticker.elf')
        shutil.copytree(ladybird_stage/'licenses',out/'ladybird-licenses',dirs_exist_ok=True)
    else:
        base=ROOT/'build/netsurf-native'
        frontend(base,out,inputs,3,https=True,javascript=True,mobile=True)
        build_worker(base,out,inputs,browser_run,desktop=True);export_licenses(base,out,True)
    def pd(name):return system.find(f"protection_domain[@name='{name}']")
    if pd('timer_poller') is not None:pd('timer_poller').set('priority','115')
    def region(name,size,**kw):ET.SubElement(system,'memory_region',name=name,size=hex(size),**kw)
    def mapping(domain,name,va,perms,symbol=None,cached=True):ET.SubElement(domain,'map',mr=name,vaddr=hex(va),perms=perms,cached=str(cached).lower(),**({'setvar_vaddr':symbol} if symbol else {}))
    def channel(left,lid,right,rid,pp=False,notify=False):
        c=ET.SubElement(system,'channel');left_attrs={'pp':'true','notify':'false'} if pp else {};right_attrs={'notify':'false'} if pp and right!='timer_driver' else {}
        if notify:left_attrs['notify']='true';right_attrs['notify']='true'
        ET.SubElement(c,'end',pd=left,id=str(lid),**left_attrs);ET.SubElement(c,'end',pd=right,id=str(rid),**right_attrs)
    # Keep the phone input ring in the diagnostic RAM window beside the
    # browser state page. This lets the disposable UTM lifecycle test tell a
    # UI-side activation miss from a renderer that received but failed to
    # consume the activation after OS unlock.
    browser_regions=[('mobile_browser_frame',0x800000),('browser_heap',0x8000000 if a.ladybird else 0x4000000),('browser_https_heap',0x1000000),('mobile_browser_input',4096),('browser_request',4096),('browser_response',0x205000),('browser_tcp_io',4096),('wallet_tcp_io',4096),('https_upload',0x4000)]
    if a.ladybird:browser_regions.append(('image_decode_slot',0x200000))
    if a.ladybird:browser_regions += [('ladybird_frame',0xa00000),('browser_gc_pool',0x4000000),('browser_vm_stack',0x800000)]
    for name,size in browser_regions:region(name,size,**({'page_size':'0x200000'} if size%0x200000==0 else {}))
    region('mobile_browser_state',4096,phys_addr='0x5fb90000')
    for item in system.findall('memory_region'):
        if item.get('name')=='mobile_browser_input':
            item.set('phys_addr','0x5fb91000')
            break
    browser=ET.SubElement(system,'protection_domain',name='native_browser',priority='96',budget='2000',period='10000',stack_size='0x100000');ET.SubElement(browser,'program_image',path='browser.elf')
    if a.ladybird:
        browser_maps=[('ladybird_frame',0x60000000,'rw','paint_frame'),('mobile_browser_frame',0x61000000,'rw','mobile_browser_frame'),('browser_heap',0x80000000,'rw','native_heap'),('browser_gc_pool',0x68000000,'rw','native_gc_pool'),('browser_vm_stack',0x70000000,'rw','native_vm_stack'),('mobile_browser_input',0x71000000,'rw','mobile_browser_input'),('browser_request',0x72000000,'rw','https_request'),('browser_response',0x73000000,'r','https_response'),('mobile_browser_state',0x74000000,'rw','mobile_browser_state'),('https_upload',0x75000000,'rw','https_upload'),('image_decode_slot',0x77000000,'rw','image_decode_slot')]
    else:
        browser_maps=[('mobile_browser_frame',0x60000000,'rw','browser_frame'),('browser_heap',0x64000000,'rw','browser_heap'),('mobile_browser_input',0x70000000,'rw','input_handoff'),('browser_request',0x71000000,'rw','https_request'),('browser_response',0x72000000,'r','https_response'),('mobile_browser_state',0x73000000,'rw','mobile_state'),('https_upload',0x74000000,'rw','https_upload')]
    for name,va,perms,symbol in browser_maps:
        # The status word is also sampled from guest physical RAM by the UTM
        # lifecycle harness. Keep the shared publication page uncached so the
        # host observer and Slint see the same committed active/viewport state.
        mapping(browser,name,va,perms,symbol,cached=name!='mobile_browser_state')
    if a.ladybird:
        browser.find("map[@mr='browser_gc_pool']").set('setvar_size','native_gc_pool_size')
        browser.find("map[@mr='browser_heap']").set('setvar_size','native_heap_size')
    worker=ET.SubElement(system,'protection_domain',name='browser_https',priority='101',budget='2000',period='10000',stack_size='0x40000');ET.SubElement(worker,'program_image',path='https-worker.elf')
    for name,va,perms,symbol in [('browser_https_heap',0x64000000,'rw','https_heap'),('browser_request',0x68000000,'r','https_request'),('browser_response',0x69000000,'rw','https_response'),('browser_tcp_io',0x70000000,'rw','haskell_tcp_page'),('rtc',0x71000000,'r','https_rtc'),('https_upload',0x72000000,'r','https_upload')]:mapping(worker,name,va,perms,symbol,cached=name!='rtc')
    if a.ladybird:
        decoder=ET.SubElement(system,'protection_domain',name='image_decoder',priority='90',budget='3000',period='10000',stack_size='0x4000')
        ET.SubElement(decoder,'program_image',path='image_decoder.elf')
        mapping(decoder,'image_decode_slot',0x52000000,'rw','image_decode_slot')
    for name,va,perms in [('mobile_browser_frame',0x90000000,'r'),('mobile_browser_input',0x91000000,'rw'),('mobile_browser_state',0x91001000,'r')]:
        mapping(pd('slint_ui'),name,va,perms,name,cached=name!='mobile_browser_state')
    system.find("memory_region[@name='slint_heap']").set('size','0x4000000')
    pd('slint_ui').find("map[@mr='slint_heap']").set('vaddr','0x80000000')
    mapping(pd('dhcp_client'),'browser_tcp_io',0x49001000,'rw','browser_tcp_page');mapping(pd('dhcp_client'),'wallet_tcp_io',0x49002000,'rw','wallet_tcp_page')
    for name in ('wallet_app','scan_worker'):pd(name).find("map[@mr='haskell_tcp_io']").set('mr','wallet_tcp_io')
    if a.observe:
        # QMP reads guest physical RAM directly. Keep this test-only page
        # uncached so UI writes are visible to the host-side verifier without
        # depending on an architecture-specific cache-clean operation.
        region('mobile_ui_observation',8192,phys_addr='0x5fb92000');mapping(pd('slint_ui'),'mobile_ui_observation',0x91002000,'rw','desktop_test_observation',cached=False)
    if a.ladybird:
        browser_tick=attach_browser_tick(system)
    else:
        browser_tick=('timer_driver',9,True)
    channels=[('native_browser',0,'slint_ui',17,False),('native_browser',2,*browser_tick),('native_browser',3,'browser_https',0,False),('native_browser',4,'browser_https',4,True),('native_browser',5,'browser_https',5,True),('browser_https',1,'dhcp_client',8,True),('browser_https',2,'entropy_rng',0,True),('browser_https',3,'timer_driver',10,True)]
    if a.ladybird:channels.append(('native_browser',7,'image_decoder',0,False))
    if a.ladybird:channels.append(('browser_tick',1,'timer_driver',9,True))
    for left,lid,right,rid,pp in channels:channel(left,lid,right,rid,pp)
    if a.ladybird_workers:
        spec=importlib.util.spec_from_file_location('mobile_ladybird_workers',ROOT/'experiments/mobile-browser/ladybird_workers.py')
        mobile_workers=importlib.util.module_from_spec(spec);spec.loader.exec_module(mobile_workers)
        mobile_workers.attach(system)
        mobile_workers.validate(system)
    channel('slint_ui',18,'native_browser',1)
    if a.browser_storage:
        spec=importlib.util.spec_from_file_location('mobile_browser_storage',ROOT/'experiments/mobile-browser/browser_storage.py')
        browser_storage=importlib.util.module_from_spec(spec);spec.loader.exec_module(browser_storage)
        browser_storage.attach(system,mapping,region,channel)
    if a.maps:
        spec=importlib.util.spec_from_file_location('shared_maps_adapter',ROOT/'experiments/desktop-apps/maps.py')
        maps=importlib.util.module_from_spec(spec);spec.loader.exec_module(maps)
        map_pin=maps.build(ROOT,out,inputs,run,mobile=True,storage=a.map_storage,private=a.map_private,session=a.maps_os_unlock,importing=a.map_import,files=a.map_files,files_fixture=a.map_files_fixture,large=a.map_large_import,address_index=a.map_address_index,routing=a.map_walk_graph)
        maps.attach_mobile(system,pd('slint_ui'),mapping,region,channel,storage=a.map_storage,private=a.map_private)
        if a.map_files:
            spec=importlib.util.spec_from_file_location('files_picker_build',ROOT/'experiments/files-picker/build.py');picker=importlib.util.module_from_spec(spec);spec.loader.exec_module(picker)
            picker.attach(system,mapping,region,channel,mobile=True)
        maps.validate_mobile(system)
        if a.maps_os_unlock:
            spec=importlib.util.spec_from_file_location("mobile_maps_session",ROOT/"experiments/mobile-browser/maps_session.py")
            session=importlib.util.module_from_spec(spec);spec.loader.exec_module(session)
            session.attach(ROOT,system,out,mapping,region,channel,inputs,run,include_browser_storage=a.browser_storage)
    if a.map_files:picker.validate(system)
    validate(system,a.observe,a.ladybird,a.browser_storage,a.ladybird_workers)
    ET.indent(system);ET.ElementTree(system).write(out/'mobile.system',encoding='utf-8',xml_declaration=True)
    run(a.composer.resolve(),out/'mobile.system','--board','qemu_virt_aarch64_el1','--config','smp-debug','--search-path',out,'-o',out/'loader.img','-r',out/'report.txt',env=dict(env,MICROKIT_SDK=str(inputs/'sdk')))
    sources=[ROOT/'experiments/hvf-smp/accelerated.system',ROOT/'rust/Cargo.toml',ROOT/'experiments/slint-notes/Cargo.toml',ROOT/'experiments/slint-notes/ui/full_suite.slint',ROOT/'experiments/slint-notes/src/utm.rs',ROOT/'experiments/slint-notes/src/mobile_browser_utm.rs',Path(__file__)]
    # The keyboard edge policy and release routing are part of the lock build.
    sources += [ROOT/'experiments/slint-notes/src/lib.rs',ROOT/'experiments/slint-notes/src/lock_input.rs',ROOT/'rust/src/input_service.rs',ROOT/'rust/src/input_protocol.rs']
    sources += [ROOT/'tests/input_driver_build.py',ROOT/'tests/input/driver.c',ROOT/'tests/input/input_handoff.h',ROOT/'tests/input/Makefile']
    sources += [x for x in (ROOT/('experiments/ladybird-native-sites' if a.ladybird else 'experiments/netsurf-native')).rglob('*') if x.is_file() and '__pycache__' not in str(x)]
    if a.ladybird:sources += [ladybird_stage/'build.json',ROOT/'build/ladybird-native-window/build.json',ROOT/'experiments/ladybird-native-window/ticker.c',ROOT/'experiments/mobile-browser/prepare_ladybird_sdk.py',ROOT/'tests/mobile_ladybird_input.py',ROOT/'tests/mobile_ladybird_sdk_test.py']
    if a.ladybird_workers:
        sources += [ROOT/'experiments/mobile-browser/ladybird_workers.py',image_path,broker_path]
        sources += [ROOT/'tests/net/dhcp_client.c',ROOT/'tests/net/haskell_tcp_service.c',
                    ROOT/'tests/net/include/haskell_tcp_protocol.h',ROOT/'tests/net/include/desktop_tcp_wire.h',
                    ROOT/'tests/net/include/dhcp_client.h',ROOT/'tests/net/include/dns_slot_state.h']
        if not a.browser_storage:
            sources.append(candidate_path)
    if a.ladybird and not a.browser_storage and ladybird_stage != (ROOT/'build/ladybird-native-sites').resolve():
        sources += [p for p in (ROOT/'experiments/ladybird-native-fragments').rglob('*') if p.is_file() and '__pycache__' not in str(p)]
    if a.browser_storage:
        sources += [ROOT/'experiments/mobile-browser/browser_storage.py',ROOT/'experiments/mobile-browser/README.md',ROOT/'experiments/ladybird-native-sites/storage_profile.py',ROOT/'experiments/ladybird-native-sites/cookie_profile.py',ROOT/'experiments/ladybird-native-network-next/cookie_js_prepare.py',ROOT/'experiments/ladybird-native-network-next/cookie_worker_build.py',ROOT/'experiments/ladybird-native-network-next/network.py',ROOT/'experiments/ladybird-native-network-next/system_compose.py',ROOT/'experiments/ladybird-native-network-next/browser_storage_adapter.inc',ROOT/'experiments/ladybird-native-network-next/browser_storage_rpc.cpp',ROOT/'experiments/ladybird-native-network-next/browser_storage_ipc.c',ROOT/'experiments/ladybird-native-network-next/storage_desktop_link.py',ROOT/'rust/src/vault_disk.rs',ROOT/'rust/src/browser_storage_record.rs',ROOT/'rust/src/vault_layout.rs',ROOT/'tests/mobile_browser_storage_contract_test.py']
    sources += [ROOT/'experiments/mobile-browser/lab.html',ROOT/'tests/mobile_browser_utm.py',ROOT/'tests/mobile_browser_input.py',ROOT/'tests/mobile_ladybird_input.py']
    digest=lambda x:hashlib.sha256(x.read_bytes()).hexdigest()
    if a.maps:
        sources += [x for x in (ROOT/'experiments/comaps-native').rglob('*') if x.is_file() and '__pycache__' not in str(x)]
        sources += [ROOT/'experiments/desktop-apps/maps.py',ROOT/'experiments/slint-notes/src/mobile_maps_utm.rs',ROOT/'experiments/slint-notes/assets/icons/maps.svg',ROOT/'tests/mobile_maps_input.py',ROOT/'tests/mobile_maps_contract_test.py']
        sources += [ROOT/'tests/comaps_details_utm.py',ROOT/'tests/comaps_interaction_test.c']
        sources += [ROOT/'tests/comaps_search_utm.py',ROOT/'tests/comaps_search_test.c',ROOT/'tests/comaps_catalogue_test.c',ROOT/'tests/comaps_region_search_host.py',ROOT/'tests/comaps_regions_utm.py',ROOT/'tests/comaps_io_utm.py',ROOT/'tests/comaps_loading_input.py',ROOT/'tests/comaps_spatial_host.py',ROOT/'tests/comaps_spatial_test.c']
    profile=('mobile-ladybird-workers-storage-os-unlock' if a.ladybird_workers and a.browser_storage else
             'mobile-ladybird-workers-os-unlock' if a.ladybird_workers and a.maps_os_unlock else
             'mobile-ladybird-workers' if a.ladybird_workers else
             'mobile-ladybird-storage-os-unlock' if a.browser_storage and a.maps_os_unlock else
             'mobile-ladybird-storage' if a.browser_storage else
             'mobile-maps-os-unlock' if a.maps_os_unlock else
             'mobile-ladybird-maps' if a.ladybird and a.maps else
             'mobile-ladybird' if a.ladybird else
             'mobile-netsurf-maps' if a.maps else 'mobile-netsurf')
    manifest=dict(profile=profile,browser_engine='Ladybird' if a.ladybird else 'NetSurf',ladybird=a.ladybird,ladybird_workers=a.ladybird_workers,sdk_root_cnode_size_bits=sdk_root_cnode_size_bits,sdk_max_num_nodes=sdk_max_num_nodes,sdk_overlay_manifest_sha256=sdk_overlay_manifest_sha256,native_fetch_candidate=native_fetch_candidate,native_fetch_https_probe_candidate=native_fetch_https_probe_candidate,native_svg_images_candidate=native_svg_images_candidate,native_trusted_types_candidate=native_trusted_types_candidate,native_history_api_candidate=native_history_api_candidate,native_wasm_candidate=native_wasm_candidate,upstream_displaylist_candidate=upstream_displaylist_candidate,maps=a.maps,saved_data_used=False,development_storage_key=not a.maps_os_unlock,maps_os_unlock=a.maps_os_unlock,encrypted_browser_storage=a.browser_storage,browser_processes_restart_on_os_lock=a.maps_os_unlock,map_import=a.map_import,map_files=a.map_files,map_files_fixture=a.map_files_fixture,map_large_import=a.map_large_import,observation=a.observe,resolution=[1080,2340],browser_css_width=360,browser_scale=3,javascript=True,https=True,certificate_verification=True,private_tcp_slot=4,full_session_lock=False,source_commit=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip(),sources={str(x.relative_to(ROOT)):digest(x) for x in sources},artifacts={x.name:digest(x) for x in out.glob('*.elf')},composer_sha256=digest(a.composer.resolve()),loader_sha256=digest(out/'loader.img'))
    if a.ladybird_workers:
        manifest['ladybird_worker_runtime']={'profile':'two dedicated workers with independent mailboxes, HTTPS lanes, timers and private VM memory','browser_candidate_sha256':mobile_worker_candidate['sha256'],'worker_image_sha256':mobile_worker_image_candidate['sha256'],'broker_image_sha256':mobile_worker_broker_candidate['sha256'],'runtime_tested':False,'saved_data_used':False}
    if cookie_profile_candidate is not None:manifest['cookie_profile_candidate']=cookie_profile_candidate
    if a.maps:manifest['map_region']=map_pin
    if a.map_storage:
        manifest['map_private']=a.map_private;manifest['map_storage']=True;manifest['map_pack_sha256']=digest(out/'maps.img')
        manifest['sources']['tests/map_storage_fixture.py']=digest(ROOT/'tests/map_storage_fixture.py')
    if a.map_import:
        manifest['sources'].update({str(x.relative_to(ROOT)):digest(x) for x in [ROOT/'tests/maps_import_utm.py',ROOT/'tests/maps_import_test.c',ROOT/'tests/maps_import_format_test.py']})
    if a.map_private:
        manifest['maps_private_scope']='separate app-scoped passphrase; random wrapped key; two authenticated ciphertext banks; locks on hide and 60s idle; not full-session key eviction'
        manifest['sources'].update({str(x.relative_to(ROOT)):digest(x) for x in [ROOT/'rust/src/record_crypto.rs',ROOT/'rust/src/vault_key_prototype.rs',ROOT/'rust/src/entropy_rng.rs',ROOT/'tests/comaps_private_utm.py',ROOT/'tests/comaps_private_contract_test.py']})
    if a.maps_os_unlock:
        manifest['gated_agent_sha256']=digest(a.gated_agent)
        manifest['maps_private_scope']='OS-derived Maps key; root eviction and supervised Maps/store writable-page scrubbing on OS lock; UI renderer and other phone app RAM are outside erasure scope'
        extra=[ROOT/'experiments/desktop-integrated/build_composer.py',ROOT/'experiments/mobile-browser/maps_lock.c',ROOT/'experiments/mobile-browser/maps_session.py',ROOT/'experiments/desktop-simplex/session.h',ROOT/'experiments/slint-notes/src/device_lock_utm.rs',ROOT/'experiments/slint-notes/src/mobile_browser_utm.rs',ROOT/'rust/src/vault_crypto.rs',ROOT/'rust/src/vault_disk.rs',ROOT/'tests/mobile_maps_session_utm.py',ROOT/'experiments/ghc-microkit/simplex_vault_gate.c',ROOT/'tests/build_simplex_vault_gate.py']
        manifest['sources'].update({str(x.relative_to(ROOT)):digest(x) for x in extra})
    if a.map_files:manifest['sources'].update({str(x.relative_to(ROOT)):digest(x) for x in list((ROOT/'experiments/files-picker').glob('*'))+[ROOT/'tests/maps_files_test.py',ROOT/'tests/maps_files_contract_test.py',ROOT/'tests/maps_files_store_test.c',ROOT/'tests/maps_files_utm.py',ROOT/'rust/src/vault_protocol.rs'] if x.is_file()})
    if a.map_large_import:manifest['sources'].update({str(x.relative_to(ROOT)):digest(x) for x in [ROOT/'rust/src'/n for n in ('lib.rs','files_catalogue.rs','vault_files.rs','files_read_cache.rs','vault_photo_access.rs')]+[ROOT/'tests'/n for n in ('maps_large_utm.py','maps_large_test.py','maps_large_store_test.c')]})
    if a.browser_storage:
        candidate_manifest=browser_storage_stage/'browser-storage-build.json'
        shutil.copyfile(candidate_manifest,out/'browser-storage-source.json')
        manifest['browser_storage_candidate']={'manifest_sha256':digest(candidate_manifest),'mobile_elf_sha256':digest(browser_storage_stage/'ladybird_mobile_storage.elf'),'mobile_https_worker_sha256':digest(browser_storage_stage/'https-worker-mobile.elf'),'profile':browser_storage_manifest['profile']}
        if a.ladybird_workers:
            worker_manifest=browser_storage_stage/'worker-agent-mobile-storage-candidate.json'
            shutil.copyfile(worker_manifest,out/'browser-worker-storage-source.json')
            manifest['browser_storage_candidate']['worker_storage_manifest_sha256']=digest(worker_manifest)
    (out/'build.json').write_text(json.dumps(manifest,indent=2)+'\n');print('PASS mobile browser with existing phone apps; disposable '+('wrapped OS vault' if a.maps_os_unlock else 'development key'),flush=True)

def validate(system,observe=False,ladybird=False,browser_storage=False,ladybird_workers=False):
    domains={p.get('name'):p for p in system.iter('protection_domain')}
    sizes={m.get('name'):int(m.get('size').replace('_',''),0) for m in system.findall('memory_region')}
    if ladybird:validate_browser_tick(system)
    for name,domain in domains.items():
        ranges=sorted((int(m.get('vaddr').replace('_',''),0),sizes[m.get('mr')],m.get('mr')) for m in domain.findall('map'))
        for (address,size,mr),(next_address,_,next_mr) in zip(ranges,ranges[1:]):
            assert address+size<=next_address,(name,mr,next_mr,'overlapping mappings')
    maps=lambda n:{m.get('mr'):m for m in domains[n].findall('map')}
    expected_browser={'ladybird_frame','mobile_browser_frame','browser_heap','browser_gc_pool','browser_vm_stack','mobile_browser_input','browser_request','browser_response','mobile_browser_state','https_upload'} if ladybird else {'mobile_browser_frame','browser_heap','mobile_browser_input','browser_request','browser_response','mobile_browser_state','https_upload'}
    if ladybird:expected_browser.add('image_decode_slot')
    if browser_storage:expected_browser.add('browser_transfer')
    if ladybird_workers:expected_browser.update(worker_region('worker_agent_page', i) for i in range(len(WORKER_DOMAINS)))
    assert set(maps('native_browser'))==expected_browser
    expected_broker={'browser_https_heap','browser_request','browser_response','browser_tcp_io','rtc','https_upload'}
    if ladybird_workers:
        expected_broker.update(worker_region(region, i) for i in range(len(WORKER_DOMAINS))
                               for region in ('worker_https_request','worker_https_response','worker_https_upload','worker_tcp_io'))
    assert set(maps('browser_https'))==expected_broker
    browser_permissions=dict(mobile_browser_frame='rw',browser_heap='rw',mobile_browser_input='rw',browser_request='rw',browser_response='r',mobile_browser_state='rw',https_upload='rw')
    if ladybird:browser_permissions.update(ladybird_frame='rw',browser_gc_pool='rw',browser_vm_stack='rw',image_decode_slot='rw')
    if browser_storage:browser_permissions['browser_transfer']='rw'
    if ladybird_workers:
        browser_permissions.update((worker_region('worker_agent_page', i), 'rw') for i in range(len(WORKER_DOMAINS)))
    assert {n:m.get('perms') for n,m in maps('native_browser').items()}==browser_permissions
    browser_https_permissions=dict(browser_https_heap='rw',browser_request='r',browser_response='rw',browser_tcp_io='rw',rtc='r',https_upload='r')
    if ladybird_workers:
        for i in range(len(WORKER_DOMAINS)):
            browser_https_permissions.update((worker_region(region, i), perms) for region, perms in
                (('worker_https_request','r'),('worker_https_response','rw'),('worker_https_upload','r'),('worker_tcp_io','rw')))
    assert {n:m.get('perms') for n,m in maps('browser_https').items()}==browser_https_permissions
    if ladybird_workers:
        spec=importlib.util.spec_from_file_location('mobile_ladybird_workers',ROOT/'experiments/mobile-browser/ladybird_workers.py')
        module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);module.validate(system)
    if ladybird:
        regions={m.get('name'):int(m.get('size'),0) for m in system.findall('memory_region')}
        assert regions['browser_heap']==0x8000000 and regions['browser_gc_pool']==0x4000000 and regions['image_decode_slot']==0x200000
        assert maps('native_browser')['browser_heap'].get('setvar_size')=='native_heap_size'
        assert maps('native_browser')['browser_gc_pool'].get('setvar_size')=='native_gc_pool_size'
        assert {name:int(item.get('vaddr'),0) for name,item in maps('native_browser').items() if name in ('browser_heap','browser_gc_pool','browser_vm_stack','mobile_browser_input','browser_request','browser_response','mobile_browser_state','https_upload')}=={
            'browser_heap':0x80000000,'browser_gc_pool':0x68000000,'browser_vm_stack':0x70000000,
            'mobile_browser_input':0x71000000,'browser_request':0x72000000,'browser_response':0x73000000,
            'mobile_browser_state':0x74000000,'https_upload':0x75000000}
        assert maps('native_browser')['image_decode_slot'].get('vaddr')=='0x77000000'
        assert maps('native_browser')['image_decode_slot'].get('perms')=='rw'
        assert maps('image_decoder')['image_decode_slot'].get('vaddr')=='0x52000000'
        assert set(maps('image_decoder'))=={'image_decode_slot'} and maps('image_decoder')['image_decode_slot'].get('perms')=='rw'
        decoder_channel=[c for c in system.findall('channel') if {(e.get('pd'),e.get('id')) for e in c.findall('end')}=={('native_browser','7'),('image_decoder','0')}]
        assert len(decoder_channel)==1 and not any(e.get('pp')=='true' for e in decoder_channel[0])
    private_and_services=('vault','wallet_app','simplex_agent','messages_app','image_decoder')+WORKER_DOMAINS+('offline_map','map_store','files_picker')
    for name in private_and_services:
        if name not in domains:continue
        shared=(set(maps('native_browser'))|set(maps('browser_https')))&set(maps(name))
        allowed=({'browser_transfer'} if browser_storage and name=='vault' else
                 {'image_decode_slot'} if ladybird and name=='image_decoder' else
                 {worker_region(region, WORKER_DOMAINS.index(name)) for region in
                  ('worker_agent_page','worker_https_request','worker_https_response','worker_https_upload')}
                 if ladybird_workers and name in WORKER_DOMAINS else set())
        assert shared==allowed,(name,shared,allowed)
    assert maps('slint_ui')['mobile_browser_frame'].get('perms')=='r'
    assert maps('slint_ui')['mobile_browser_state'].get('perms')=='r'
    assert maps('native_browser')['mobile_browser_state'].get('cached')=='false'
    assert maps('slint_ui')['mobile_browser_state'].get('cached')=='false'
    assert maps('browser_https')['rtc'].get('perms')=='r'
    assert maps('wallet_app')['wallet_tcp_io'].get('perms')=='rw'
    assert ('mobile_ui_observation' in maps('slint_ui'))==observe
    if observe:
        observation_map=maps('slint_ui').get('mobile_ui_observation')
        assert observation_map is not None and observation_map.get('cached')=='false', 'QMP-visible UI observation must use uncached shared memory'
    if browser_storage:
        spec=importlib.util.spec_from_file_location('mobile_browser_storage',ROOT/'experiments/mobile-browser/browser_storage.py')
        module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);module.validate(system)
        assert maps('native_browser')['browser_transfer'].get('vaddr')=='0x76000000'
        assert maps('vault')['browser_transfer'].get('vaddr')=='0x4f100000'
        storage_channel=next(item for item in system.findall('channel') if {(end.get('pd'),end.get('id')) for end in item.findall('end')}=={('native_browser','6'),('vault','16')})
        assert storage_channel.find("end[@pd='native_browser'][@pp='true']") is not None
        assert maps('browser_https').keys().isdisjoint({'browser_transfer'})
    else:
        assert 'browser_transfer' not in maps('native_browser') and 'browser_transfer' not in maps('vault')

if __name__=='__main__':main()
