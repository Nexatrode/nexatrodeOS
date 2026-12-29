#!/usr/bin/env python3
"""Build the shared native apps in the disposable 2x ARM64 desktop.

Public prepared drivers are read-only inputs. Default test disks use a development
key; --wrapped-session uses fresh passphrase enrollment with no installation key.
Closing windows retains services. A wrapped full-session lock scrubs/restarts them.
"""
import argparse, copy, hashlib, json, os
from pathlib import Path
import shutil, struct, subprocess, sys
import xml.etree.ElementTree as ET
ROOT=Path(__file__).resolve().parents[1]
BOARD='qemu_virt_aarch64_el1'; CONFIG='smp-debug'

def validate_composer_sdk(config, *, ladybird):
    bits=int(config.get('ROOT_CNODE_SIZE_BITS',0))
    if ladybird and bits<18:
        raise ValueError(f'native Ladybird desktop needs a CNode-18 composer SDK (found CNode-{bits}); pass --composer-sdk')
    return bits

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--inputs',type=Path,required=True)
    p.add_argument('--storage',type=Path,required=True)
    p.add_argument('--shell-base',type=Path,required=True)
    p.add_argument('--composer',type=Path,required=True,help='large-page composer for the combined app ELF footprint')
    p.add_argument('--composer-sdk',type=Path,help='Microkit SDK whose initializer composes the final image; defaults to --inputs/sdk')
    p.add_argument('--output',type=Path,required=True)
    p.add_argument('--resume',action='store_true')
    p.add_argument('--maps',action='store_true',help='opt-in fourth offline CoMaps-data window; current GPU/resize profile only')
    p.add_argument('--map-storage',action='store_true',help='two pinned public regions on a separate disposable disk')
    browser_group=p.add_mutually_exclusive_group()
    browser_group.add_argument('--browser',action='store_true',help='add windowed NetSurf with its own HTTPS session')
    browser_group.add_argument('--ladybird',action='store_true',help='add the native Ladybird frontend with a supervised window surface')
    p.add_argument('--ladybird-workers',action='store_true',help='enable the isolated, runtime-tested dedicated-worker service; requires wrapped disposable desktop session')
    p.add_argument('--ladybird-stage',type=Path,help='Ladybird build stage to embed (defaults to native-sites); use a disposable candidate stage for experiments')
    p.add_argument('--ladybird-storage',action='store_true',help='opt in to encrypted browser storage inside the wrapped Ladybird lock group; disposable UTM only')
    p.add_argument('--ladybird-storage-stage',type=Path,help='verified vault-backed Ladybird storage stage inside build/ (defaults to build/ladybird-native-storage-profile when current)')
    p.add_argument('--virgl',action='store_true',help='experimental isolated retained-texture GPU compositor')
    p.add_argument('--gpu-verify',action='store_true',help='export GPU readback for pixel tests (adds frame overhead)')
    p.add_argument('--desktop-resize',action='store_true',help='native display-only SPICE agent and bounded 2x dynamic viewport')
    p.add_argument('--wrapped-session',action='store_true',help='disposable passphrase-wrapped three-app restart group; requires its private composer and a fresh disk')
    p.add_argument('--gated-agent',type=Path,help='optional updated public SimpleX agent ELF for wrapped sessions')
    p.add_argument('--lock-idle-ms',type=int,default=60000)
    p.add_argument('--map-private',action='store_true',help='opt-in app-scoped encrypted saved places; disposable data only')
    p.add_argument('--map-import',action='store_true',help='fresh local-pack import and transactional update fixture')
    p.add_argument('--map-walk-graph',type=Path,help='public bounded walking graph for the disposable local region')
    p.add_argument('--map-address-index',type=Path,help='public NXADDR01 index for disposable Liechtenstein Files fixtures')
    p.add_argument('--map-large-import',action='store_true',help='stream bounded paged-region bundles through Files on a fresh 384 MiB map disk')
    p.add_argument('--map-files-fixture',action='store_true',help='seed only public disposable sample packs; never personal data')
    p.add_argument('--map-files',action='store_true',help='trusted selected-file picker with public disposable sample files')
    a=p.parse_args()
    if a.ladybird:a.browser=True
    ladybird_stage=(a.ladybird_stage or ROOT/'build/ladybird-native-sites').resolve()
    if a.ladybird_stage and not ladybird_stage.is_relative_to(ROOT/'build'):
        p.error('--ladybird-stage must be a build stage inside this worktree')
    if a.ladybird_stage and not a.ladybird:
        p.error('--ladybird-stage requires --ladybird')
    if a.ladybird_storage and not (a.ladybird and a.wrapped_session):p.error('--ladybird-storage requires --ladybird --wrapped-session')
    if a.ladybird_workers and not (a.ladybird and a.wrapped_session):p.error('--ladybird-workers requires --ladybird --wrapped-session')
    if a.ladybird_storage_stage and not a.ladybird_storage:p.error('--ladybird-storage-stage requires --ladybird-storage')
    if a.ladybird_storage_stage and not a.ladybird_storage_stage.resolve().is_relative_to(ROOT/'build'):
        p.error('--ladybird-storage-stage must be inside this worktree build directory')
    if a.map_walk_graph and not a.map_address_index:p.error('--map-walk-graph requires --map-address-index')
    if a.map_address_index and not a.map_large_import:p.error('--map-address-index requires --map-large-import')
    if a.map_large_import and not a.map_files:p.error('--map-large-import requires --map-files')
    if a.map_files_fixture and not a.map_files:p.error('--map-files-fixture requires --map-files')
    if a.map_files and not a.map_import:p.error('--map-files requires --map-import')
    if a.map_import and not (a.wrapped_session and a.map_private):p.error('--map-import requires --wrapped-session --map-private')
    if a.map_storage and not a.maps:p.error('--map-storage requires --maps')
    if a.map_private and not a.map_storage:p.error('--map-private requires --map-storage')
    if a.maps and not (a.browser and a.virgl and a.desktop_resize):p.error('--maps requires --browser --virgl --desktop-resize')
    if a.maps and a.wrapped_session and not a.map_private:p.error('locked Maps requires --map-storage --map-private')
    app_count=4 if a.maps else 3 if a.browser else 2
    if a.desktop_resize and not (a.browser and a.virgl):p.error('--desktop-resize requires --browser --virgl')
    if a.wrapped_session and not (a.browser and a.virgl and a.desktop_resize):p.error('--wrapped-session requires the full three-app resize profile')
    if not 10000<=a.lock_idle_ms<=600000:p.error('lock idle must be 10000..600000 ms')
    inputs=a.inputs.resolve(); out=a.output.resolve(); storage=a.storage.resolve(); shellbase=a.shell_base.resolve()
    composer_sdk=(a.composer_sdk or inputs/'sdk').resolve()
    composer_config=composer_sdk/'board'/BOARD/CONFIG/'include/kernel/gen_config.json'
    composer_initialiser=composer_sdk/'board'/BOARD/CONFIG/'elf/initialiser.elf'
    if not composer_config.is_file() or not composer_initialiser.is_file():
        p.error(f'composer SDK is missing the {BOARD}/{CONFIG} config or initializer: {composer_sdk}')
    composer_kernel=json.loads(composer_config.read_text())
    try:validate_composer_sdk(composer_kernel,ladybird=a.ladybird)
    except ValueError as error:p.error(str(error))
    if (out.exists() and not (a.resume and (out/'.disposable-build').is_file())) or not out.is_relative_to(ROOT/'build') or out.is_relative_to(inputs): p.error('use a fresh worktree build directory')
    out.mkdir(parents=True,exist_ok=a.resume)
    if (out/'build.json').exists():
        old=json.loads((out/'build.json').read_text())
        if bool(old.get('wrapped_session'))!=a.wrapped_session or bool(old.get('map_import'))!=a.map_import or bool(old.get('map_files'))!=a.map_files or bool(old.get('map_large_import'))!=a.map_large_import or bool(old.get('ladybird_storage'))!=a.ladybird_storage:p.error('use a fresh stage for a different disk/key format')
    (out/'.disposable-build').touch()
    sdk=inputs/'sdk';board=sdk/'board'/BOARD/CONFIG
    env=dict(os.environ,PATH='/opt/homebrew/opt/llvm/bin:/opt/homebrew/bin:'+os.environ['PATH'],
        SEL4_PREFIX=str(inputs/'sel4-install'),SEL4_INCLUDE_DIRS=str(board/'include'),
        CARGO_TARGET_DIR=str(ROOT/'build/desktop-apps-cargo'),
        SLINT_FONT_SIZES='12,14,15,16,18,20,22,24,25,28,30,32,38,42,44,48,52')
    def run(*args,**kw):subprocess.run(list(map(str,args)),cwd=ROOT,env=kw.pop("env",env),check=True,**kw)
    def cargo(manifest,features,bins,target='build/desktop-apps-cargo'):
        e=dict(env,CARGO_TARGET_DIR=str(ROOT/target))
        if manifest=='rust/Cargo.toml':e.update(CC_aarch64_sel4_microkit='clang',AR_aarch64_sel4_microkit='llvm-ar',ARFLAGS_aarch64_sel4_microkit='--format=gnu',CFLAGS_aarch64_sel4_microkit=f'--target=aarch64-none-elf -ffreestanding -I{ROOT}/experiments/ghc-microkit/freestanding-headers')
        command=['cargo','+nightly-2026-09-25','build','--locked','--offline','--release','-Zjson-target-spec','--config',ROOT/'rust/.cargo/config.toml','--manifest-path',ROOT/manifest,'--target',ROOT/'rust/targets/aarch64-sel4-microkit.json','--features',features]
        for b in bins:command+=['--bin',b]
        subprocess.run(list(map(str,command)),cwd=ROOT,env=e,check=True)
        return ROOT/target/'aarch64-sel4-microkit/release'
    target=cargo('experiments/slint-notes/Cargo.toml','desktop-chat-window,desktop-apps-observe'+(',desktop-resize-app' if a.desktop_resize else ''),['slint_notes_utm','slint_photo_reader','slint_photo_worker','slint_transcript_worker'])
    shutil.copyfile(target/'slint_notes_utm.elf',out/'chat_ui.elf')
    for b in ('slint_photo_reader','slint_photo_worker','slint_transcript_worker'):shutil.copyfile(target/(b+'.elf'),out/(b+'.elf'))
    target=cargo('experiments/slint-notes/Cargo.toml','desktop-wallet-window,desktop-apps-observe'+(',desktop-resize-app' if a.desktop_resize else ''),['slint_notes_utm'])
    shutil.copyfile(target/'slint_notes_utm.elf',out/'wallet_ui.elf')
    shell_features=['desktop-maps-shell' if a.maps else 'desktop-resize-shell' if a.desktop_resize else 'desktop-virgl-shell' if a.virgl else 'desktop-browser-shell' if a.browser else 'desktop-apps-shell']
    if a.ladybird:shell_features.append('desktop-ladybird-shell')
    target=cargo('experiments/slint-notes/Cargo.toml',','.join(shell_features),['desktop_shell'])
    shutil.copyfile(target/'desktop_shell.elf',out/'desktop_shell.elf')
    bins=['rust_vault_disk','rust_messages_agent_app','rust_entropy_rng','rust_clock']
    target=cargo('rust/Cargo.toml','storage-test,simplex-agent-vault,utm-slint-input,utm-photo-reader,utm-transcript-worker'+(',utm-maps-private' if a.map_private else ''),bins,'build/desktop-apps-backends')
    for b in bins:shutil.copyfile(target/(b+'.elf'),out/(b+'.elf'))
    if a.wrapped_session:
        target=cargo('rust/Cargo.toml','storage-test,utm-simplex-live-test,utm-slint-input'+(',utm-browser-storage' if a.ladybird_storage else '')+(',utm-maps-session-lock' if a.maps else '')+(',utm-files-picker-fixture' if a.map_files_fixture else ',utm-files-picker' if a.map_files else '')+(',utm-files-large' if a.map_large_import else ''),['rust_vault_disk','rust_entropy_rng'],'build/desktop-apps-wrapped-backend')
        sections=subprocess.check_output(['llvm-readelf','-S',target/'rust_vault_disk.elf'],text=True,env=env)
        assert '.utm_vault_key' not in sections,'installation key forbidden in disposable lock'
        shutil.copyfile(target/'rust_vault_disk.elf',out/'rust_vault_disk.elf')
        # The authenticator's dedicated RNG endpoint (4) is enabled only by
        # utm-device-lock, inherited through the wrapped-session feature set.
        shutil.copyfile(target/'rust_entropy_rng.elf',out/'rust_entropy_rng.elf')
        target=cargo('experiments/slint-notes/Cargo.toml','desktop-trio-lock-auth',['slint_lifecycle_lock'],'build/desktop-trio-auth-cargo')
        shutil.copyfile(target/'slint_lifecycle_lock.elf',out/'auth.elf')
    target=cargo('rust/Cargo.toml','wallet-https',['rust_scan_worker'],'build/desktop-apps-backends')
    shutil.copyfile(target/'rust_scan_worker.elf',out/'rust_scan_worker.elf')
    subprocess.run([str(ROOT/'experiments/ghc-microkit/build_wallet_scan_workers.sh'),str(inputs/'sel4-install'),str(out),'--handoff-prime-m1-100',*(['--event-pump'] if a.wrapped_session else [])],cwd=ROOT,env=dict(env,CARGO_TARGET_DIR=str(ROOT/'build/desktop-apps-wallet')),check=True)
    subprocess.run(['cargo','+nightly-2026-09-25','build','--offline','--locked','--manifest-path',str(ROOT/'rust/walletcore-core/Cargo.toml'),'--example','disposable_wallet'],cwd=ROOT,env=dict(env,CARGO_TARGET_DIR=str(ROOT/'build/desktop-apps-host')),check=True)
    if a.browser:
        sys.path.insert(0,str(ROOT/'experiments/desktop-apps'))
        if a.ladybird:
            import ladybird as desktop_ladybird
            if a.ladybird_storage:
                default_storage_stage=(ROOT/'build/ladybird-native-storage-profile').resolve()
                if a.ladybird_storage_stage is not None:
                    storage_stage=a.ladybird_storage_stage.resolve()
                elif (default_storage_stage/'browser-storage-build.json').is_file():
                    storage_stage=default_storage_stage
                else:
                    storage_stage=out/'ladybird-storage-stage'
                    subprocess.run([
                        sys.executable,
                        str(ROOT/'experiments/ladybird-native-sites/storage_profile.py'),
                        '--output', str(storage_stage), *(['--worker-candidate'] if a.ladybird_workers else []),
                    ],cwd=ROOT,env=env,check=True)
                desktop_ladybird.build(ROOT,out,storage_stage,storage=True,workers=a.ladybird_workers)
            else:
                desktop_ladybird.build(ROOT,out,ladybird_stage,workers=a.ladybird_workers)
            tick_stage=ROOT/'build/ladybird-native-window'
            tick_manifest=json.loads((tick_stage/'build.json').read_text())
            ticker=tick_stage/'ticker.elf'
            assert hashlib.sha256(ticker.read_bytes()).hexdigest()==tick_manifest['artifacts']['ticker.elf']
            shutil.copyfile(ticker,out/'ticker.elf')
        else:
            import browser as desktop_browser
            desktop_browser.build(ROOT,out,inputs,ROOT/'build/netsurf-native',resize=a.desktop_resize)
    if a.maps:
        import maps as desktop_maps
        map_pin=desktop_maps.build(ROOT,out,inputs,run,storage=a.map_storage,private=a.map_private,session=a.wrapped_session,importing=a.map_import,files=a.map_files,files_fixture=a.map_files_fixture,large=a.map_large_import,address_index=a.map_address_index,routing=a.map_walk_graph)
    # Only the public agent code/config is imported. Never the vault ELF.
    default_gated=ROOT/'build/mobile-browser/gated-agent/agentstore_probe.elf'
    agent_source=(a.gated_agent.resolve() if a.gated_agent else (default_gated if a.wrapped_session and default_gated.is_file() else inputs/'pds/agentstore_probe.elf'))
    shutil.copyfile(agent_source,out/'agentstore_probe.elf')
    for b in ('blk_driver.elf','blk_virt.elf'):shutil.copyfile(storage/b,out/b)
    for section in ('blk_client_config',):
        data=out/'blk-client-public-config.data'
        config=bytearray((storage/'blk_client_vault.data').read_bytes())
        assert len(config)==80 and config[:5]==b'sDDF\x02'
        for offset,address in [(8,0x48001000),(24,0x48002000),(40,0x48003000),(64,0x48004000)]:struct.pack_into('<Q',config,offset,address)
        data.write_bytes(config)
        run('llvm-objcopy','--update-section',f'.{section}={data}',out/'rust_vault_disk.elf')
    import desktop_simplex_network
    if not (a.resume and (out/'network/sdk/board/qemu_virt_aarch64').exists()):
        desktop_simplex_network.prepare(ROOT,out,inputs,run)
    else:
        assert (out/'network/sdk/board/qemu_virt_aarch64').resolve()==(inputs/'sdk/board/qemu_virt_aarch64_el1').resolve()
        for section in ('timer_client_config','net_client_config','lib_sddf_lwip_config'):
            run('llvm-objcopy','--dump-section',f'.{section}={out}/network/{section}.data',inputs/'pds/dhcp_client.elf')
    # This static fixture has no session lock manager. Do not import the
    # lock fixture's initially-closed network gate. Transport recovery remains.
    for name in ('dhcp_client.o','haskell_tcp_service.o','dhcp_client.elf'):(out/'network'/name).unlink(missing_ok=True)
    # Upgrade the network's wallet receive path.
    network_flags=['-DDNS_SERVER_PORT=53']
    if a.browser:
        network_flags.extend(('-DDESKTOP_BROWSER_NETWORK=1','-DDESKTOP_PRIVATE_TCP=1'))
    if a.ladybird_workers:
        network_flags.append('-DLADYBIRD_WORKER_TCP=1')
    if a.wrapped_session:
        network_flags.extend(('-DSIMPLEX_LOCK_LIFECYCLE=1','-DDESKTOP_LOCK_NETWORK=1'))
    run('make','-C',out/'network','-j4','dhcp_client.elf',f'NET_SRC={ROOT}/tests/net',f'NET_INCLUDE={ROOT}/tests/net/include',f'MICROKIT_SDK={out}/network/sdk','MICROKIT_BOARD=qemu_virt_aarch64',f'MICROKIT_CONFIG={CONFIG}',f'SDDF={inputs.parent}/sddf-personal-os',f'MBEDTLS_DIR={inputs.parent}/mbedtls-3.6.2','EXTRA_CFLAGS='+' '.join(network_flags),'NEXAWAL_UTM_WIDE_RX=1','NEXAWAL_UTM_RX_NOTIFY=1','NEXAWAL_UTM_RX_AHEAD=1')
    for section in ('timer_client_config','net_client_config','lib_sddf_lwip_config'):
        run('llvm-objcopy','--update-section',f'.{section}={out}/network/{section}.data',out/'network/dhcp_client.elf')
    shutil.copyfile(out/'network/dhcp_client.elf',out/'dhcp_client.elf')
    if a.virgl and not a.browser:p.error('VirGL currently requires the three-app fixture')
    if a.gpu_verify and not a.virgl:p.error('--gpu-verify requires --virgl')
    flags=['clang',*(['-DMAP_FILES=1'] if a.map_files else []),'--target=aarch64-none-elf','-mcpu=cortex-a53','-mgeneral-regs-only','-std=gnu11','-O2','-ffreestanding','-fno-stack-protector','-nostdlib','-Wall','-Wextra','-Werror','-I',board/'include']
    run(*flags,*(['-DDESKTOP_DYNAMIC'] if a.desktop_resize else []),*(['-DDESKTOP_VIRGL'] if a.virgl else []),*([f'-DDESKTOP_APP_COUNT={app_count}'] if a.browser else []),'-DDESKTOP_SCALE=2u','-DSLINT_FRAME_WIDTH=2560u','-DSLINT_FRAME_HEIGHT=1600u','-DSLINT_FRAME_REGION_BYTES=0x1000000u','-c',ROOT/'experiments/desktop-apps/manager.c','-o',out/'manager.o')
    run('ld.lld','-L',board/'lib',out/'manager.o','-lmicrokit','-T','microkit.ld','-o',out/'manager.elf')
    run(*flags,'-c',ROOT/'experiments/desktop-simplex/environment.c','-o',out/'environment.o')
    run('ld.lld','-L',board/'lib',out/'environment.o','-lmicrokit','-T','microkit.ld','-o',out/'environment.elf')
    # The shell base's public graphics inputs match its 2560x1600 frame contract.
    for b in ('gpu_client.elf',):shutil.copyfile(shellbase/b,out/b)
    for b in ('gpu_driver.elf','gpu_virt.elf','input_driver.elf','timer_driver.elf','timer_poller.elf'):
        shutil.copyfile(inputs/'pds'/b,out/b)
    source=ET.parse(ROOT/'experiments/hvf-smp/accelerated.system').getroot()
    shell=ET.parse(shellbase/'desktop.system').getroot()
    system=ET.Element('system')
    names={'vault','messages_app','wallet_app','scan_worker','clock','entropy_rng','blk_driver','blk_virt','simplex_agent','timer_driver','ethernet_driver','net_virt_tx','net_virt_rx','dhcp_client','net_copier','gpu_driver','gpu_virt','gpu_client','input_driver','photo_reader','transcript_worker','photo_worker','timer_poller','wallet_scan_1','wallet_scan_2','wallet_scan_3'}
    for pd in source.findall('protection_domain'):
        if pd.get('name') in names:
            q=copy.deepcopy(pd);name=q.get('name')
            priorities={'simplex_agent':107,'messages_app':106,'transcript_worker':104,'photo_reader':104,'photo_worker':104,'vault':110,'clock':120,'entropy_rng':121}
            if name in priorities:q.set('priority',str(priorities[name]))
            if name in {'simplex_agent','messages_app'}:
                q.attrib.pop('passive',None);q.set('budget','10000' if name=='simplex_agent' else '2500');q.set('period','10000')
            system.append(q)
    vault=system.find("protection_domain[@name='vault']")
    for m in vault.findall('map'):
        if m.get('setvar_vaddr')=='device_lock_transfer':vault.remove(m)
    # Use the desktop GPU mappings (phone-only readouts are not desktop authority).
    gpu=system.find("protection_domain[@name='gpu_client']");system.remove(gpu)
    system.append(copy.deepcopy(shell.find("protection_domain[@name='gpu_client']")))
    def pd(name):return system.find(f"protection_domain[@name='{name}']")
    def mr(name,size,**kw):ET.SubElement(system,'memory_region',name=name,size=hex(size),**kw)
    def mapping(p,name,addr,perms,symbol):ET.SubElement(p,'map',mr=name,vaddr=hex(addr),perms=perms,cached='true',**({'setvar_vaddr':symbol} if symbol else {}))
    def channel(a,x,b,y,pp=False,notify=True):
        c=ET.SubElement(system,'channel');ea=ET.SubElement(c,'end',pd=a,id=str(x));eb=ET.SubElement(c,'end',pd=b,id=str(y))
        if pp:ea.set('pp','true')
        if not notify:ea.set('notify','false');eb.set('notify','false')
        return ea,eb
    for c in source.findall('channel'):
        ends={e.get('pd') for e in c}
        if ends<=names and not ('gpu_client'in ends and 'input_service'in ends):system.append(copy.deepcopy(c))
    manager=ET.SubElement(system,'protection_domain',name='desktop_manager',priority='125',budget='8000',period='10000',stack_size='0x20000')
    ET.SubElement(manager,'program_image',path='manager.elf')
    for name,addr,perms,symbol in [('slint_frame',0x62000000,'rw','output_frame'),('ui_focus',0x63000000,'rw','focus_page'),('chat_frame',0x60000000,'r','surface_a'),('wallet_frame',0x61000000,'r','surface_b'),('chat_focus',0x66000000,'rw','input_a'),('wallet_focus',0x66002000,'rw','input_b'),('input_handoff',0x67000000,'rw','input_handoff'),('shell_surface',0x69000000,'r','shell_surface'),('shell_state',0x6a000000,'rw','shell_state'),('shell_input',0x6a001000,'rw','shell_input'),('ui_pointer',0x6a002000,'rw','ui_pointer')]:mapping(manager,name,addr,perms,symbol)
    ds=copy.deepcopy(shell.find("protection_domain[@name='desktop_shell']"));system.append(ds)
    if a.browser:ds.set('priority','124')
    for a1,x,b1,y,pp in [('desktop_shell',0,'desktop_manager',61,True),('desktop_shell',1,'desktop_manager',20,False),('desktop_manager',21,'desktop_shell',3,False),('desktop_manager',22,'desktop_shell',2,False),('desktop_manager',2,'gpu_client',2,False),('input_driver',2,'desktop_manager',6,False),('clock',1,'desktop_shell',4,False)]:channel(a1,x,b1,y,pp)
    ui_source=source.find("protection_domain[@name='slint_ui']")
    for prefix,binary in [('chat','chat_ui.elf'),('wallet','wallet_ui.elf')]:
        ui=copy.deepcopy(ui_source);ui.set('name',prefix+'_ui');ui.find('program_image').set('path',binary)
        if prefix=='wallet':ui.set('priority','97')
        for m in ui.findall('map'):
            name=m.get('mr')
            if name=='device_lock_transfer' or (prefix=='wallet' and name in {'photo_mailbox','photo_read_mailbox','transcript_mailbox','live_receive_mailbox','navigation_mailbox','snapshot_mailbox'}):ui.remove(m);continue
            if name=='clock_view':continue
            if prefix=='chat' and name in {'messages_transfer','photo_mailbox','photo_read_mailbox','transcript_mailbox','live_receive_mailbox','navigation_mailbox','snapshot_mailbox'}:continue
            if prefix=='wallet' and name=='wallet_transfer':continue
            m.set('mr',prefix+'_'+name)
            if name=='slint_frame':m.set('mr',prefix+'_frame')
            if name=='ui_focus':m.set('mr',prefix+'_focus')
        mapping(ui,prefix+'_observation',0x72000000,'rw','desktop_test_observation')
        system.append(ui)
        channel(prefix+'_ui',1,'desktop_manager',24 if prefix=='chat' else 25)
        ea,_=channel(prefix+'_ui',8,'timer_driver',7 if prefix=='chat' else 8,True);ea.set('setvar_id','slint_timer_channel')
    # Chat-only workers and wallet-only backend authority are separate.
    for c in source.findall('channel'):
        ends=list(c);uiend=next((e for e in ends if e.get('pd')=='slint_ui'),None)
        if uiend is None:continue
        local=int(uiend.get('id'))
        if local in {5,9,10,11,12,13,14}:
            d=copy.deepcopy(c);next(e for e in d if e.get('pd')=='slint_ui').set('pd','chat_ui');system.append(d)
        if local==6:
            d=copy.deepcopy(c);next(e for e in d if e.get('pd')=='slint_ui').set('pd','wallet_ui');system.append(d)
    deny=ET.SubElement(system,'protection_domain',name='denied_services',priority='126',passive='true');ET.SubElement(deny,'program_image',path='environment.elf')
    remote=0
    for u,locals in [('chat_ui',(2,3,4,6,7)),('wallet_ui',(2,3,4,5,7))]:
        for local in locals:channel(u,local,'denied_services',remote,True,False);remote+=1
    # Source contains one phone network page split into bounded protocol slots.
    # Each frontend's unused TCP placeholder is private and has no network cap.
    used={m.get('mr') for m in system.iter('map')}
    originals={m.get('name'):m for m in source.findall('memory_region')}
    originals.update({m.get('name'):m for m in shell.findall('memory_region') if m.get('name') not in originals})
    for name in sorted(used):
        if name in {'chat_observation','wallet_observation'}:mr(name,8192,phys_addr='0x5fbb0000' if name.startswith('chat') else '0x5fbb2000')
        elif name in {'chat_frame','wallet_frame'}:mr(name,0x400000,page_size='0x200000')
        elif name in {'chat_focus','wallet_focus'}:mr(name,4096)
        elif name in originals:
            m=copy.deepcopy(originals[name]);
            if a.browser and name=='shell_state':m.set('phys_addr','0x5fbb4000')
            if name=='slint_frame':m.set('size','0x2000000' if a.desktop_resize else '0x1000000')
            if name=='shell_surface' and a.desktop_resize:m.set('size','0x2000000')
            system.append(m)
        else:
            base=name.split('_',1)[1]
            old=originals.get(base)
            if old is None:raise ValueError('unknown region '+name)
            m=copy.deepcopy(old);m.set('name',name);m.attrib.pop('phys_addr',None);system.append(m)
    # Browser frontend attach validates/maps this region immediately.
    if a.desktop_resize:mr('desktop_display_mode',4096,phys_addr='0x5fb92000')
    if a.browser:
        if a.ladybird:desktop_ladybird.attach(system,manager,channel,mapping,mr,resize=a.desktop_resize,storage=a.ladybird_storage,workers=a.ladybird_workers)
        else:desktop_browser.attach(system,manager,inputs,channel,mapping,mr)
    if a.maps:desktop_maps.attach(system,manager,mapping,mr,channel,storage=a.map_storage,private=a.map_private)
    if a.map_files:
        import importlib.util
        spec=importlib.util.spec_from_file_location('files_picker_build',ROOT/'experiments/files-picker/build.py');picker=importlib.util.module_from_spec(spec);spec.loader.exec_module(picker)
        picker.attach(system,mapping,mr,channel)
    if a.virgl:
        gpu_irq=copy.deepcopy(pd('gpu_driver').find('irq'));gpu_irq.set('id','1')
        for name in ('gpu_client','gpu_driver','gpu_virt'):system.remove(pd(name))
        for c in list(system.findall('channel')):
            if any(e.get('pd') in {'gpu_client','gpu_driver','gpu_virt'} for e in c):system.remove(c)
        render=ET.SubElement(system,'protection_domain',name='desktop_gpu',priority='126',budget='2000',period='10000',stack_size='0x20000')
        ET.SubElement(render,'program_image',path='desktop_gpu.elf')
        render.append(gpu_irq)
        for name,addr,symbol in [('shell_surface',0x70000000,'shell_surface'),('shell_state',0x72000000,'shell_state'),('ui_pointer',0x72001000,'ui_pointer'),('chat_frame',0x74000000,'surface_a'),('wallet_frame',0x75000000,'surface_b'),('browser_frame',0x76000000,'surface_c')]:mapping(render,name,addr,'r',symbol)
        if a.maps:mapping(render,'map_frame',0x77000000,'r','surface_d')
        if a.map_files:
            mapping(render,'files_frame',0x7d000000,'r','files_frame');mapping(render,'files_state',0x7d400000,'r','files_state')
        ET.SubElement(render,'map',mr='virtio_regs',vaddr='0x40000000',perms='rw',cached='false',setvar_vaddr='mmio')
        mr('desktop_gpu_dma',0x9600000 if a.maps else 0x9000000 if a.desktop_resize else 0x6000000,page_size='0x200000')
        ET.SubElement(render,'map',mr='desktop_gpu_dma',vaddr='0x60000000',perms='rw',cached='false',setvar_vaddr='dma')
        ET.SubElement(render,'setvar',symbol='dma_paddr',region_paddr='desktop_gpu_dma')
        mr('shell_decorations',app_count*0x400000,page_size='0x200000')
        mapping(pd('desktop_shell'),'shell_decorations',0x76000000,'rw','shell_decorations')
        mapping(render,'shell_decorations',0x7a000000,'r','shell_decorations')
        system.find("memory_region[@name='shell_heap']").set('size','0x8000000' if a.desktop_resize else '0x4000000')
        if a.desktop_resize:
            pd('desktop_shell').find("map[@mr='shell_heap']").set('vaddr','0x80000000')
        mr('gpu_observation',0x1000,phys_addr='0x5fba0000')
        mapping(render,'gpu_observation',0x7b000000,'rw','gpu_observation')
        if a.gpu_verify:
            frame=system.find("memory_region[@name='slint_frame']");frame.set('phys_addr','0x5d000000')
            mapping(render,'slint_frame',0x78000000,'rw','output_frame')
        channel('desktop_manager',2,'desktop_gpu',0)
        channel('desktop_gpu',2,'timer_driver',12,True)
        used={m.get('mr') for m in system.iter('map')}
        for r in list(system.findall('memory_region')):
            if r.get('name') not in used:system.remove(r)
        run(*flags,'-mstrict-align',*(['-DDESKTOP_DYNAMIC'] if a.desktop_resize else []),*(['-DDESKTOP_TRIO_LOCK'] if a.wrapped_session else []),f'-DDESKTOP_APP_COUNT={app_count}','-DDESKTOP_SCALE=2u','-DSLINT_FRAME_WIDTH=2560u','-DSLINT_FRAME_HEIGHT=1600u','-DSLINT_FRAME_REGION_BYTES=0x1000000u',*(['-DDESKTOP_GPU_VERIFY'] if a.gpu_verify else []),'-c',ROOT/'experiments/desktop-gpu/renderer.c','-o',out/'desktop_gpu.o')
        run('ld.lld','-L',board/'lib',out/'desktop_gpu.o','-lmicrokit','-T','microkit.ld','-o',out/'desktop_gpu.elf')
    if a.desktop_resize:
        from desktop_resize_agent_build import attach,compile_agent
        attach(system);compile_agent(inputs,out)
        manager.find("map[@mr='slint_frame']").set('vaddr','0x7c000000')
        manager.find("map[@mr='shell_surface']").set('vaddr','0x70000000')
        mapping(manager,'display_request',0x6b001000,'r','desktop_display_request')
        resize_domains=[('desktop_manager',0x6b000000,'rw'),('desktop_shell',0x77000000,'r'),('desktop_gpu',0x7b001000,'r'),('chat_ui',0x73000000,'r'),('wallet_ui',0x73000000,'r')]
        # Ladybird's attach hook already maps its display-mode handoff.
        if not a.ladybird:resize_domains.append(('native_browser',0x73000000,'r'))
        for name,addr,perms in resize_domains:
            mapping(pd(name),'desktop_display_mode',addr,perms,'desktop_display_mode')
        if a.maps:mapping(pd('offline_map'),'desktop_display_mode',0x73000000,'r','desktop_display_mode')
        mapping(pd('desktop_gpu'),'display_ack',0x7b002000,'rw','display_ack')
    # Retain the original 4-core wallet worker affinities; normal service PDs on CPU0.
    if a.wrapped_session:
        import session as desktop_session
        provenance=json.loads((a.composer.resolve().parents[2]/'provenance.json').read_text())
        session_names=desktop_session.names(a.maps,a.map_files,ladybird=a.ladybird,
                                            ladybird_workers=a.ladybird_workers)
        base_names=list(desktop_session.names(a.maps,a.map_files))
        if a.ladybird:
            base_names=[('ladybird_web' if name=='native_browser' else name) for name in base_names]
            browser_index=base_names.index('browser_https')
            base_names.insert(browser_index+1,'image_decoder')
            if a.ladybird_workers:
                from worker_slots import WORKER_DOMAINS
                base_names[browser_index+2:browser_index+2] = WORKER_DOMAINS
        assert provenance.get('desktop_session') and provenance['service_names']==base_names==list(session_names),'wrong managed composer catalog'
        assert hashlib.sha256(a.composer.read_bytes()).hexdigest()==provenance['composer_sha256']
        desktop_session.attach(system,out,mapping,channel,mr,maps=a.maps,ladybird=a.ladybird,
                               ladybird_workers=a.ladybird_workers)
        run(*flags,'-I',out,'-DDESKTOP_DYNAMIC','-DDESKTOP_VIRGL','-DDESKTOP_TRIO_LOCK',f'-DLOCK_IDLE_MS={a.lock_idle_ms}',
            *(['-DTRIO_STARTUP_TRACE'] if a.gpu_verify else []),
            f'-DDESKTOP_APP_COUNT={app_count}','-DDESKTOP_SCALE=2u','-DSLINT_FRAME_WIDTH=2560u','-DSLINT_FRAME_HEIGHT=1600u','-DSLINT_FRAME_REGION_BYTES=0x1000000u',
            '-c',ROOT/'experiments/desktop-apps/manager.c','-o',out/'manager.o')
        run('ld.lld','-L',board/'lib',out/'manager.o','-lmicrokit','-T','microkit.ld','-o',out/'manager.elf')
        run(*flags,*(['-DMAPS_SESSION_PROBE'] if a.maps else []),'-c',ROOT/'experiments/desktop-apps/lock_probe.c','-o',out/'lock_probe.o')
        run('ld.lld','-L',board/'lib',out/'lock_probe.o','-lmicrokit','-T','microkit.ld','-o',out/'lock_probe.elf')
    ET.indent(system);ET.ElementTree(system).write(out/'desktop-apps.system',encoding='utf-8',xml_declaration=True)
    from desktop_apps_manifest import validate
    validate(out/'desktop-apps.system',out,browser=a.browser,ladybird=a.ladybird,
             browser_storage=a.ladybird_storage,ladybird_workers=a.ladybird_workers)
    if a.maps:desktop_maps.validate(system)
    if a.map_files:picker.validate(system)
    if a.browser:
        from runtime_manifest import inventory
        (out/'runtime.json').write_text(json.dumps(
            inventory(out/'desktop-apps.system',maps=a.maps,locked=a.wrapped_session),indent=2)+'\n')
    subprocess.run([str(a.composer.resolve()),str(out/'desktop-apps.system'),'--board',BOARD,'--config',CONFIG,'--search-path',str(out),'-o',str(out/'loader.img'),'-r',str(out/'report.txt')],cwd=ROOT,env=dict(env,MICROKIT_SDK=str(composer_sdk)),check=True)
    sha=lambda x:hashlib.sha256(x.read_bytes()).hexdigest()
    sources=[Path(__file__),*[x for x in (ROOT/'experiments/desktop-apps').glob('*') if x.suffix in {'.c','.h','.rs','.py'}],ROOT/'experiments/slint-notes/ui/desktop_chat.slint',ROOT/'experiments/slint-notes/ui/full_suite.slint',ROOT/'experiments/desktop-shell/compositor.c',ROOT/'experiments/desktop-shell/shell.rs']
    sources += [ROOT/'experiments/slint-notes/Cargo.toml',ROOT/'experiments/slint-notes/build.rs',ROOT/'experiments/slint-notes/ui/desktop_shell.slint',ROOT/'experiments/hvf-smp/accelerated.system',*list((ROOT/'experiments/slint-notes/src').glob('*.rs')),ROOT/'tests/desktop_apps_manifest.py',ROOT/'rust/walletcore-core/examples/disposable_wallet.rs']
    sources += [*list((ROOT/'rust/walletcore-core/src').glob('*.rs')),ROOT/'rust/src/wallet_scan_pool.rs',ROOT/'rust/src/wallet_app.rs',ROOT/'rust/vendor/monero-oxide/wallet/src/scan.rs',ROOT/'rust/vendor/monero-oxide/wallet/src/output.rs',ROOT/'rust/vendor/monero-oxide/wallet/src/decoys.rs']
    sources += [ROOT/'experiments/desktop-shell/protocol.h',ROOT/'experiments/slint-notes/assets/icons/browser.svg',ROOT/'tests/desktop_browser_input.py',ROOT/'tests/desktop_apps_input.py',ROOT/'tests/desktop_apps_run.py',ROOT/'tests/desktop_dock_geometry.py',ROOT/'tests/desktop_display_config.py',ROOT/'tests/desktop_display_config_test.py']
    sources += [ROOT/'experiments/desktop-gpu/renderer.c',ROOT/'experiments/desktop-gpu/transport.h',ROOT/'experiments/desktop-gpu/pacing.h',ROOT/'tests/desktop_gpu_pacing_test.c',ROOT/'tests/desktop_gpu_capture.py',ROOT/'tests/desktop_gpu_navigation.py',ROOT/'tests/desktop_gpu_motion.py',ROOT/'tests/desktop_gpu_stall_trace.py',ROOT/'tests/desktop_gpu_stall_trace_test.py',ROOT/'tests/desktop_gpu_transport_test.c',ROOT/'tests/desktop_resize_agent_build.py',ROOT/'tests/desktop_resize_input.py',ROOT/'tests/desktop_resize_test.c',ROOT/'tests/desktop_resize_frame_test.rs',ROOT/'experiments/desktop-gpu/display_protocol.h',ROOT/'experiments/desktop-gpu/display_agent.c']
    sources += [ROOT/'tests'/name for name in ('desktop_boot_ready.py','desktop_boot_ready_test.py','desktop_boot_stress.py','desktop_boot_stress_test.py','utm_vault_key_storage.py')]
    sources += [ROOT/name for name in ('experiments/desktop-gpu/damage.h','experiments/desktop-gpu/composition.h','experiments/desktop-shell/decor_cache.rs','tests/desktop_gpu_damage_test.c','tests/desktop_decor_cache_test.rs','tests/desktop_damage_input.py','tests/desktop_damage_load.py')]
    sources += [ROOT/'dev',ROOT/'tools/desktop.py',ROOT/'platforms/utm-desktop.json',ROOT/'tests/desktop_runtime_manifest_test.py',ROOT/'tests/desktop_command_test.py',ROOT/'tests/net/tests/desktop_tcp_isolation_test.c']
    if a.browser:
        sources += [p for p in (ROOT/'experiments/netsurf-native').rglob('*') if p.is_file() and '__pycache__' not in str(p)]
        sources += [ROOT/'tests/net/dhcp_client.c',ROOT/'tests/net/haskell_tcp_service.c',ROOT/'tests/net/include/haskell_tcp_protocol.h',ROOT/'tests/net/include/desktop_tcp_wire.h',ROOT/'tests/net/include/dhcp_client.h',ROOT/'tests/net/include/dns_slot_state.h',ROOT/'experiments/guest-https/src/lib.rs',ROOT/'experiments/guest-https/Cargo.toml']
    if a.ladybird:
        sources += [p for p in (ROOT/'experiments/ladybird-native-sites').rglob('*') if p.is_file() and '__pycache__' not in str(p)]
        sources += [ROOT/'experiments/ladybird-native-window/ticker.c']
        if not a.ladybird_storage and ladybird_stage != (ROOT/'build/ladybird-native-sites').resolve():
            sources += [ladybird_stage/'build.json']
            sources += [p for p in (ROOT/'experiments/ladybird-native-fragments').rglob('*') if p.is_file() and '__pycache__' not in str(p)]
        sources += [ROOT/'experiments/desktop-apps/ladybird.py',ROOT/'experiments/desktop-apps/runtime_manifest.py',ROOT/'tests/ladybird_desktop_input_bridge_test.c',ROOT/'tests/ladybird_desktop_surface_bridge_test.c']
    if a.ladybird_workers:
        sources += [ROOT/'experiments/desktop-apps/session.py',ROOT/'experiments/desktop-integrated/build_composer.py',ROOT/'tests/desktop_runtime_manifest_test.py']
        sources.append(ROOT/'experiments/ladybird-native-sites/worker_slots.py')
        sources += [ladybird_stage/name for name in ('worker-agent-image-candidate.json','https-worker-multiclient-candidate.json')]
        if not a.ladybird_storage:
            sources += [ladybird_stage/name for name in (
                'worker-agent-browser-candidate.json','worker-agent-two-domain-probe.json','worker-agent-runtime-probe.json')]
    if a.ladybird_storage:
        sources += [p for p in (ROOT/'experiments/ladybird-native-network-next').rglob('*') if p.is_file() and '__pycache__' not in str(p)]
        sources += [ROOT/'experiments/ladybird-native-sites/storage_profile.py',ROOT/'experiments/ladybird-native-sites/cookie_profile.py']
        sources += [ROOT/'experiments/ladybird-native-network-next/storage_desktop_link.py',ROOT/'tests/desktop_ladybird_storage_test.py',ROOT/'tests/desktop_ladybird_storage_input.py',ROOT/'tests/desktop_ladybird_storage_input_test.py',ROOT/'tests/desktop_trio_unlock_wait_test.py',ROOT/'tests/desktop_runtime_manifest_test.py',ROOT/'rust/src/browser_storage_record.rs',ROOT/'rust/src/browser_layout_activation.rs',ROOT/'rust/src/vault_layout.rs',ROOT/'rust/src/vault_file.rs',ROOT/'rust/src/vault_disk.rs',ROOT/'rust/src/vault_protocol.rs']
        storage_build=storage_stage/'browser-storage-build.json'
        if not storage_build.is_file():
            raise FileNotFoundError(f'Ladybird storage provenance missing: {storage_build}')
        sources += [storage_build]
        if a.ladybird_workers:
            sources += [storage_stage/'worker-agent-desktop-storage-candidate.json']
    manifest={'system_sha256':sha(out/'desktop-apps.system'),'runtime_sha256':sha(out/'runtime.json') if a.browser else None,'desktop_resize':a.desktop_resize,'resize_bounds':[[1600,1200],[3840,2160]] if a.desktop_resize else None,'virgl':a.virgl,'gpu_verify':a.gpu_verify,'browser':a.browser,'ladybird':a.ladybird,'ladybird_storage':a.ladybird_storage,'ladybird_workers':a.ladybird_workers,'maps':a.maps,'apps':['SimpleX','NexaWal']+(['Ladybird' if a.ladybird else 'NetSurf'] if a.browser else [])+(['Maps'] if a.maps else []),'scale':2,'resolution':[2560,1600],'vcpus':4,'saved_data_used':False,'development_storage_key':not a.ladybird_storage,'static_services':True,'sources':{str(x.relative_to(ROOT)):sha(x) for x in sources if x.is_file()},'artifacts':{x.name:sha(x) for x in out.glob('*.elf')},'loader_sha256':sha(out/'loader.img')}
    if a.ladybird_storage:
        storage_manifest=json.loads(storage_build.read_text())
        manifest['ladybird_storage_candidate']={
            'profile':storage_manifest.get('profile'),
            'runtime_verified':storage_manifest.get('runtime_verified',False),
            'saved_data_used':storage_manifest.get('saved_data_used',False),
            'regular_vm_touched':storage_manifest.get('regular_vm_touched',False),
            'pixel_wifi_touched':storage_manifest.get('pixel_wifi_touched',False),
            'artifacts':storage_manifest.get('artifacts',{}),
        }
    elif a.ladybird:
        ladybird_build=json.loads((ladybird_stage/'build.json').read_text())
        manifest['ladybird_cookie_profile_candidate']=ladybird_build.get('cookie_profile')
    platform = composer_config.parents[2] / 'platform_gen.json'
    physical_memory = json.loads(platform.read_text())['memory']
    manifest['guest_memory_mib'] = sum(region['end'] - region['start'] for region in physical_memory) // (1024 * 1024)
    manifest['composer_sdk']={'path':str(composer_sdk),'root_cnode_size_bits':int(composer_kernel['ROOT_CNODE_SIZE_BITS']),'config_sha256':sha(composer_config),'initializer_sha256':sha(composer_initialiser)}
    if a.maps:
        manifest['map_storage']=a.map_storage
        manifest['map_region']=map_pin
        if a.map_storage:
            manifest['map_large_import']=a.map_large_import;manifest['map_files_fixture']=a.map_files_fixture;manifest['map_files']=a.map_files;manifest['map_import']=a.map_import;manifest['map_private']=a.map_private;manifest['map_pack_sha256']=sha(out/'maps.img')
            manifest['sources']['tests/map_storage_fixture.py']=sha(ROOT/'tests/map_storage_fixture.py')
        manifest['composer_sha256']=sha(a.composer.resolve())
        extra=[x for x in (ROOT/'experiments/comaps-native').rglob('*') if x.is_file() and '__pycache__' not in str(x)]
        extra += [ROOT/'experiments/slint-notes/assets/icons/maps.svg',ROOT/'tests/desktop_maps_input.py',ROOT/'tests/desktop_unified_maps_files.py',ROOT/'tests/desktop_maps_contract_test.py',ROOT/'tests/comaps_raster_test.c',ROOT/'tests/comaps_labels_test.c']
        extra += [ROOT/'tests/comaps_details_utm.py',ROOT/'tests/comaps_interaction_test.c']
        extra += [ROOT/'tests/comaps_search_utm.py',ROOT/'tests/comaps_search_test.c',ROOT/'tests/comaps_catalogue_test.c',ROOT/'tests/comaps_region_search_host.py',ROOT/'tests/comaps_regions_utm.py',ROOT/'tests/comaps_io_utm.py',ROOT/'tests/comaps_loading_input.py',ROOT/'tests/comaps_spatial_host.py',ROOT/'tests/comaps_spatial_test.c']
        manifest['sources'].update({str(x.relative_to(ROOT)):sha(x) for x in extra})
    manifest.update(wrapped_session=a.wrapped_session,lock_idle_ms=a.lock_idle_ms if a.wrapped_session else None,wallet_event_pump=a.wrapped_session)
    if a.wrapped_session:
        manifest['development_storage_key']=False
        if a.maps:manifest['sources'].update({str(x.relative_to(ROOT)):sha(x) for x in [ROOT/'tests/maps_session_utm.py',ROOT/'tests/maps_session_contract_test.py',ROOT/'rust/src/vault_crypto.rs']})
        extra=[ROOT/'experiments/desktop-gpu/lock.h',ROOT/'experiments/desktop-lock/auth.rs',ROOT/'experiments/slint-notes/ui/lifecycle_lock.slint',ROOT/'experiments/desktop-simplex/session.h',ROOT/'experiments/desktop-simplex/composer_patch.py',ROOT/'experiments/desktop-integrated/build_composer.py',ROOT/'tests/desktop_trio_lock_input.py',ROOT/'tests/desktop_simplex_session_test.c',ROOT/'tests/desktop_simplex_stub/session_layout.h',ROOT/'tests/net/tests/desktop_network_lock_test.c']
        extra += [ROOT/'rust/src'/name for name in ('device_lock.rs','vault_disk.rs','vault_lifecycle.rs','vault_key_prototype.rs','wrapped_vault_bootstrap.rs','entropy_rng.rs','vault_protocol.rs','wallet_rpc_pump.rs')]
        extra += [ROOT/'experiments/ghc-microkit/build_wallet_scan_workers.sh']
        extra += [ROOT/'rust/Cargo.toml']
        manifest['sources'].update({str(x.relative_to(ROOT)):sha(x) for x in extra})
        manifest['session_layout_sha256']=sha(out/'session_layout.h')
        manifest['composer_sha256']=sha(a.composer.resolve())
    if a.map_import:
        manifest['sources'].update({str(x.relative_to(ROOT)):sha(x) for x in [ROOT/'tests/maps_import_utm.py',ROOT/'tests/maps_import_test.c',ROOT/'tests/maps_import_format_test.py']})
    if a.map_private:
        manifest['maps_private_scope']=('OS unlock; vault-derived Maps-only key; two authenticated ciphertext banks; scrubbed managed renderer and reset disk service on full lock' if a.wrapped_session else 'separate app-scoped passphrase; random wrapped key; two authenticated ciphertext banks; locks on hide and 60s idle; not full-session key eviction')
        manifest['sources'].update({str(x.relative_to(ROOT)):sha(x) for x in [ROOT/'rust/src/record_crypto.rs',ROOT/'rust/src/vault_key_prototype.rs',ROOT/'rust/src/entropy_rng.rs',ROOT/'tests/comaps_private_utm.py',ROOT/'tests/comaps_private_contract_test.py']})
    if a.map_files:manifest['sources'].update({str(x.relative_to(ROOT)):sha(x) for x in list((ROOT/'experiments/files-picker').glob('*'))+[ROOT/'tests/maps_files_test.py',ROOT/'tests/maps_files_contract_test.py',ROOT/'tests/maps_files_store_test.c',ROOT/'tests/maps_files_utm.py',ROOT/'rust/src/vault_protocol.rs'] if x.is_file()})
    if a.map_large_import:manifest['sources'].update({str(x.relative_to(ROOT)):sha(x) for x in [ROOT/'rust/src'/n for n in ('lib.rs','files_catalogue.rs','vault_files.rs','files_read_cache.rs','vault_photo_access.rs')]+[ROOT/'tests'/n for n in ('maps_large_utm.py','maps_large_test.py','maps_large_store_test.c')]})
    (out/'build.json').write_text(json.dumps(manifest,indent=2)+'\n')

if __name__=='__main__':main()
