"""Phone-only Maps supervision; fresh wrapped-key fixtures, no personal disks."""
import json,struct,xml.etree.ElementTree as ET
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'ladybird-native-sites'))
from worker_slots import WORKER_DOMAINS, worker_region
NAMES=('offline_map','map_store')
SIMPLEX_NAMES=('messages_app','simplex_agent','photo_reader','photo_worker','transcript_worker')
BASE=0x2000000000
STRIDE=0x20000000

def session_members(domains, include_browser_storage=False):
    """Return processes stopped and erased at OS lock for the phone session."""
    members=NAMES+(('files_picker',) if 'files_picker' in domains else ())
    # The SimpleX UI, encrypted AgentStore client and receive/media workers
    # retain private chat material in writable pages. Keep the entire app set
    # under the same supervisor as Maps and Ladybird so the vault cannot lock
    # while an unmanaged SimpleX worker is still issuing storage requests.
    members+=tuple(name for name in SIMPLEX_NAMES if name in domains)
    # Browser state is session state even when persistent origin storage is
    # disabled. Keep the renderer and its HTTPS worker inside the supervised
    # group whenever the OS-wrapped Maps session is enabled, so cookies,
    # JavaScript heaps and page contents do not survive an OS lock.
    browser_domains=('native_browser','browser_https')
    if any(name in domains for name in browser_domains):
        if not all(name in domains for name in browser_domains):
            raise ValueError('browser lock session requires both renderer and HTTPS worker')
        members+=browser_domains
        if 'image_decoder' in domains:
            members+=('image_decoder',)
        members += tuple(name for name in WORKER_DOMAINS if name in domains)
    if include_browser_storage:
        required=('native_browser','browser_https')
        missing=tuple(name for name in required if name not in domains)
        if missing:
            raise ValueError('browser lock session missing domains: '+', '.join(missing))
        members+=tuple(name for name in required if name not in members)
    return members

def owned_regions(domains, members):
    """Memory regions writable by managed children and therefore scrubbed."""
    return {mapping.get('mr') for name in members for mapping in domains[name].findall('map')
            if mapping.get('perms') == 'rw'} - {'map_disk_regs'}

def validate_scrub_coverage(aliases, ranges):
    """Require each private shared alias to be erased by the lock manager."""
    covered = {tuple(item) for item in ranges}
    for name, region in aliases.items():
        if tuple(region) not in covered:
            raise ValueError(f'private region omitted from lock scrub ranges: {name}')

def attach(root,system,out,mapping,region,channel,inputs,run,include_browser_storage=False):
    # Parse ELF directly; importing desktop catalog is unnecessary here.
    def program(path):
        data=path.read_bytes();off=struct.unpack_from('<Q',data,32)[0];size,count=struct.unpack_from('<HH',data,54)
        assert data[:6]==b'\x7fELF\x02\x01' and size==56
        return struct.unpack_from('<Q',data,24)[0],[struct.unpack_from('<II6Q',data,off+size*i) for i in range(count)]
    domains={p.get('name'):p for p in system.findall('protection_domain')}
    members=session_members(domains,include_browser_storage)
    domains['vault'].set('priority','129')
    manager=ET.SubElement(system,'protection_domain',name='maps_lock_manager',priority='128',budget='8000',period='10000',stack_size='0x40000')
    ET.SubElement(manager,'program_image',path='maps-lock.elf')
    cs=ET.SubElement(manager,'cspace');ET.SubElement(cs,'cap_vspace',slot='4',pd='maps_lock_manager')
    region('map_session_key',4096);mapping(domains['offline_map'],'map_session_key',0x79000000,'rw','map_session_key');mapping(domains['vault'],'map_session_key',0x45002000,'rw','map_session_key')
    channel('offline_map',5,'vault',13,True)
    channel('maps_lock_manager',1,'vault',14,True);channel('slint_ui',21,'maps_lock_manager',0,True)
    browser_worker = 'browser_worker' in domains
    if browser_worker:
        domains['dhcp_client'].set('priority','129')
        channel('maps_lock_manager',2,'dhcp_client',10,True)
    # Non-dynamic SimpleX startup wakes only after the wrapped root is active.
    channel('vault',11,'simplex_agent',6)
    mapping(manager,'map_disk_regs',0x78003000,'rw',cached=False)
    region('maps_lock_state',4096,phys_addr='0x5fb98000');region('maps_session_state',4096)
    mapping(manager,'maps_lock_state',0x78000000,'rw');mapping(manager,'maps_session_state',0x78002000,'rw')
    mapping(domains['slint_ui'],'maps_lock_state',0x94000000,'r','maps_lock_state')
    boot=[];children=[]
    owned=owned_regions(domains,members)
    sizes={m.get('name'):int(m.get('size'),0) for m in system.findall('memory_region')}
    for i,name in enumerate(members):
        d=domains[name];entry,segments=program(out/d.find('program_image').get('path'));base=BASE+i*STRIDE
        for kind,flags,_,va,_,_,mem,_ in segments:
            if kind==1 and flags&2:boot.append((base+(va&~4095),((va+mem+4095)&~4095)-(va&~4095)))
        boot.extend(((base+0x10000000,4096),(base+0x11000000,int(d.get('stack_size','0x1000'),0))))
        children.append((base,0,entry));d.set('id',str(32+i));d.attrib.pop('passive',None)
        ET.SubElement(cs,'cap_sc',slot=str(32+i),pd=name);system.remove(d);manager.append(d)
    ranges=list(boot);aliases={};address=0x3000000000
    for name in sorted(owned):
        address=(address+0x1fffff)&~0x1fffff;size=sizes[name]
        mapping(manager,name,address,'rw',cached=name!='map_disk_dma');ranges.append((address,size));aliases[name]=(address,size);address+=size
    # The browser and vault share storage IPC pages. Lock completion must wipe
    # each manager alias after every managed child has been suspended.
    validate_scrub_coverage(aliases, ranges)
    header='''#pragma once
#define SESSION_CHILD_COUNT MEMBERSu
#define SESSION_FIRST_CHILD 32u
#define SESSION_SC_CAP_BASE 32u
#define SESSION_STACK_TOP ((seL4_UserVSpaceTop & ~4095UL)-4096)
#define SESSION_STATE_ADDRESS 0x78002000UL
struct session_child {uintptr_t address;size_t pages;uintptr_t entry;};
struct session_range {uintptr_t address;size_t bytes;};
static const struct session_child session_children[]={
'''.replace('MEMBERS',str(len(members)))+''.join(f'{{{b}UL,{n},{e}UL}},\n' for b,n,e in children)+'};\nstatic const struct session_range session_ranges[]={\n'+''.join(f'{{{a}UL,{s}}},\n' for a,s in ranges)+'};\n'+f'#define SESSION_RANGE_COUNT {len(ranges)}u\n#define SESSION_BOOT_RANGE_COUNT {len(boot)}u\n'
    boot_bytes=sum(size for _,size in boot)
    if boot_bytes % 4096:
        raise ValueError('SimpleX boot snapshot ranges are not page aligned')
    boot_page_capacity=boot_bytes//4096
    (out/'session_layout.h').write_text(header);(out/'session-layout.json').write_text(json.dumps(dict(children=dict(zip(members,children)),boot_ranges=boot,ranges=ranges,private_shared=aliases,boot_page_capacity=boot_page_capacity,boot_snapshot_bytes=boot_bytes,saved_data_used=False),indent=2)+'\n')
    assert not any(m.get('mr')=='map_session_key' for m in domains['slint_ui'].findall('map'))
    assert 'map_disk_regs' not in aliases and 'map_disk_dma' in aliases
    all_domains={p.get('name'):p for p in system.iter('protection_domain')}
    key_owners={name for name,d in all_domains.items() if d.find("map[@mr='map_session_key']") is not None}
    assert key_owners=={'maps_lock_manager','offline_map','vault'}
    assert domains['slint_ui'].find("map[@mr='maps_lock_state']").get('perms')=='r'
    assert tuple(p.get('name') for p in manager.findall('protection_domain'))==members
    if include_browser_storage:
        # Browser persistence stays behind its existing browser-only vault
        # endpoint; the OS-lock group owns and clears only the transfer page.
        assert any({(e.get('pd'),e.get('id')) for e in c.findall('end')}=={('native_browser','6'),('vault','16')}
                   for c in system.findall('channel'))
        assert 'browser_transfer' in owned
        assert 'browser_tcp_io' in owned
    if browser_worker:
        assert {worker_region('worker_tcp_io', i) for i in range(len(WORKER_DOMAINS))} <= owned
    endpoints=set()
    for link in system.findall('channel'):
        ends=list(link)
        for i,e in enumerate(ends):
            key=(e.get('pd'),int(e.get('id')));assert key not in endpoints,key;endpoints.add(key)
            if e.get('pp')=='true':assert int(all_domains[e.get('pd')].get('priority'))<int(all_domains[ends[1-i].get('pd')].get('priority'))
    board=inputs/'sdk/board/qemu_virt_aarch64_el1/smp-debug';sysroot=root/'build/netsurf-native/sysroot'
    run('clang','--target=aarch64-none-elf','-mcpu=cortex-a53','-mstrict-align','-ffreestanding','-fno-stack-protector','-O2','-Wall','-Wextra',*(['-DLADYBIRD_WORKER_TCP=1','-DDESKTOP_BROWSER_NETWORK=1','-DDESKTOP_PRIVATE_TCP=1','-I'+str(root/'tests/net/include')] if browser_worker else []),f'-DSESSION_MAX_BOOT_PAGES={boot_page_capacity}',f'-DSESSION_SNAPSHOT_BYTES={boot_bytes}','-I'+str(board/'include'),'-I'+str(sysroot/'include'),'-I'+str(out),'-c',root/'experiments/mobile-browser/maps_lock.c','-o',out/'maps-lock.o')
    run('ld.lld','-L',board/'lib','-L',sysroot/'lib','-T',board/'lib/microkit.ld',out/'maps-lock.o','--start-group','-lmicrokit','-lc','--end-group','-o',out/'maps-lock.elf')
