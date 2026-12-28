"""Inventory the assembled desktop, including its current lifecycle limits.

This describes actual SDF mappings, not app-supplied permission requests. Unknown
domains and private cross-app mappings fail the build rather than silently
falling outside the future lock/restart boundary.
"""
import xml.etree.ElementTree as ET

APPS = {
    'simplex': dict(frontend='chat_ui', services=(
        'messages_app', 'simplex_agent', 'transcript_worker', 'photo_reader', 'photo_worker')),
    'nexawal': dict(frontend='wallet_ui', services=(
        'wallet_app', 'scan_worker', 'wallet_scan_1', 'wallet_scan_2', 'wallet_scan_3')),
    'netsurf': dict(frontend='native_browser', services=('browser_https',)),
}
LADYBIRD = dict(frontend='ladybird_web', services=('browser_https', 'image_decoder'))
LADYBIRD_WORKER = dict(
    region='worker_agent_page',
    region_bytes=0x200000,
    broker_regions=('worker_https_request', 'worker_https_response', 'worker_https_upload'),
    browser_request_endpoint=8,
    worker_request_endpoint=0,
    browser_event_endpoint=9,
    worker_event_endpoint=1,
    image='browser-worker.elf',
)
INFRASTRUCTURE = frozenset((
    'vault', 'clock', 'entropy_rng', 'blk_driver', 'blk_virt', 'timer_driver',
    'browser_tick',
    'ethernet_driver', 'net_virt_tx', 'net_virt_rx', 'dhcp_client', 'net_copier',
    'input_driver', 'timer_poller', 'desktop_manager', 'desktop_shell',
    'denied_services', 'desktop_gpu', 'display_agent',
    'gpu_driver', 'gpu_virt', 'gpu_client',
    'lock_auth','lock_probe','files_picker',
))
PUBLIC_APP_REGIONS = frozenset(('clock_view', 'desktop_display_mode', 'rtc'))


def inventory(path, *, browser=True, maps=False, locked=False):
    system = ET.parse(path).getroot()
    domains = {p.get('name'): p for p in system.iter('protection_domain')}
    if len(domains) != len(list(system.iter('protection_domain'))):
        raise ValueError('duplicate domain')
    if 'ladybird_web' in domains and 'native_browser' in domains:
        raise ValueError('multiple browser frontends in one curated app profile')
    browser_profile = 'ladybird' if 'ladybird_web' in domains else 'netsurf'
    apps = {k: v for k, v in APPS.items() if k != 'netsurf'}
    if browser:
        if browser_profile == 'ladybird':
            apps[browser_profile] = dict(
                LADYBIRD,
                services=(*LADYBIRD['services'],
                          *(('browser_worker',) if 'browser_worker' in domains else ())),
            )
        else:
            apps[browser_profile] = APPS['netsurf']
    if maps:
        apps['maps'] = dict(frontend='offline_map', services=('map_store',) if 'map_store' in domains else ())
    managed = ({p.get('name') for p in domains['desktop_manager'].findall('protection_domain')}
               if 'desktop_manager' in domains else set())
    def has_protected_call(source, target):
        for channel in system.findall('channel'):
            ends = channel.findall('end')
            if len(ends) != 2:
                continue
            caller = next((end for end in ends
                           if (end.get('pd'), int(end.get('id'))) == source), None)
            peer = next((end for end in ends
                         if (end.get('pd'), int(end.get('id'))) == target), None)
            if caller is not None and peer is not None and caller.get('pp') == 'true':
                return True
        return False
    lock_channels = all(has_protected_call(source, target) for source, target in (
        (('lock_auth', 0), ('desktop_manager', 60)),
        (('desktop_manager', 13), ('vault', 12)),
        (('lock_auth', 4), ('vault', 10)),
    ))
    def has_channel(source_pd, source_id, target_pd, target_id):
        for channel in system.findall('channel'):
            ends = channel.findall('end')
            if len(ends) != 2:
                continue
            if {(end.get('pd'), int(end.get('id'))) for end in ends} == {
                (source_pd, source_id), (target_pd, target_id)
            }:
                return channel
        return None

    def has_protected_channel(source_pd, source_id, target_pd, target_id):
        channel = has_channel(source_pd, source_id, target_pd, target_id)
        return channel is not None and any(
            end.get('pd') == source_pd and int(end.get('id')) == source_id
            and end.get('pp') == 'true' for end in channel.findall('end'))

    def has_notification_channel(source_pd, source_id, target_pd, target_id):
        channel = has_channel(source_pd, source_id, target_pd, target_id)
        if channel is None:
            return False
        ends = channel.findall('end')
        return len(ends) == 2 and all(end.get('notify') == 'true'
                                      and end.get('pp') != 'true' for end in ends)

    browser_storage_channel = has_channel('ladybird_web', 4, 'vault', 11)
    browser_storage = browser_storage_channel is not None
    # The upstream Rust runtime must reach randomness and wall-clock services
    # through the existing protected HTTPS worker. Browser endpoint 4 carries
    # the clock on mobile but encrypted storage on desktop; browser endpoint 6
    # carries encrypted storage on mobile and the clock on desktop. Worker-side
    # endpoint IDs are local to that PD and stay 4 (clock) and 5 (entropy).
    if browser_profile == 'ladybird':
        if not has_protected_channel('ladybird_web', 5, 'browser_https', 5):
            raise ValueError('Ladybird browser entropy must use the protected HTTPS-worker channel')
        if not has_protected_channel('ladybird_web', 6, 'browser_https', 4):
            raise ValueError('Ladybird desktop clock must use browser endpoint 6 to HTTPS-worker endpoint 4')
    def has_map(domain, region, perms):
        pd = domains.get(domain)
        return pd is not None and any(
            mapping.get('mr') == region and mapping.get('perms') == perms
            for mapping in pd.findall('map'))
    if browser_profile == 'ladybird':
        if not has_map('ladybird_web', 'image_decode_slot', 'rw'):
            raise ValueError('Ladybird browser needs its shared image decode slot')
        decoder = domains.get('image_decoder')
        if decoder is None or decoder.find('program_image') is None or decoder.find('program_image').get('path') != 'image_decoder.elf':
            raise ValueError('Ladybird image decoder must be a separate service')
        decoder_maps = decoder.findall('map')
        if len(decoder_maps) != 1 or decoder_maps[0].get('mr') != 'image_decode_slot' or decoder_maps[0].get('perms') != 'rw':
            raise ValueError('Ladybird image decoder must only map its bounded shared slot')
        if has_channel('ladybird_web', 7, 'image_decoder', 0) is None:
            raise ValueError('Ladybird image decoder notification channel is missing')
        if 'browser_worker' in domains:
            worker = domains['browser_worker']
            image = worker.find('program_image')
            if image is None or image.get('path') != LADYBIRD_WORKER['image']:
                raise ValueError('Ladybird worker must be a separate browser-worker.elf service')
            worker_region = LADYBIRD_WORKER['region']
            region = next((item for item in system.findall('memory_region')
                           if item.get('name') == worker_region), None)
            if region is None or int(region.get('size', '0').replace('_', ''), 0) != LADYBIRD_WORKER['region_bytes']:
                raise ValueError('Ladybird worker page must be exactly 2 MiB')
            worker_maps = worker.findall('map')
            mailbox_maps = [mapping for mapping in worker_maps
                            if mapping.get('mr') == worker_region and mapping.get('perms') == 'rw']
            if len(mailbox_maps) != 1:
                raise ValueError('Ladybird worker must have one read/write mailbox mapping')
            if not has_map('ladybird_web', worker_region, 'rw'):
                raise ValueError('Ladybird browser is missing its worker mailbox mapping')
            mailbox_peers = {domain.get('name') for domain in domains.values()
                             if any(mapping.get('mr') == worker_region
                                    for mapping in domain.findall('map'))}
            if not {'ladybird_web', 'browser_worker'} <= mailbox_peers or mailbox_peers - {
                'ladybird_web', 'browser_worker', 'desktop_manager'
            }:
                raise ValueError('Ladybird worker mailbox must be shared only with the browser')
            # Worker VM memory stays private. Three bounded network buffers
            # are shared only with browser_https so the fetch broker can copy
            # requests/responses without mapping either process's heap.
            broker_regions = set(LADYBIRD_WORKER['broker_regions'])
            private_worker_maps = [mapping for mapping in worker_maps
                                   if mapping.get('mr') != worker_region
                                   and mapping.get('mr') not in broker_regions]
            if not any(mapping.get('perms') == 'rw' for mapping in private_worker_maps):
                raise ValueError('Ladybird worker needs a private writable runtime region')
            for mapping in private_worker_maps:
                peers = [domain.get('name') for domain in domains.values()
                         if domain is not worker and domain.get('name') != 'desktop_manager' and any(
                             peer.get('mr') == mapping.get('mr') for peer in domain.findall('map'))]
                if peers:
                    raise ValueError(
                        f'Ladybird worker runtime region {mapping.get("mr")} is shared with {peers}')
            for region_name, worker_perms in (
                ('worker_https_request', 'rw'),
                ('worker_https_response', 'r'),
                ('worker_https_upload', 'rw'),
            ):
                peers = {domain.get('name') for domain in domains.values()
                         if any(peer.get('mr') == region_name for peer in domain.findall('map'))}
                if not {'browser_worker', 'browser_https'} <= peers or peers - {
                    'browser_worker', 'browser_https', 'desktop_manager'
                }:
                    raise ValueError(
                        f'Ladybird worker broker page {region_name} must be shared only with browser_https')
                if not has_map('browser_worker', region_name, worker_perms):
                    raise ValueError(f'Ladybird worker broker page {region_name} has incorrect permissions')
            if not has_notification_channel(
                'ladybird_web', LADYBIRD_WORKER['browser_request_endpoint'],
                'browser_worker', LADYBIRD_WORKER['worker_request_endpoint']):
                raise ValueError('Ladybird worker request channel must be a notification channel')
            if not has_notification_channel(
                'browser_worker', LADYBIRD_WORKER['worker_event_endpoint'],
                'ladybird_web', LADYBIRD_WORKER['browser_event_endpoint']):
                raise ValueError('Ladybird worker event channel must be a notification channel')
            if not has_notification_channel('browser_worker', 6, 'browser_https', 6):
                raise ValueError('Ladybird worker HTTPS completion channel must be a notification channel')
            timer = has_channel('browser_worker', 7, 'timer_driver', 15)
            if timer is None or not has_protected_channel('browser_worker', 7, 'timer_driver', 15) or any(
                    end.get('notify') != ('true' if end.get('pd') == 'timer_driver' else 'false')
                    or (end.get('pd') == 'timer_driver' and end.get('pp') == 'true')
                    for end in timer):
                raise ValueError('Ladybird worker timer needs a protected request and one-way wakeup')
            tcp_owners = {domain.get('name') for domain in domains.values()
                          if any(mapping.get('mr') == 'worker_tcp_io' for mapping in domain.findall('map'))}
            if not {'browser_https', 'dhcp_client'} <= tcp_owners or tcp_owners - {
                    'browser_https', 'dhcp_client', 'desktop_manager'}:
                raise ValueError('Ladybird worker TCP page must be private to the broker and DHCP service')
            if not has_protected_channel('browser_https', 7, 'dhcp_client', 9):
                raise ValueError('Ladybird HTTPS broker needs a dedicated worker TCP endpoint')
            if 'desktop_manager' not in domains or 'browser_worker' not in managed:
                raise ValueError('Ladybird worker must be in the browser supervisor group')
    # The lock supervisor's acknowledgement is meaningful only if the GPU
    # compositor can cover the screen and erase its retained browser surface.
    # In particular, Ladybird's standalone paint_display process must not be
    # left outside the desktop lock group with a second copy of page pixels.
    browser_frontend = 'ladybird_web' if 'ladybird_web' in domains else 'native_browser'
    display_lock_boundary = (
        'paint_display' not in domains
        and {'desktop_manager', 'desktop_gpu'} <= domains.keys()
        and {'desktop_lock_state', 'lock_display_ack', 'trio_auth_frame', 'browser_frame'} <=
            {r.get('name') for r in system.findall('memory_region')}
        and has_map('desktop_manager', 'desktop_lock_state', 'rw')
        and has_map('desktop_manager', 'lock_display_ack', 'r')
        # The manager keeps a writable alias so the lock path can erase the
        # producer's backing frame before restarting the frontend.
        and has_map('desktop_manager', 'browser_frame', 'rw')
        and has_map('desktop_gpu', 'desktop_lock_state', 'r')
        and has_map('desktop_gpu', 'lock_display_ack', 'rw')
        and has_map('desktop_gpu', 'trio_auth_frame', 'r')
        and has_map('desktop_gpu', 'browser_frame', 'r')
        and has_map(browser_frontend, 'browser_frame', 'rw')
        and (browser_frontend != 'ladybird_web' or (
            has_map('ladybird_web', 'ladybird_frame', 'rw')
            and has_map('desktop_manager', 'ladybird_frame', 'rw')
        ))
    )
    browser_storage_boundary = (
        browser_storage
        and browser_storage_channel.find("end[@pd='ladybird_web'][@id='4']").get('pp') == 'true'
        and has_map('ladybird_web', 'browser_transfer', 'rw')
        and has_map('vault', 'browser_transfer', 'rw')
        and has_map('desktop_manager', 'browser_transfer', 'rw')
    )
    complete_group = (
        bool(managed)
        and all({spec['frontend'], *spec['services']} <= managed for spec in apps.values())
        and ('files_picker' not in domains or 'files_picker' in managed)
    )
    lock_ready = (locked and 'lock_auth' in domains and complete_group and lock_channels
                  and display_lock_boundary)
    if browser_storage and not (lock_ready and browser_storage_boundary):
        raise ValueError('encrypted Ladybird storage requires the complete wrapped lock/scrub boundary')
    if locked and not lock_ready:
        raise ValueError(
            'incomplete lock group: supervisor, app roles, vault control channels, '
            'and compositor lock boundary are required'
        )
    if maps and 'lock_auth' in domains:
        required_maps = {'offline_map', *({'map_store'} if 'map_store' in domains else set())}
        if not required_maps <= managed:
            raise ValueError('Maps is outside the curated lock group')
    if 'files_picker' in domains and 'lock_auth' in domains and 'files_picker' not in managed:
        raise ValueError('Files picker is outside the curated lock group')
    owner = {name: app for app, spec in apps.items()
             for name in (spec['frontend'], *spec['services'])}
    missing = set(owner) - domains.keys()
    unknown = domains.keys() - (owner.keys() | INFRASTRUCTURE)
    if missing or unknown:
        raise ValueError(f'unclassified lifecycle domains: missing={sorted(missing)}, unknown={sorted(unknown)}')
    regions = {r.get('name'): r for r in system.findall('memory_region')}
    if len(regions) != len(system.findall('memory_region')):
        raise ValueError('duplicate memory region')
    mappings = {}
    for name, pd in domains.items():
        seen = set()
        for m in pd.findall('map'):
            region = m.get('mr')
            if region not in regions or region in seen:
                raise ValueError(f'missing or duplicate mapping: {name}/{region}')
            seen.add(region)
            mappings.setdefault(region, []).append(dict(domain=name, perms=m.get('perms')))
    for region, uses in mappings.items():
        app_owners = {owner[u['domain']] for u in uses if u['domain'] in owner}
        if region in PUBLIC_APP_REGIONS and any('w' in u['perms'] for u in uses if u['domain'] in owner):
            raise ValueError(f'writable public app region: {region}')
        if len(app_owners) > 1 and region not in PUBLIC_APP_REGIONS:
            raise ValueError(f'private cross-app region: {region}/{sorted(app_owners)}')
        if region == 'rtc' and app_owners:
            if int(regions[region].get('phys_addr','0').replace('_',''),0) != 0x9010000:
                raise ValueError('unexpected RTC device mapping')
    groups = {}
    for app, spec in apps.items():
        members = [spec['frontend'], *spec['services']]
        touched = sorted(r for r, uses in mappings.items()
                         if any(u['domain'] in members for u in uses))
        devices=[r for r in touched if r=='map_disk_regs']
        private = [r for r in touched if r not in PUBLIC_APP_REGIONS and r not in devices]
        app_locked = lock_ready and set(members) <= managed
        maps_private = app == 'maps' and 'map_private_cipher' in regions
        groups[app] = dict(frontend=spec['frontend'], services=list(spec['services']),
            device_regions=devices,
            private_regions=private,
            persistent_storage=(
                'encrypted browser vault; transfer page cleared on lock'
                if app == 'ladybird' and browser_storage else
                'encrypted saved places on maps.img via OS-derived vault key; memory cleared on lock'
                if maps_private and app_locked else None
            ),
            public_readonly_regions=[r for r in touched if r in PUBLIC_APP_REGIONS],
            shared_private_bytes=sum(int(regions[r].get('size').replace('_', ''), 0) for r in private),
            private_region_peers={r: [u for u in mappings[r] if u['domain'] not in members]
                                  for r in private},
            lifecycle=('curated: close/minimize hides; full lock scrubs and restarts the fixed service group' if app_locked else
                       'static: close/minimize hides; services retain memory and authority'))
    erased_shared_regions = sorted(
        r for r in regions
        if r not in PUBLIC_APP_REGIONS and r != 'map_disk_regs'
        and any(u['domain'] in managed for u in mappings.get(r, ()))
        and has_map('desktop_manager', r, 'rw')
    ) if lock_ready else []
    expected_erased_regions = sorted(
        r for r in regions
        if r not in PUBLIC_APP_REGIONS and r != 'map_disk_regs'
        and any(u['domain'] in managed for u in mappings.get(r, ()))
    ) if lock_ready else []
    if lock_ready and erased_shared_regions != expected_erased_regions:
        missing_erasure = sorted(set(expected_erased_regions) - set(erased_shared_regions))
        raise ValueError(f'incomplete lock group: supervisor missing rw scrub alias for {missing_erasure}')
    return dict(schema=1, architecture='aarch64', runtime='seL4/Microkit', apps=groups,
        infrastructure=sorted(domains.keys() - owner.keys()),
        lock_erasure=dict(
            supervisor='desktop_manager' if lock_ready else None,
            managed_domains=sorted(managed) if lock_ready else [],
            erased_shared_regions=erased_shared_regions,
            files_picker_supervised=bool(lock_ready and 'files_picker' in managed),
        ),
        guarantees=dict(independent_app_address_spaces=True, wrapped_key_lock=lock_ready,
                        private_memory_cleanup_on_full_lock=lock_ready,
                        encrypted_ladybird_storage=browser_storage,
                        ladybird_storage_page_in_lock_scrub=browser_storage and browser_storage_boundary,
                        files_picker_in_lock_scrub=bool(lock_ready and 'files_picker' in managed),
                        private_memory_cleanup_on_close=False, dynamic_installation=False),
        integration_required=([
            'Gate all app groups on authenticated vault activation',
            'Stop and reconstruct frontends and every listed worker on full lock',
            'Clear private shared regions and each service writable ELF/stack/IPC/heap',
            'Cancel all private network slots and clear trusted provider caches',
            'Cover and clear retained display surfaces before reporting lock complete',
        ] if not lock_ready else [
            'General package installation and capability revocation beyond curated fixed roles',
            'Production kernel and debug-interface lockdown',
            'Hardware-backed retry and rollback protection; whole-memory/SIMD erasure audit',
        ]))
