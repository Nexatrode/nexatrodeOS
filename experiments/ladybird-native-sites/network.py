# SPDX-License-Identifier: BSD-2-Clause
"""Owned composition. Browser authority is two shared pages and one notification."""
import importlib.util,json,os,shutil,subprocess,xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).resolve().parent
DONOR=ROOT/'build/netsurf-native/guest-https-js-2x'
NETWORK_IMAGES=('eth_driver.elf','network_virt_tx.elf','network_virt_rx.elf','network_copy.elf','dhcp_client.elf','rust_entropy_rng.elf','timer_driver.elf','poller.elf')
def validate_donor(path=DONOR):
 import hashlib
 manifest=json.loads((path/'build.json').read_text())
 for name in NETWORK_IMAGES:assert hashlib.sha256((path/name).read_bytes()).hexdigest()==manifest['artifacts'][name],name
 return manifest
def attach(root, report_post=False, fetch_body=False):
 donor=ET.parse(DONOR/'native.system').getroot();names={'ethernet_driver','net_virt_tx','net_virt_rx','net_copier','dhcp_client','entropy_rng','timer_driver','timer_poller','browser_https'}
 # Split inherited 16KiB driver window into four shared page objects; NIC and
 # RNG reuse page0/page1 without overlapping physical region declarations.
 old=root.find("memory_region[@name='gpu_mmio']");root.remove(old)
 for i in range(4):ET.SubElement(root,'memory_region',name=f'device_page_{i}',size='0x1000',phys_addr=hex(0xa000000+i*4096))
 for pd in root.findall('protection_domain'):
  for m in list(pd.findall("map[@mr='gpu_mmio']")):
   pd.remove(m);va=int(m.get('vaddr'),0)
   for i in range(4):
    attrs=dict(m.attrib,mr=f'device_page_{i}',vaddr=hex(va+i*4096))
    if i:attrs.pop('setvar_vaddr',None)
    ET.SubElement(pd,'map',**attrs)
 for pd in donor.findall('protection_domain'):
  if pd.get('name') in names:
   if pd.get('name')=='dhcp_client':
    # Ladybird owns a private TCP page at channel 8 / slot 4. NetSurf's
    # donor uses channel 4 / slot 2, so preserve its general page but give
    # DHCP distinct browser and wallet wire pages for the isolated desktop
    # service profile.
    pd.find("map[@mr='haskell_tcp_io']").set('setvar_vaddr','haskell_tcp_page')
    ET.SubElement(pd,'map',mr='browser_tcp_io',vaddr='0x49001000',perms='rw',cached='true',setvar_vaddr='browser_tcp_page')
    ET.SubElement(pd,'map',mr='wallet_tcp_io',vaddr='0x49002000',perms='rw',cached='true',setvar_vaddr='wallet_tcp_page')
   root.append(pd)
 worker=root.find("protection_domain[@name='browser_https']")
 native_worker=root.find("protection_domain[@name='ladybird_worker']")
 for c in donor.findall('channel'):
  if all(e.get('pd') in names for e in c.findall('end')):
   ends={(e.get('pd'),e.get('id')) for e in c.findall('end')}
   # Replace the donor's NetSurf channel 4 mapping with the dedicated
   # browser endpoint compiled into this DHCP service.
   if ends!={('browser_https','1'),('dhcp_client','4')}:
    root.append(c)
 eth=root.find("protection_domain[@name='ethernet_driver']");eth.findall('map')[0].set('mr','device_page_0')
 rng=root.find("protection_domain[@name='entropy_rng']");rng.find("map[@mr='rng_mmio']").set('mr','device_page_1')
 def mapping(pd,mr,va,symbol,perms):ET.SubElement(pd,'map',mr=mr,vaddr=hex(va),perms=perms,setvar_vaddr=symbol)
 ui=root.find("protection_domain[@name='ladybird_web']");mapping(ui,'https_request',0x71000000,'https_request','rw');mapping(ui,'https_response',0x72000000,'https_response','r')
 if report_post or fetch_body:
  upload=ET.Element('memory_region',name='https_upload',size='0x4000',page_size='0x1000')
  root.insert(0,upload)
  mapping(ui,'https_upload',0x73000000,'https_upload','rw')
  mapping(worker,'https_upload',0x6a000000,'https_upload','r')
 # A dedicated worker may fetch its own script/resources through the same
 # HTTPS protection domain, but it receives separate request/response/upload
 # pages and a separate TCP slot. The browser and worker buffers never alias.
 if native_worker is not None:
  for name,size in (('worker_https_request','0x1000'),('worker_https_response','0x205000'),
                    ('worker_tcp_io','0x1000')):
   if root.find(f"memory_region[@name='{name}']") is None:
    root.insert(0,ET.Element('memory_region',name=name,size=size,page_size='0x1000'))
  mapping(worker,'worker_tcp_io',0x70001000,'worker_tcp_page','rw')
  dhcp=root.find("protection_domain[@name='dhcp_client']")
  mapping(dhcp,'worker_tcp_io',0x49003000,'browser_worker_tcp_page','rw')
  c=ET.SubElement(root,'channel')
  ET.SubElement(c,'end',pd='browser_https',id='7',pp='true',notify='false')
  ET.SubElement(c,'end',pd='dhcp_client',id='9',notify='false')
  mapping(worker,'worker_https_request',0x6a100000,'worker_https_request','r')
  mapping(worker,'worker_https_response',0x6b000000,'worker_https_response','rw')
  mapping(native_worker,'worker_https_request',0x75000000,'https_request','rw')
  mapping(native_worker,'worker_https_response',0x76000000,'https_response','r')
  if report_post or fetch_body:
   if root.find("memory_region[@name='worker_https_upload']") is None:
    root.insert(0,ET.Element('memory_region',name='worker_https_upload',size='0x4000',page_size='0x1000'))
   mapping(worker,'worker_https_upload',0x6c000000,'worker_https_upload','r')
   mapping(native_worker,'worker_https_upload',0x77000000,'https_upload','rw')
 # Native-sites includes the real sDDF timer service. The window-stage
 # software timer endpoint was wired to browser_input, but this ticker uses
 # a protected call carrying the timeout to timer_driver. Replace that
 # inherited route with the same timer-driver channel used by the mobile
 # browser profile.
 for c in list(root.findall('channel')):
  ends={(e.get('pd'),e.get('id')) for e in c.findall('end')}
  if ends=={('browser_tick','1'),('browser_input','2')}:
   root.remove(c)
 c=ET.SubElement(root,'channel')
 ET.SubElement(c,'end',pd='browser_tick',id='1',pp='true',notify='false')
 ET.SubElement(c,'end',pd='timer_driver',id='9',notify='true')
 c=ET.SubElement(root,'channel');ET.SubElement(c,'end',pd='ladybird_web',id='3');ET.SubElement(c,'end',pd='browser_https',id='0')
 c=ET.SubElement(root,'channel');ET.SubElement(c,'end',pd='browser_https',id='1',pp='true',notify='false');ET.SubElement(c,'end',pd='dhcp_client',id='8',notify='false')
 c=ET.SubElement(root,'channel');ET.SubElement(c,'end',pd='ladybird_web',id='5',pp='true',notify='false');ET.SubElement(c,'end',pd='browser_https',id='5',notify='false')
 if native_worker is not None:
  # Worker-agent control uses browser channels 8/9 and worker channels 0/1.
  c=ET.SubElement(root,'channel');ET.SubElement(c,'end',pd='ladybird_web',id='8');ET.SubElement(c,'end',pd='ladybird_worker',id='0')
  c=ET.SubElement(root,'channel');ET.SubElement(c,'end',pd='ladybird_web',id='9');ET.SubElement(c,'end',pd='ladybird_worker',id='1')
  # Keep HTTPS completion separate from worker-agent control.
  c=ET.SubElement(root,'channel');ET.SubElement(c,'end',pd='ladybird_worker',id='6');ET.SubElement(c,'end',pd='browser_https',id='6')
  c=ET.SubElement(root,'channel')
  ET.SubElement(c,'end',pd='ladybird_worker',id='7',pp='true',notify='false')
  ET.SubElement(c,'end',pd='timer_driver',id='15',notify='true')
 used={m.get('mr') for pd in root.findall('protection_domain') for m in pd.findall('map')};existing={m.get('name') for m in root.findall('memory_region')}
 for m in donor.findall('memory_region'):
  if m.get('name') in used-existing:root.insert(0,m)
 for name in ('browser_tcp_io','wallet_tcp_io'):
  if root.find(f"memory_region[@name='{name}']") is None:
   root.insert(0,ET.Element('memory_region',name=name,size='0x1000',page_size='0x1000'))
 # The Ladybird worker uses channel 1 to reach its dedicated slot-4 page.
 # Its symbol remains named haskell_tcp_page for reuse of the transport code.
 worker.find("map[@mr='haskell_tcp_io']").set('mr','browser_tcp_io')
 assert used<={m.get('name') for m in root.findall('memory_region')}
 physical=[]
 for m in root.findall('memory_region'):
  if m.get('phys_addr'):
   start=int(m.get('phys_addr'),0);end=start+int(m.get('size'),0)
   assert all(end<=a or start>=b for a,b in physical),(m.attrib,physical);physical.append((start,end))
 return root

def build_worker(stage):
    validate_donor()
    base=out=stage;inputs=Path("/Volumes/untitled/sel4-personal-os/.cache/utm-accelerated")
    # A selected native C++ rebuild may run after the original SDK volume has
    # been detached. Permit an explicit, locally staged SDK for this disposable
    # candidate, while still requiring its generated seL4 configuration.
    sdk_override=os.getenv('LADYBIRD_NATIVE_MICROKIT_SDK')
    cfg=json.loads((stage/"fixture.json").read_text())
    def run(cmd,log,**kwargs):
        with open(log,"w") as f:subprocess.run(list(map(str,cmd)),stdout=f,stderr=subprocess.STDOUT,check=True,**kwargs)
    here = Path(__file__).resolve().parent
    repo = here.parents[1]
    if sdk_override:
        sdk=Path(sdk_override).resolve()
        board=sdk/'board/qemu_virt_aarch64_el1/smp-debug'
        assert (board/'include/kernel/gen_config.json').is_file(),board
        sel4_prefix=sdk.parents[1]/'build/qemu_virt_aarch64_el1/smp-debug/sel4/install'
        assert (sel4_prefix/'libsel4/include/kernel/gen_config.json').is_file(),sel4_prefix
    else:
        board = inputs / 'sdk/board/qemu_virt_aarch64_el1/smp-debug'
        sel4_prefix=inputs/'sel4-install'
    from fixture_server import prepare as prepare_fixture
    prepare_fixture(stage)
    cfg=json.loads((stage/'fixture.json').read_text())
    target = base / 'https-cargo'
    env = dict(os.environ, SEL4_PREFIX=str(sel4_prefix),
               SEL4_INCLUDE_DIRS=str(board / 'include'), CARGO_TARGET_DIR=str(target),
               PATH='/opt/homebrew/opt/llvm/bin:/opt/homebrew/bin:' + os.environ['PATH'],
               CC_aarch64_sel4_microkit='/opt/homebrew/opt/llvm/bin/clang',
               AR_aarch64_sel4_microkit='/opt/homebrew/opt/llvm/bin/llvm-ar',
               CFLAGS_aarch64_sel4_microkit='--target=aarch64-none-elf -ffreestanding -I' + str(repo/'experiments/ghc-microkit/freestanding-headers'))
    env.update(LADYBIRD_GOOD_PORT=str(cfg['good_port']),LADYBIRD_BAD_PORT=str(cfg['bad_port']),LADYBIRD_CORS_PORT=str(cfg['cors_port']),NETSURF_TEST_CA_DER=str(stage/'test-fixture-tls/ca.der'))
    body_feature=os.getenv('LADYBIRD_NATIVE_FETCH_CANDIDATE','1')!='0'
    # Both the desktop and mobile browser get their own dedicated TCP slot
    # (channel 8 / slot 4 / page 0).  The default worker profile uses the
    # NetSurf slot and reports DNS errors before it can dispatch a query.
    features=['--features',','.join(['test-fixtures','desktop-tcp']+(['csp-report'] if os.getenv('LADYBIRD_NATIVE_INNER_HTML_CANDIDATE','1')!='0' else [])+(['fetch-body'] if body_feature else []))]
    run(['cargo', '+nightly-2026-09-25', 'build', *features, '--locked', '--offline', '--release', '-Zjson-target-spec',
         '--config', repo / 'rust/.cargo/config.toml', '--manifest-path', here / 'https-worker/Cargo.toml',
         '--target', repo / 'rust/targets/aarch64-sel4-microkit.json'], out / 'https-worker.log', env=env, cwd=repo)
    # Preserve exact dependency licenses alongside this optional worker binary.
    metadata = subprocess.check_output(['cargo','+nightly-2026-09-25','metadata','--offline','--locked','--format-version','1','--manifest-path',str(here/'https-worker/Cargo.toml')],env=env,cwd=repo)
    notices=out/'licenses';notices.mkdir(exist_ok=True)
    inventory=[]
    for package in json.loads(metadata)['packages']:
        directory=Path(package['manifest_path']).parent
        item={key:package.get(key) for key in ('name','version','license','source','repository')}
        item['notice_files']=[]
        for path in directory.iterdir():
            if path.is_file() and path.name.lower().startswith(('license','copying','notice','copyright')):
                name='https-'+package['name']+'-'+package['version']+'-'+path.name
                shutil.copyfile(path,notices/name);item['notice_files'].append(name)
        inventory.append(item)
    (notices/'https-crates.json').write_text(json.dumps(inventory,indent=2)+'\n')
    shutil.copyfile(target/'aarch64-sel4-microkit/release/ladybird-https-worker.elf',out/'https-worker.elf')
    (out/'https-worker.json').write_text(json.dumps({
        'features': ['desktop-tcp', 'test-fixtures'] +
            (['csp-report'] if os.getenv('LADYBIRD_NATIVE_INNER_HTML_CANDIDATE','1')!='0' else [])+
            (['fetch-body'] if body_feature else []),
        'tcp_layout': 'private-slot-4',
        'artifact': 'https-worker.elf',
    }, indent=2) + '\n')

    # The phone's DHCP server exposes its dedicated browser transport at
    # channel 8 / slot 4 / page 0, just like the desktop browser.  Keep a
    # separately compiled worker so the older NetSurf worker layout (slot 2,
    # page 2) cannot accidentally be packaged with Ladybird.
    mobile_target = base / 'https-mobile-cargo'
    mobile_env = dict(env, CARGO_TARGET_DIR=str(mobile_target))
    mobile_features = ['--features', ','.join(['test-fixtures', 'desktop-tcp'] +
        (['csp-report'] if os.getenv('LADYBIRD_NATIVE_INNER_HTML_CANDIDATE','1')!='0' else [])+
        (['fetch-body'] if body_feature else []))]
    run(['cargo', '+nightly-2026-09-25', 'build', *mobile_features, '--locked', '--offline', '--release', '-Zjson-target-spec',
         '--config', repo / 'rust/.cargo/config.toml', '--manifest-path', here / 'https-worker/Cargo.toml',
         '--target', repo / 'rust/targets/aarch64-sel4-microkit.json'], out / 'https-worker-mobile.log', env=mobile_env, cwd=repo)
    shutil.copyfile(mobile_target/'aarch64-sel4-microkit/release/ladybird-https-worker.elf',out/'https-worker-mobile.elf')
    (out/'https-worker-mobile.json').write_text(json.dumps({
        'features': ['desktop-tcp', 'test-fixtures'] +
            (['csp-report'] if os.getenv('LADYBIRD_NATIVE_INNER_HTML_CANDIDATE','1')!='0' else [])+
            (['fetch-body'] if body_feature else []),
        'tcp_layout': 'private-slot-4',
        'artifact': 'https-worker-mobile.elf',
    }, indent=2) + '\n')

    # Compile a separate transport candidate with a second set of shared pages
    # and a worker-only notification endpoint. It remains uncomposed until the
    # matching ladybird_worker domain exists in the caller's SDF.
    worker_client_target = base / 'https-worker-client-cargo'
    worker_client_env = dict(env, CARGO_TARGET_DIR=str(worker_client_target))
    worker_client_features = ['--features', ','.join(['test-fixtures', 'desktop-tcp', 'worker-client'] +
        (['csp-report'] if os.getenv('LADYBIRD_NATIVE_INNER_HTML_CANDIDATE','1')!='0' else [])+
        (['fetch-body'] if body_feature else []))]
    run(['cargo', '+nightly-2026-09-25', 'build', *worker_client_features, '--locked', '--offline', '--release', '-Zjson-target-spec',
         '--config', repo / 'rust/.cargo/config.toml', '--manifest-path', here / 'https-worker/Cargo.toml',
         '--target', repo / 'rust/targets/aarch64-sel4-microkit.json'], out / 'https-worker-multiclient-candidate.log', env=worker_client_env, cwd=repo)
    candidate_elf = out / 'https-worker-multiclient-candidate.elf'
    shutil.copyfile(worker_client_target/'aarch64-sel4-microkit/release/ladybird-https-worker.elf', candidate_elf)
    import hashlib
    notify_source = here / 'worker_https_notify.c'
    notify_object = out / 'worker-https-notify-candidate.o'
    notify_command = ['/opt/homebrew/opt/llvm/bin/clang', '--target=aarch64-none-elf',
        '-mcpu=cortex-a53', '-O2', '-g', '-ffreestanding', '-fno-stack-protector',
        '-I', board / 'include', '-c', notify_source, '-o', notify_object]
    run(notify_command, out / 'worker-https-notify-candidate.log')
    (out/'https-worker-multiclient-candidate.json').write_text(json.dumps({
        'artifact': str(candidate_elf),
        'sha256': hashlib.sha256(candidate_elf.read_bytes()).hexdigest(),
        'client_notify_object': str(notify_object),
        'client_notify_sha256': hashlib.sha256(notify_object.read_bytes()).hexdigest(),
        'features': ['desktop-tcp', 'worker-client', 'test-fixtures'] +
            (['csp-report'] if os.getenv('LADYBIRD_NATIVE_INNER_HTML_CANDIDATE','1')!='0' else [])+
            (['fetch-body'] if body_feature else []),
        'worker_client_channel': 6,
        'worker_tcp_channel': 7,
        'worker_tcp_slot': 5,
        'linked': False,
        'sdf_requires_ladybird_worker': True,
    }, indent=2) + '\n')

    for name in ('eth_driver.elf','network_virt_tx.elf','network_virt_rx.elf','network_copy.elf','dhcp_client.elf','rust_entropy_rng.elf','timer_driver.elf','poller.elf'):
        shutil.copyfile(DONOR/name,stage/name)
    if sdk_override:
        # The already-tested desktop DHCP client is unchanged by the browser
        # candidate. Reuse its recorded isolated channel/slot profile when the
        # external SDDF source tree needed to rebuild it is not mounted.
        profile=json.loads((stage/'dhcp-network-profile.json').read_text())
        assert profile=={'browser_channel':8,'browser_slot':4,'private_pages':True,'desktop_browser_network':True}
        dhcp=stage/'network/dhcp_client.elf'
        assert dhcp.is_file() and b'browser_tcp_page' in dhcp.read_bytes()
        shutil.copyfile(dhcp,stage/'dhcp_client.elf')
    else:
        build_desktop_dhcp(stage,inputs)

def build_desktop_dhcp(stage,inputs,worker_clients=False):
    """Build the base network domain or the two-lane worker probe variant."""
    build=stage/('worker-network' if worker_clients else 'network');build.mkdir(exist_ok=True)
    sdk=build/'sdk';(sdk/'board').mkdir(parents=True,exist_ok=True)
    board_link=sdk/'board/qemu_virt_aarch64'
    if not board_link.exists():board_link.symlink_to(inputs/'sdk/board/qemu_virt_aarch64_el1')
    bin_link=sdk/'bin'
    if not bin_link.exists():bin_link.symlink_to(inputs/'sdk/bin')
    shutil.copyfile(ROOT/'tests/net/net.mk',build/'Makefile')
    env=dict(os.environ,PATH='/opt/homebrew/opt/llvm/bin:/opt/homebrew/bin:'+os.environ['PATH'])
    def run(cmd,log):
        with (build/log).open('w') as output:subprocess.run(list(map(str,cmd)),stdout=output,stderr=subprocess.STDOUT,check=True,cwd=ROOT,env=env)
    flags='-DDNS_SERVER_PORT=53 -DDESKTOP_BROWSER_NETWORK=1 -DDESKTOP_PRIVATE_TCP=1'
    if worker_clients:
        flags+=' -DLADYBIRD_WORKER_TCP=1'
    run(['make','-C',build,'-j4','dhcp_client.elf',f'NET_SRC={ROOT}/tests/net',f'NET_INCLUDE={ROOT}/tests/net/include',f'MICROKIT_SDK={sdk.resolve()}','MICROKIT_BOARD=qemu_virt_aarch64','MICROKIT_CONFIG=smp-debug',f'SDDF={inputs.parent}/sddf-personal-os',f'MBEDTLS_DIR={inputs.parent}/mbedtls-3.6.2',f'EXTRA_CFLAGS={flags}','NEXAWAL_UTM_WIDE_RX=1','NEXAWAL_UTM_RX_NOTIFY=1','NEXAWAL_UTM_RX_AHEAD=1'],'dhcp-client-build.log')
    obj='/opt/homebrew/opt/llvm/bin/llvm-objcopy'
    for section in ('timer_client_config','net_client_config','lib_sddf_lwip_config'):
        data=build/(section+'.data')
        run([obj,'--dump-section',f'.{section}={data}',DONOR/'dhcp_client.elf'],f'dhcp-{section}-dump.log')
        run([obj,'--update-section',f'.{section}={data}',build/'dhcp_client.elf'],f'dhcp-{section}-update.log')
    if worker_clients:
        shutil.copyfile(build/'dhcp_client.elf',stage/'dhcp-client-worker-probe.elf')
        return
    shutil.copyfile(build/'dhcp_client.elf',stage/'dhcp_client.elf')
    (stage/'dhcp-network-profile.json').write_text(json.dumps({'browser_channel':8,'browser_slot':4,'private_pages':True,'desktop_browser_network':True},indent=2)+'\n')
