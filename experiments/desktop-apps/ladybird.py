"""Attach the native Ladybird frontend to the supervised desktop profile."""
import hashlib
import json
import shutil
import xml.etree.ElementTree as ET
from pathlib import Path


def build(root, out, stage, *, storage=False, workers=False):
    import sys
    sys.path.insert(0, str(root / 'experiments/ladybird-native-sites'))
    from elf_contract import require_initialized_setvar_symbols
    if storage:
        from storage_freshness import validate_storage_freshness
        validate_storage_freshness(stage, root / 'build/ladybird-native-sites')
        manifest = json.loads((stage / 'browser-storage-build.json').read_text())
        assert manifest.get('profile') == 'disposable-encrypted-browser-storage'
        assert manifest.get('key') == 'storage-test-only'
        assert manifest.get('desktop_window_adapter') is True
        assert manifest.get('mobile_window_adapter') is True
        assert manifest.get('saved_data_used') is False
        assert manifest.get('regular_vm_touched') is False
        assert manifest.get('pixel_wifi_touched') is False
        assert manifest.get('runtime_verified') is False
        mobile_worker = manifest.get('mobile_https_worker')
        assert isinstance(mobile_worker, dict)
        assert mobile_worker.get('artifact') == 'https-worker-mobile.elf'
        assert mobile_worker.get('tcp_layout') == 'private-slot-4'
        assert 'desktop-tcp' in mobile_worker.get('features', [])
    else:
        manifest = json.loads((stage / 'build.json').read_text())
        assert manifest.get('desktop_window_adapter')
        assert not any(manifest.get(key) for key in
                       ('saved_data_used', 'regular_vm_touched', 'pixel_wifi_touched'))
    artifacts = ('ladybird_desktop.elf', 'ladybird_mobile_storage.elf',
                 'https-worker.elf', 'https-worker-mobile.elf', 'image_decoder.elf') if storage else (
                 'ladybird_desktop.elf', 'https-worker.elf', 'image_decoder.elf')
    for name in artifacts:
        expected = manifest['artifacts'][name]
        assert hashlib.sha256((stage / name).read_bytes()).hexdigest() == expected, name
    shutil.copyfile(stage / 'https-worker.elf', out / 'https-worker.elf')
    shutil.copyfile(stage / 'image_decoder.elf', out / 'image_decoder.elf')
    if workers:
        worker_stage = root / 'build/ladybird-native-sites' if storage else stage
        worker_candidate = json.loads((worker_stage / 'worker-agent-image-candidate.json').read_text())
        if storage:
            # The unified profile has its own storage frontend and UTM checks.
            # A standalone probe exercises a different frontend and loader.
            from storage_freshness import storage_worker_candidate
            browser_image, browser_candidate = storage_worker_candidate(stage, worker_stage, 'desktop')
        else:
            browser_candidate = json.loads((worker_stage / 'worker-agent-browser-candidate.json').read_text())
            probe = json.loads((worker_stage / 'worker-agent-two-domain-probe.json').read_text())
            runtime = json.loads((worker_stage / 'worker-agent-runtime-probe.json').read_text())
            if not (browser_candidate.get('runtime_tested') is True
                    and probe.get('runtime_tested') is True
                    and runtime.get('passed') is True
                    and probe.get('image_sha256') == runtime.get('image_sha256')):
                raise ValueError('Ladybird worker candidates need a passing composed runtime check')
            browser_image = Path(browser_candidate['artifact'])
        worker_image = Path(worker_candidate['artifact'])
        if hashlib.sha256(browser_image.read_bytes()).hexdigest() != browser_candidate['sha256']:
            raise ValueError('stale worker-enabled Ladybird browser candidate')
        if hashlib.sha256(worker_image.read_bytes()).hexdigest() != worker_candidate['sha256']:
            raise ValueError('stale Ladybird worker service candidate')
        shutil.copyfile(browser_image, out / 'ladybird_web.elf')
        shutil.copyfile(worker_image, out / 'browser-worker.elf')
        # The worker-aware broker expects separate request, response and TCP
        # pages. Select the artifact built for this layout.
        multi_client_manifest_path = worker_stage / 'https-worker-multiclient-candidate.json'
        multi_client_manifest = json.loads(multi_client_manifest_path.read_text())
        multi_client_image = Path(multi_client_manifest['artifact'])
        if hashlib.sha256(multi_client_image.read_bytes()).hexdigest() != multi_client_manifest['sha256']:
            raise ValueError('stale worker-aware HTTPS broker candidate')
        shutil.copyfile(multi_client_image, out / 'https-worker.elf')
    else:
        shutil.copyfile(stage / 'ladybird_desktop.elf', out / 'ladybird_web.elf')
    require_initialized_setvar_symbols(out / 'ladybird_web.elf', (
        'paint_frame', 'browser_window_frame', 'browser_input_queue',
        'desktop_display_mode', 'https_upload', 'image_decode_slot'))
    if workers:
        require_initialized_setvar_symbols(out / 'ladybird_web.elf', (
            'paint_frame', 'browser_window_frame', 'browser_input_queue',
            'desktop_display_mode', 'https_upload', 'image_decode_slot',
            'browser_worker_agent_page'))
        require_initialized_setvar_symbols(out / 'browser-worker.elf', (
            # Rust allocator/request setvars are runtime-managed by the same
            # path used by the existing browser. The new C transport slot is
            # patched directly by Microkit and must stay out of cleared BSS.
            'browser_worker_agent_page', 'https_upload'))
    shutil.copytree(stage / 'licenses', out / 'ladybird-licenses', dirs_exist_ok=True)


def attach(system, manager, channel, mapping, mr, *, resize=False, storage=False, workers=False):
    def pd(name):
        return system.find(f"protection_domain[@name='{name}']")

    def domain(name, image, priority, budget, stack):
        result = ET.SubElement(system, 'protection_domain', name=name,
                               priority=str(priority), budget=str(budget),
                               period='10000', stack_size=hex(stack))
        ET.SubElement(result, 'program_image', path=image)
        return result

    for name, size, page in (
        ('browser_frame', 0x400000, 0x200000),
        ('browser_input', 4096, 4096),
        ('ladybird_frame', 0x800000, 0x200000),
        ('browser_heap', 0x2000000, 0x200000),
        ('browser_gc_pool', 0x2000000, 0x200000),
        ('browser_vm_stack', 0x800000, 0x200000),
        ('browser_https_heap', 0x1000000, 0x200000),
        ('browser_request', 4096, 4096),
        ('https_upload', 0x4000, 4096),
        ('browser_response', 0x205000, 4096),
        ('browser_tcp_io', 4096, 4096),
        ('image_decode_slot', 0x200000, 0x200000),
    ):
        mr(name, size, page_size=hex(page))

    frontend = domain('ladybird_web', 'ladybird_web.elf', 107, 4500, 0x100000)
    for name, address, perms, symbol in (
        ('ladybird_frame', 0x50000000, 'rw', 'paint_frame'),
        ('browser_frame', 0x60000000, 'rw', 'browser_window_frame'),
        ('browser_heap', 0x64000000, 'rw', 'native_heap'),
        ('browser_gc_pool', 0x68000000, 'rw', 'native_gc_pool'),
        ('browser_vm_stack', 0x6c000000, 'rw', 'native_vm_stack'),
        ('browser_input', 0x70000000, 'rw', 'browser_input_queue'),
        ('browser_request', 0x71000000, 'rw', 'https_request'),
        ('https_upload', 0x77000000, 'rw', 'https_upload'),
        ('browser_response', 0x72000000, 'r', 'https_response'),
        ('image_decode_slot', 0x75000000, 'rw', 'image_decode_slot'),
    ):
        mapping(frontend, name, address, perms, symbol)

    decoder = domain('image_decoder', 'image_decoder.elf', 108, 3000, 0x4000)
    mapping(decoder, 'image_decode_slot', 0x52000000, 'rw', 'image_decode_slot')

    worker = domain('browser_https', 'https-worker.elf', 109, 3000, 0x40000)
    rtc = next((item.get('name') for item in system.findall('memory_region')
                if int(item.get('phys_addr', '0').replace('_', ''), 0) == 0x9010000), None)
    if rtc is None:
        rtc = 'browser_rtc'
        mr(rtc, 4096, phys_addr='0x9010000')
    for name, address, perms, symbol in (
        ('browser_https_heap', 0x64000000, 'rw', 'https_heap'),
        ('browser_request', 0x68000000, 'r', 'https_request'),
        ('https_upload', 0x72000000, 'r', 'https_upload'),
        ('browser_response', 0x69000000, 'rw', 'https_response'),
        ('browser_tcp_io', 0x70000000, 'rw', 'haskell_tcp_page'),
        (rtc, 0x71000000, 'r', 'https_rtc'),
    ):
        mapping(worker, name, address, perms, symbol)
    worker.find(f"map[@mr='{rtc}']").set('cached', 'false')

    if workers:
        if system.find("protection_domain[@name='browser_worker']") is not None:
            raise ValueError('browser worker domain is already attached')
        # One separately protected JS worker at a time. The mailbox is shared
        # only by the browser and worker; all worker VM memory stays private.
        for name, size, page in (
            ('worker_agent_page', 0x200000, 0x200000),
            ('worker_heap', 0x4000000, 0x200000),
            ('worker_gc_pool', 0x4000000, 0x200000),
            ('worker_vm_stack', 0x800000, 0x200000),
            ('worker_https_request', 0x1000, 0x1000),
            ('worker_https_response', 0x205000, 0x1000),
            ('worker_https_upload', 0x4000, 0x1000),
            ('worker_tcp_io', 0x1000, 0x1000),
        ):
            mr(name, size, page_size=hex(page))

        mapping(frontend, 'worker_agent_page', 0x76000000, 'rw', 'browser_worker_agent_page')
        native_worker = domain('browser_worker', 'browser-worker.elf', 106, 4500, 0x100000)
        for name, address, perms, symbol in (
            ('worker_heap', 0x40000000, 'rw', 'native_heap'),
            ('worker_gc_pool', 0x48000000, 'rw', 'native_gc_pool'),
            ('worker_vm_stack', 0x4c000000, 'rw', 'native_vm_stack'),
            ('worker_agent_page', 0x60000000, 'rw', 'browser_worker_agent_page'),
            ('worker_https_request', 0x75000000, 'rw', 'https_request'),
            ('worker_https_response', 0x76000000, 'r', 'https_response'),
            ('worker_https_upload', 0x77000000, 'rw', 'https_upload'),
        ):
            mapping(native_worker, name, address, perms, symbol)

        browser_https = pd('browser_https')
        for name, address, perms, symbol in (
            ('worker_https_request', 0x6a100000, 'r', 'worker_https_request'),
            ('worker_https_response', 0x6b000000, 'rw', 'worker_https_response'),
            ('worker_https_upload', 0x6c000000, 'r', 'worker_https_upload'),
            ('worker_tcp_io', 0x70001000, 'rw', 'worker_tcp_page'),
        ):
            mapping(browser_https, name, address, perms, symbol)

        # The worker control mailbox and worker-fetch completion lane are
        # notification channels by design. Keep each channel one-to-one.
        for left, left_id, right, right_id in (
            ('ladybird_web', 8, 'browser_worker', 0),
            ('ladybird_web', 9, 'browser_worker', 1),
            ('browser_worker', 6, 'browser_https', 6),
        ):
            channel_node = ET.SubElement(system, 'channel')
            ET.SubElement(channel_node, 'end', pd=left, id=str(left_id), notify='true')
            ET.SubElement(channel_node, 'end', pd=right, id=str(right_id), notify='true')

        timer_channel = ET.SubElement(system, 'channel')
        ET.SubElement(timer_channel, 'end', pd='browser_worker', id='7', pp='true', notify='false')
        ET.SubElement(timer_channel, 'end', pd='timer_driver', id='15', notify='true')

        mapping(pd('dhcp_client'), 'worker_tcp_io', 0x49003000, 'rw', 'browser_worker_tcp_page')
        channel_node = ET.SubElement(system, 'channel')
        ET.SubElement(channel_node, 'end', pd='browser_https', id='7', pp='true', notify='false')
        ET.SubElement(channel_node, 'end', pd='dhcp_client', id='9', notify='false')

    # Ladybird's rendering opportunity and the native toolbar's coalesced
    # redraw both depend on recurring frame callbacks. Keep the timer source
    # separate from the browser: it has no page, input, storage, or device
    # mappings and requests one bounded 10 ms wake at a time.
    domain('browser_tick', 'ticker.elf', 110, 100, 0x4000)

    mapping(manager, 'browser_frame', 0x64000000, 'r', 'surface_c')
    mapping(manager, 'browser_input', 0x66004000, 'rw', 'input_c')
    mapping(pd('dhcp_client'), 'browser_tcp_io', 0x49001000, 'rw', 'browser_tcp_page')
    mr('wallet_tcp_io', 4096)
    mapping(pd('dhcp_client'), 'wallet_tcp_io', 0x49002000, 'rw', 'wallet_tcp_page')
    for name in ('wallet_app', 'scan_worker'):
        pd(name).find("map[@mr='haskell_tcp_io']").set('mr', 'wallet_tcp_io')

    for source, source_id, target, target_id, protected in (
        ('ladybird_web', 0, 'desktop_manager', 27, False),
        ('ladybird_web', 1, 'desktop_manager', 26, False),
        ('browser_tick', 0, 'ladybird_web', 2, False),
        ('ladybird_web', 3, 'browser_https', 0, False),
        ('ladybird_web', 7, 'image_decoder', 0, False),
        # Upstream Rust entropy and realtime clock hooks use the same
        # protected HTTPS-worker protocols as the mobile browser profile.
        # Desktop endpoint 4 belongs to browser-vault storage; use 6 for the
        # HTTPS worker's realtime clock service on endpoint 4.
        ('ladybird_web', 6, 'browser_https', 4, True),
        ('browser_https', 1, 'dhcp_client', 8, True),
        ('browser_https', 2, 'entropy_rng', 0, True),
        ('browser_https', 3, 'timer_driver', 10, True),
    ):
        channel(source, source_id, target, target_id, protected)

    # The tick PD performs a protected one-shot request; only the timer
    # service can wake it when the deadline expires.
    timer_channel = ET.SubElement(system, 'channel')
    ET.SubElement(timer_channel, 'end', pd='browser_tick', id='1', pp='true', notify='false')
    ET.SubElement(timer_channel, 'end', pd='timer_driver', id='9', notify='true')

    # Dedicated protected call for crypto.getRandomValues() entropy via browser_https.
    entropy_channel = ET.SubElement(system, 'channel')
    ET.SubElement(entropy_channel, 'end', pd='ladybird_web', id='5', pp='true', notify='false')
    ET.SubElement(entropy_channel, 'end', pd='browser_https', id='5', notify='false')

    if storage:
        if system.find("memory_region[@name='browser_transfer']") is not None:
            raise ValueError('browser storage transfer page already exists')
        mr('browser_transfer', 4096, page_size='0x1000')
        mapping(frontend, 'browser_transfer', 0x74000000, 'rw', 'browser_transfer')
        mapping(pd('vault'), 'browser_transfer', 0x45003000, 'rw', 'browser_transfer')
        # This is a protected Ladybird -> vault call. The supervisor also
        # includes the shared transfer page in the browser's scrub range.
        channel('ladybird_web', 4, 'vault', 11, True)

    if resize:
        mode = system.find("memory_region[@name='desktop_display_mode']")
        if mode is None:
            raise ValueError('dynamic Ladybird desktop requires desktop_display_mode')
        mapping(frontend, 'desktop_display_mode', 0x73000000, 'r', 'desktop_display_mode')
