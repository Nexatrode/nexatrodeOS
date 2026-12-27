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
def attach(root):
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
  if pd.get('name') in names:root.append(pd)
 worker=root.find("protection_domain[@name='browser_https']")
 for c in donor.findall('channel'):
  if all(e.get('pd') in names for e in c.findall('end')):root.append(c)
 eth=root.find("protection_domain[@name='ethernet_driver']");eth.findall('map')[0].set('mr','device_page_0')
 rng=root.find("protection_domain[@name='entropy_rng']");rng.find("map[@mr='rng_mmio']").set('mr','device_page_1')
 def mapping(pd,mr,va,symbol,perms):ET.SubElement(pd,'map',mr=mr,vaddr=hex(va),perms=perms,setvar_vaddr=symbol)
 ui=root.find("protection_domain[@name='ladybird_web']");mapping(ui,'https_request',0x71000000,'https_request','rw');mapping(ui,'https_response',0x72000000,'https_response','r')
 c=ET.SubElement(root,'channel');ET.SubElement(c,'end',pd='ladybird_web',id='3');ET.SubElement(c,'end',pd='browser_https',id='0')
 used={m.get('mr') for pd in root.findall('protection_domain') for m in pd.findall('map')};existing={m.get('name') for m in root.findall('memory_region')}
 for m in donor.findall('memory_region'):
  if m.get('name') in used-existing:root.insert(0,m)
 assert used<={m.get('name') for m in root.findall('memory_region')}
 physical=[]
 for m in root.findall('memory_region'):
  if m.get('phys_addr'):
   start=int(m.get('phys_addr'),0);end=start+int(m.get('size'),0)
   assert all(end<=a or start>=b for a,b in physical),(m.attrib,physical);physical.append((start,end))
 return root

def build_worker(stage):
    validate_donor()
    base=out=stage
    inputs=Path(os.getenv('LADYBIRD_NATIVE_UTM_ACCELERATED_DIR','/Volumes/untitled/sel4-personal-os/.cache/utm-accelerated'))
    sdk_root=Path(os.getenv('LADYBIRD_NATIVE_MICROKIT_SDK',inputs/'sdk')).resolve()
    if 'LADYBIRD_NATIVE_MICROKIT_SDK' in os.environ:
        microkit_root=sdk_root.parent.parent
        sel4_prefix=Path(os.getenv('LADYBIRD_NATIVE_SEL4_PREFIX',microkit_root/'build/qemu_virt_aarch64_el1/smp-debug/sel4/install'))
    else:
        sel4_prefix=Path(os.getenv('LADYBIRD_NATIVE_SEL4_PREFIX',inputs/'sel4-install'))
    cfg=json.loads((stage/"fixture.json").read_text())
    def run(cmd,log,**kwargs):
        with open(log,"w") as f:subprocess.run(list(map(str,cmd)),stdout=f,stderr=subprocess.STDOUT,check=True,**kwargs)
    here = Path(__file__).resolve().parent
    repo = here.parents[1]
    board = sdk_root / 'board/qemu_virt_aarch64_el1/smp-debug'
    target = base / 'https-cargo'
    env = dict(os.environ, SEL4_PREFIX=str(sel4_prefix),
               SEL4_INCLUDE_DIRS=str(board / 'include'), CARGO_TARGET_DIR=str(target),
               PATH='/opt/homebrew/opt/llvm/bin:/opt/homebrew/bin:' + os.environ['PATH'],
               CC_aarch64_sel4_microkit='/opt/homebrew/opt/llvm/bin/clang',
               AR_aarch64_sel4_microkit='/opt/homebrew/opt/llvm/bin/llvm-ar',
               CFLAGS_aarch64_sel4_microkit='--target=aarch64-none-elf -ffreestanding -I' + str(repo/'experiments/ghc-microkit/freestanding-headers'))
    env.update(LADYBIRD_GOOD_PORT=str(cfg['good_port']),LADYBIRD_BAD_PORT=str(cfg['bad_port']),NETSURF_TEST_CA_DER=str(stage/'test-fixture-tls/ca.der'))
    features=['--features','test-fixtures']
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

    for name in ('eth_driver.elf','network_virt_tx.elf','network_virt_rx.elf','network_copy.elf','dhcp_client.elf','rust_entropy_rng.elf','timer_driver.elf','poller.elf'):
        shutil.copyfile(DONOR/name,stage/name)
