#!/usr/bin/env python3
import hashlib,json,shutil,os,subprocess,sys
from pathlib import Path
from prepare import ROOT,HERE,BASE,LAYOUT,STAGE,sha,validate_base
from contract import SYSTEM,POLL_SYSTEM,validate
def files(root):return {str(p):sha(p) for p in root.rglob('*') if p.is_file() and p.name!='.DS_Store' and '__pycache__' not in p.parts}
def main():
    from network import validate_donor,NETWORK_IMAGES
    donor=validate_donor()
    for name in NETWORK_IMAGES:
        if name=='dhcp_client.elf':continue
        assert sha(STAGE/name)==donor['artifacts'][name],name
    dhcp_profile=json.loads((STAGE/'dhcp-network-profile.json').read_text())
    assert dhcp_profile=={'browser_channel':8,'browser_slot':4,'private_pages':True,'desktop_browser_network':True}
    m=validate_base(allow_site_layout_overlay=True);validate(SYSTEM);(STAGE/'input.system').write_text(SYSTEM)
    cookie_profile=None
    if os.getenv('LADYBIRD_NATIVE_COOKIE_PROFILE','1')!='0':
        # Promote the tested, session-only upstream CookieJar into the normal
        # desktop/mobile browser artifacts. Keep the candidate build separate
        # so native-sites can still verify that it is linked from this exact
        # base revision before publishing its ELFs.
        # The old native-sites manifest may carry stale inherited hashes from
        # the previous CookieJar candidate. Seed from the just-validated HTTPS
        # prerequisite instead, then describe the actual current site files as
        # artifacts. Otherwise cookie_profile.py re-merges stale upstream
        # source/object hashes into the freshly composed final manifest.
        site_artifact_names=json.loads((STAGE/'build.json').read_text()).get('artifacts',{})
        base_stage_manifest=dict(m)
        base_stage_manifest['artifacts']={
            name:sha(STAGE/name)
            for name in site_artifact_names
            if (STAGE/name).is_file()
        }
        (STAGE/'build.json').write_text(json.dumps(base_stage_manifest,indent=2)+'\n')
        subprocess.run([sys.executable,str(HERE/'cookie_profile.py')],check=True)
        cookie_stage=ROOT/'build/ladybird-native-cookie-profile'
        cookie_manifest=json.loads((cookie_stage/'build.json').read_text())
        cookie_profile=cookie_manifest['cookie_profile']
        assert cookie_profile['saved_data_used'] is False
        assert cookie_profile['regular_vm_touched'] is False
        assert cookie_profile['pixel_wifi_touched'] is False
        for name in ('libweb_probe.elf','ladybird_desktop.elf','ladybird_mobile.elf'):
            assert sha(cookie_stage/name)==cookie_manifest['artifacts'][name]
            shutil.copyfile(cookie_stage/name,STAGE/name)
    build_mode_path=STAGE/'build-mode.json'
    build_mode=json.loads(build_mode_path.read_text())
    build_mode['cookie_profile_enabled']=cookie_profile is not None
    build_mode_path.write_text(json.dumps(build_mode)+'\n')
    sdk=next(Path(p).parent.parent for p in m['inputs'] if p.endswith('/bin/microkit'))
    for name in ('display.elf','input_driver.elf'):shutil.copyfile(BASE/name,STAGE/name)
    tick_stage=ROOT/'build/ladybird-native-window';tick_manifest=json.loads((tick_stage/'build.json').read_text())
    assert sha(tick_stage/'router.elf')==tick_manifest['artifacts']['router.elf']
    assert tick_manifest['port_sources'][str(ROOT/'experiments/ladybird-native-window/scroll_route.h')]==sha(ROOT/'experiments/ladybird-native-window/scroll_route.h')
    shutil.copyfile(tick_stage/'router.elf',STAGE/'router.elf')
    assert sha(tick_stage/'ticker.elf')==tick_manifest['artifacts']['ticker.elf']
    shutil.copyfile(tick_stage/'ticker.elf',STAGE/'ticker.elf')
    for label,system,image in (('normal',SYSTEM,'loader.img'),('poll',POLL_SYSTEM,'loader-poll.img')):
        validate(system,poll_only=label=='poll');path=STAGE/('input.system' if label=='normal' else 'poll.system');path.write_text(system)
        with (STAGE/(label+'-compose.log')).open('w') as log:subprocess.run([str(sdk/'bin/microkit'),str(path),'--board','qemu_virt_aarch64_el1','--config','smp-debug','--search-path',str(STAGE),'-o',str(STAGE/image),'-r',str(STAGE/(label+'-report.txt'))],env=dict(os.environ,MICROKIT_SDK=str(sdk)),stdout=log,stderr=subprocess.STDOUT,check=True)
    psl=ROOT/'build/ladybird-native-dom/caches/PublicSuffix/public_suffix_list.dat'
    inputs=dict(m['inputs']);inputs.pop(str(tick_stage/'router.o'),None);inputs[str(ROOT/'build/netsurf-native/guest-https-js-2x/native.system')]=sha(ROOT/'build/netsurf-native/guest-https-js-2x/native.system');inputs[str(ROOT/'build/netsurf-native/guest-https-js-2x/build.json')]=sha(ROOT/'build/netsurf-native/guest-https-js-2x/build.json');inputs.update(files(ROOT/'experiments/guest-https'));inputs.update(files(ROOT/'rust/vendor/ring-0.17.14'));inputs[str(ROOT/'rust/src/freestanding.rs')]=sha(ROOT/'rust/src/freestanding.rs');inputs[str(STAGE/'fixture-entropy.bin')]=sha(STAGE/'fixture-entropy.bin');inputs[str(psl)]=sha(psl);inputs[str(STAGE/'build-mode.json')]=sha(STAGE/'build-mode.json');inputs[str(BASE/'build.json')]=sha(BASE/'build.json');inputs[str(tick_stage/'build.json')]=sha(tick_stage/'build.json');inputs[str(tick_stage/'router.elf')]=sha(tick_stage/'router.elf');inputs.update(files(STAGE/'port'));inputs[str(STAGE/'aarch64-nexatrode.json')]=sha(STAGE/'aarch64-nexatrode.json');inputs.update(files(STAGE/'profile'));inputs.update(files(STAGE/'generated'));inputs.update(files(STAGE/'source'));inputs.update(files(STAGE/'assets'));inputs[str(STAGE/'headless_page.h')]=sha(STAGE/'headless_page.h');inputs[str(STAGE/'window_host.h')]=sha(STAGE/'window_host.h');inputs[str(STAGE/'Assets.cpp')]=sha(STAGE/'Assets.cpp');inputs[str(STAGE/'stb_image.h')]=sha(STAGE/'stb_image.h');inputs[str(STAGE/'binding-profile.json')]=sha(STAGE/'binding-profile.json');inputs.update(files(STAGE/'idl'));inputs[str(STAGE/'dhcp-network-profile.json')]=sha(STAGE/'dhcp-network-profile.json')
    worker_transport_candidates_path=STAGE/'worker-agent-transport-candidates.json'
    worker_transport_candidates=json.loads(worker_transport_candidates_path.read_text()) if worker_transport_candidates_path.is_file() else {}
    worker_transport_source_digest=hashlib.sha256()
    for path in (HERE/'worker_agent_microkit_transport.c',HERE/'worker_agent_microkit_transport.h',HERE/'worker_agent_wire.h'):
        worker_transport_source_digest.update(path.read_bytes())
    worker_transport_source_hash=worker_transport_source_digest.hexdigest()
    for role in ('browser','service'):
        record=worker_transport_candidates.get(role)
        if record is None:
            continue
        candidate=Path(record['object'])
        if not candidate.is_file() or sha(candidate)!=record['sha256'] or record.get('linked') is not False or record.get('compile_source_sha256')!=worker_transport_source_hash:
            raise RuntimeError(f'invalid or unexpectedly linked worker transport candidate: {role}')
    for path in (HERE/'worker_agent_wire.h',HERE/'worker_agent_microkit_transport.h',HERE/'worker_agent_microkit_transport.c',HERE/'worker_agent_transport_build.py'):
        inputs[str(path)]=sha(path)
    if worker_transport_candidates_path.is_file():
        inputs[str(worker_transport_candidates_path)]=sha(worker_transport_candidates_path)
    worker_message_port_candidate_path=STAGE/'worker-agent-message-port-candidate.json'
    worker_message_port_candidate=None
    if worker_message_port_candidate_path.is_file():
        worker_message_port_candidate=json.loads(worker_message_port_candidate_path.read_text())
        candidate_object=Path(worker_message_port_candidate['object'])
        if (not candidate_object.is_file()
            or sha(candidate_object)!=worker_message_port_candidate['sha256']
            or worker_message_port_candidate.get('linked') is not False):
            raise RuntimeError('invalid or unexpectedly linked native worker MessagePort candidate')
        inputs[str(HERE/'worker_agent_message_port_build.py')]=sha(HERE/'worker_agent_message_port_build.py')
        inputs[str(ROOT/'experiments/ladybird-native-network-next/message_port_adapter.py')]=sha(ROOT/'experiments/ladybird-native-network-next/message_port_adapter.py')
        inputs[str(worker_message_port_candidate_path)]=sha(worker_message_port_candidate_path)
        inputs[str(candidate_object)]=sha(candidate_object)
    worker_service_host_candidate_path=STAGE/'worker-agent-service-host-candidate.json'
    worker_service_host_candidate=None
    if worker_service_host_candidate_path.is_file():
        worker_service_host_candidate=json.loads(worker_service_host_candidate_path.read_text())
        candidate_object=Path(worker_service_host_candidate['object'])
        if (not candidate_object.is_file()
            or sha(candidate_object)!=worker_service_host_candidate['sha256']
            or worker_service_host_candidate.get('linked') is not False):
            raise RuntimeError('invalid or unexpectedly linked native worker service host candidate')
        inputs[str(HERE/'worker_agent_service_build.py')]=sha(HERE/'worker_agent_service_build.py')
        inputs[str(HERE/'worker_service_adapter.py')]=sha(HERE/'worker_service_adapter.py')
        inputs[str(HERE/'native_worker_page_client.h.in')]=sha(HERE/'native_worker_page_client.h.in')
        inputs[str(worker_service_host_candidate_path)]=sha(worker_service_host_candidate_path)
        inputs[str(candidate_object)]=sha(candidate_object)
    worker_start_codec_candidate_path=STAGE/'worker-agent-start-request-codec-candidate.json'
    worker_start_codec_candidate=None
    if worker_start_codec_candidate_path.is_file():
        worker_start_codec_candidate=json.loads(worker_start_codec_candidate_path.read_text())
        candidate_object=Path(worker_start_codec_candidate['object'])
        if (not candidate_object.is_file()
            or sha(candidate_object)!=worker_start_codec_candidate['sha256']
            or worker_start_codec_candidate.get('linked') is not False
            or worker_start_codec_candidate.get('requires_native_port_descriptor') is not True):
            raise RuntimeError('invalid or unexpectedly linked native worker start codec candidate')
        inputs[str(HERE/'worker_agent_start_codec_build.py')]=sha(HERE/'worker_agent_start_codec_build.py')
        inputs[str(HERE/'native_worker_start_request_codec.cpp')]=sha(HERE/'native_worker_start_request_codec.cpp')
        inputs[str(worker_start_codec_candidate_path)]=sha(worker_start_codec_candidate_path)
        inputs[str(candidate_object)]=sha(candidate_object)
    worker_runtime_candidate_path=STAGE/'worker-agent-service-bootstrap-candidate.json'
    worker_runtime_candidate=None
    if worker_runtime_candidate_path.is_file():
        worker_runtime_candidate=json.loads(worker_runtime_candidate_path.read_text())
        candidate_object=Path(worker_runtime_candidate['object'])
        if (not candidate_object.is_file()
            or sha(candidate_object)!=worker_runtime_candidate['sha256']
            or worker_runtime_candidate.get('linked') is not False
            or worker_runtime_candidate.get('timer_wakeups') is not True):
            raise RuntimeError('invalid or unexpectedly linked native worker runtime candidate')
        inputs[str(HERE/'worker_agent_runtime_build.py')]=sha(HERE/'worker_agent_runtime_build.py')
        inputs[str(HERE/'native_worker_service_bootstrap.cpp')]=sha(HERE/'native_worker_service_bootstrap.cpp')
        inputs[str(HERE/'native_worker_page_client.h.in')]=sha(HERE/'native_worker_page_client.h.in')
        inputs[str(HERE/'worker_service_adapter.py')]=sha(HERE/'worker_service_adapter.py')
        inputs[str(HERE/'worker_agent_wire.h')]=sha(HERE/'worker_agent_wire.h')
        inputs[str(HERE.parent/'ladybird-native-images/support/LibCore/Timer.h')]=sha(HERE.parent/'ladybird-native-images/support/LibCore/Timer.h')
        inputs[str(HERE.parent/'ladybird-native-page/support/LibCore/EventLoop.h')]=sha(HERE.parent/'ladybird-native-page/support/LibCore/EventLoop.h')
        inputs[str(STAGE/'headless_page.h')]=sha(STAGE/'headless_page.h')
        inputs[str(STAGE/'source/Libraries/LibCore/EventLoop.h')]=sha(STAGE/'source/Libraries/LibCore/EventLoop.h')
        inputs[str(STAGE/'source/Libraries/LibWeb/Platform/EventLoopPlugin.h')]=sha(STAGE/'source/Libraries/LibWeb/Platform/EventLoopPlugin.h')
        inputs[str(STAGE/'source/Services/WebWorker/WorkerHost.h')]=sha(STAGE/'source/Services/WebWorker/WorkerHost.h')
        inputs[str(worker_runtime_candidate_path)]=sha(worker_runtime_candidate_path)
        inputs[str(candidate_object)]=sha(candidate_object)
    worker_dispatch_candidate_path=STAGE/'worker-agent-service-dispatch-candidate.json'
    worker_dispatch_candidate=None
    if worker_dispatch_candidate_path.is_file():
        worker_dispatch_candidate=json.loads(worker_dispatch_candidate_path.read_text())
        candidate_object=Path(worker_dispatch_candidate['object'])
        if (not candidate_object.is_file()
            or sha(candidate_object)!=worker_dispatch_candidate.get('sha256')
            or worker_dispatch_candidate.get('linked') is not False
            or worker_dispatch_candidate.get('worker_agent_channel')!=0
            or worker_dispatch_candidate.get('worker_https_completion_channel')!=6):
            raise RuntimeError('invalid or unexpectedly linked native worker service dispatcher candidate')
        inputs[str(HERE/'worker_agent_dispatch_build.py')]=sha(HERE/'worker_agent_dispatch_build.py')
        inputs[str(HERE/'native_worker_service_dispatch.cpp')]=sha(HERE/'native_worker_service_dispatch.cpp')
        inputs[str(worker_dispatch_candidate_path)]=sha(worker_dispatch_candidate_path)
        inputs[str(candidate_object)]=sha(candidate_object)
    worker_network_candidate_path=STAGE/'https-worker-multiclient-candidate.json'
    if worker_network_candidate_path.is_file():
        worker_network_candidate=json.loads(worker_network_candidate_path.read_text())
        candidate_elf=Path(worker_network_candidate['artifact'])
        client_notify_object=Path(worker_network_candidate['client_notify_object'])
        if (not candidate_elf.is_file()
            or sha(candidate_elf)!=worker_network_candidate.get('sha256')
            or not client_notify_object.is_file()
            or sha(client_notify_object)!=worker_network_candidate.get('client_notify_sha256')
            or worker_network_candidate.get('linked') is not False
            or worker_network_candidate.get('sdf_requires_ladybird_worker') is not True
            or 'worker-client' not in worker_network_candidate.get('features', [])):
            raise RuntimeError('invalid or unexpectedly linked worker HTTPS-client candidate')
        inputs[str(HERE/'https-worker/src/main.rs')]=sha(HERE/'https-worker/src/main.rs')
        inputs[str(HERE/'https-worker/Cargo.toml')]=sha(HERE/'https-worker/Cargo.toml')
        inputs[str(HERE/'worker_https_notify.c')]=sha(HERE/'worker_https_notify.c')
        inputs[str(HERE/'network.py')]=sha(HERE/'network.py')
        inputs[str(worker_network_candidate_path)]=sha(worker_network_candidate_path)
        inputs[str(candidate_elf)]=sha(candidate_elf)
        inputs[str(client_notify_object)]=sha(client_notify_object)
    # The composed native-sites image substitutes this paintable-tree object
    # from the shared native-layout profile. Refresh its generated source hash
    # so validation follows the current profile instead of a stale inherited
    # base manifest after the shared adapter is extended.
    paintable_box_source=ROOT/'build/ladybird-native-layout/profile/Painting-PaintableBox.cpp'
    if paintable_box_source.is_file():inputs[str(paintable_box_source)]=sha(paintable_box_source)
    inputs[str(STAGE/'input_handoff.h')]=sha(STAGE/'input_handoff.h');inputs[str(ROOT/'tests/input/driver.c')]=sha(ROOT/'tests/input/driver.c')
    sddf_root=Path(os.getenv('LADYBIRD_NATIVE_SDDF_DIR','/Volumes/untitled/sel4-personal-os/.cache/sddf-personal-os'))
    if (sddf_root/'include').is_dir():inputs.update(files(sddf_root/'include'))
    lib=ROOT/'build/desktop-surfaces/interactive-final/gpu/libsddf_util_debug.a';inputs[str(lib)]=sha(lib)
    for arg in json.loads((STAGE/'link-command.json').read_text()):
        p=Path(arg)
        if p.is_absolute() and p.is_file() and p.suffix in ('.a','.o','.ld'):inputs[str(p)]=sha(p)
    inputs[str(ROOT/'build/netsurf-native/deps/stb/stb_image.h')]=sha(ROOT/'build/netsurf-native/deps/stb/stb_image.h')
    sources=dict(m['port_sources']);sources.update(files(HERE));sources[str(ROOT/'experiments/ladybird-native-window/router.c')]=sha(ROOT/'experiments/ladybird-native-window/router.c');sources[str(ROOT/'experiments/ladybird-native-window/scroll_route.h')]=sha(ROOT/'experiments/ladybird-native-window/scroll_route.h');sources[str(ROOT/'experiments/ladybird-native-window/ticker.c')]=sha(ROOT/'experiments/ladybird-native-window/ticker.c');sources[str(ROOT/'experiments/netsurf-native/network.py')]=sha(ROOT/'experiments/netsurf-native/network.py');sources[str(ROOT/'experiments/netsurf-native/fixtures.py')]=sha(ROOT/'experiments/netsurf-native/fixtures.py');inputs[str(STAGE/'fixture.json')]=sha(STAGE/'fixture.json');inputs[str(STAGE/'fixture_config.h')]=sha(STAGE/'fixture_config.h');inputs[str(STAGE/'test-fixture-tls/ca.der')]=sha(STAGE/'test-fixture-tls/ca.der')
    if cookie_profile:
        cookie_stage=ROOT/'build/ladybird-native-cookie-profile'
        cookie_manifest=json.loads((cookie_stage/'build.json').read_text())
        inputs.update(cookie_manifest.get('inputs',{}))
        # The cookie candidate inherits a layout-stage manifest from its own
        # earlier snapshot. The final image links against the current,
        # provenance-validated layout objects, so retain that manifest's
        # current digest after merging the candidate inputs.
        inputs[str(LAYOUT/'build.json')]=sha(LAYOUT/'build.json')
        inputs[str(cookie_stage/'build.json')]=sha(cookie_stage/'build.json')
        sources.update(cookie_manifest.get('port_sources',{}))
        # The cookie stage was built immediately before this composition and
        # may carry an older copy of orchestration sources in its inherited
        # manifest. Current source files are the authoritative inputs.
        inputs.update(files(HERE))
        sources.update(files(HERE))
        inputs.pop(str(tick_stage/'router.o'),None)
        inputs[str(tick_stage/'build.json')]=sha(tick_stage/'build.json')
        inputs[str(tick_stage/'router.elf')]=sha(tick_stage/'router.elf')
        sources[str(ROOT/'experiments/ladybird-native-window/router.c')]=sha(ROOT/'experiments/ladybird-native-window/router.c')
        sources[str(ROOT/'experiments/ladybird-native-window/scroll_route.h')]=sha(ROOT/'experiments/ladybird-native-window/scroll_route.h')
        # Candidate preparation operates in its own overlay and can leave
        # inherited generated headers at older hashes. The composed native
        # sites tree is the source actually compiled into the published image,
        # so its generated and staged inputs must win after the candidate merge.
        for directory in ('port', 'profile', 'generated', 'source', 'assets', 'idl'):
            inputs.update(files(STAGE / directory))
        # Likewise, use the object and archive files referenced by the final
        # default link command, not their copies in the candidate's inherited
        # manifest.
        for arg in json.loads((STAGE / 'link-command.json').read_text()):
            path = Path(arg)
            if path.is_absolute() and path.is_file() and path.suffix in ('.a', '.o', '.ld'):
                inputs[str(path)] = sha(path)
        # The candidate manifest was generated before this composition marks
        # the cookie-enabled default profile; keep the final hash authoritative.
        inputs[str(STAGE/'build-mode.json')]=sha(STAGE/'build-mode.json')
    licenses=STAGE/'licenses';shutil.copytree(BASE/'licenses',licenses,dirs_exist_ok=True)
    shutil.copyfile(ROOT/'build/netsurf-native/deps/stb/LICENSE',licenses/'stb-image-LICENSE.txt')
    (licenses/'native-input-driver-attribution.txt').write_text('Personal OS contributors, 2026. BSD-2-Clause.\nDriver and ring source: tests/input/driver.c and input_handoff.h.\n')
    if sddf_root.is_dir():
        shutil.copyfile(sddf_root/'LICENSE.md',licenses/'sDDF-LICENSE.md')
        shutil.copytree(sddf_root/'LICENSES',licenses/'sDDF-LICENSES',dirs_exist_ok=True)
    else:
        assert (licenses/'sDDF-LICENSE.md').is_file() and (licenses/'sDDF-LICENSES').is_dir()
    build_mode=json.loads((STAGE/'build-mode.json').read_text())
    fetch_candidate=build_mode.get('fetch_api_enabled',False)
    svg_images_candidate=build_mode.get('svg_images_enabled',False)
    trusted_types_candidate=build_mode.get('trusted_types_candidate',False)
    native_history_candidate=build_mode.get('native_history_api_candidate',False)
    native_webassembly_candidate=build_mode.get('upstream_webassembly_candidate',False)
    native_xml_record=None
    if native_history_candidate:
        xml_stage=ROOT/'build/ladybird-native-xml'
        xml_archive=xml_stage/'target-build/libxml2.a'
        xml_build=xml_stage/'build.json'
        native_xml_record=json.loads(xml_build.read_text())
        assert sha(xml_archive)==native_xml_record['artifact_sha256']
        assert native_xml_record['patched_entropy_backend'].startswith('native_browser_entropy16')
        inputs[str(xml_archive)]=sha(xml_archive)
        inputs[str(xml_build)]=sha(xml_build)
        inputs[str(xml_stage/'preparation.json')]=sha(xml_stage/'preparation.json')
        inputs[str(xml_stage/'libxml2-2.15.4.tar.xz')]=sha(xml_stage/'libxml2-2.15.4.tar.xz')
        for path in (ROOT/'experiments/ladybird-native-xml').glob('*.py'):
            inputs[str(path)]=sha(path)
        shutil.copyfile(xml_stage/'libxml2-2.15.4/Copyright',licenses/'libxml2-Copyright.txt')
    result=dict(scope='Native public HTTPS with resolved-address filtering and recoverable bounded page errors',fetch_api_candidate=fetch_candidate,native_fetch_https_probe_candidate=bool(build_mode.get('fetch_https_probe_candidate',False)),svg_images_candidate=svg_images_candidate,trusted_types_candidate=trusted_types_candidate,native_history_api_candidate=native_history_candidate,native_webassembly_candidate=native_webassembly_candidate,wasm_execution=build_mode.get('wasm_execution'),upstream_displaylist_candidate=bool(build_mode.get('upstream_displaylist_candidate',False)),native_xml_profile=native_xml_record,cookie_profile=cookie_profile,worker_message_port_candidate=worker_message_port_candidate,worker_service_host_candidate=worker_service_host_candidate,worker_start_codec_candidate=worker_start_codec_candidate,worker_runtime_candidate=worker_runtime_candidate,upstream_commit=m['upstream_commit'],storage=False,network=True,certificate_verification=True,fixture=json.loads((STAGE/'fixture.json').read_text()),saved_data_used=False,regular_vm_touched=False,pixel_wifi_touched=False,resolution=[1600,1000],scale=2,upstream_event_dispatch=True,native_input_router=True,desktop_window_adapter=True,mobile_window_adapter=True,mobile_resolution=[1080,2340],mobile_css_width=360,mobile_scale=3,artifacts={p:sha(STAGE/p) for p in ('https-worker.elf','https-worker-mobile.elf','poller.elf','eth_driver.elf','network_virt_tx.elf','network_virt_rx.elf','network_copy.elf','dhcp_client.elf','rust_entropy_rng.elf','timer_driver.elf','image_decoder.elf','libweb_probe.elf','ladybird_desktop.elf','ladybird_mobile.elf','display.elf','input_driver.elf','router.elf','ticker.elf','loader.img','input.system','loader-poll.img','poll.system')},inputs=inputs,port_sources=sources,licenses=files(licenses))
    result['worker_agent_transport_candidate']=dict(roles=worker_transport_candidates,linked=False,runtime_connected=False)
    result['worker_service_dispatch_candidate']=worker_dispatch_candidate
    result['mobile_https_worker']=json.loads((STAGE/'https-worker-mobile.json').read_text())
    (STAGE/'build.json').write_text(json.dumps(result,indent=2)+'\n');print('PASS disposable native interactive-browser image')
if __name__=='__main__':main()
