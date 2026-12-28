"""Static checks for the disposable desktop app wiring; not a security proof."""
import json
from pathlib import Path
import struct, subprocess, sys
import xml.etree.ElementTree as ET

def validate(path, directory, browser=False, ladybird=False, browser_storage=False,
             ladybird_workers=False):
    system=ET.parse(path).getroot();directory=Path(directory)
    domains={p.get('name'):p for p in system.iter('protection_domain')}
    edges={}
    for channel in system.findall('channel'):
        a,b=list(channel)
        for source,peer in ((a,b),(b,a)):
            key=(source.get('pd'),int(source.get('id')))
            assert key not in edges,('duplicate channel',key)
            edges[key]=(peer.get('pd'),int(peer.get('id')))
    def maps(name):return {m.get('mr') for m in domains[name].findall('map')}
    assert edges['chat_ui',6][0]=='denied_services'
    assert edges['chat_ui',5][0]=='messages_app'
    assert edges['wallet_ui',5][0]=='denied_services'
    assert edges['wallet_ui',6][0]=='wallet_app'
    resize='display_agent' in domains
    assert maps('chat_ui') & maps('wallet_ui') == {'clock_view'} | ({'desktop_display_mode'} if resize else set())
    if 'desktop_gpu' in domains:
        assert not {'gpu_client','gpu_driver','gpu_virt'} & domains.keys()
        assert edges['desktop_manager',2]==('desktop_gpu',0)
        assert edges['desktop_gpu',2]==('timer_driver',12)
        assert domains['desktop_gpu'].find("irq[@id='1']").get('irq')=='79'
        assert sum(irq.get('irq')=='79' for irq in system.iter('irq'))==1
        for app in ('chat_ui','wallet_ui','ladybird_web' if ladybird else 'native_browser'):
            assert not {'desktop_gpu_dma','virtio_regs','shell_decorations','gpu_observation'} & maps(app)
        for m in domains['desktop_gpu'].findall('map'):
            if m.get('mr') in {'chat_frame','wallet_frame','browser_frame','shell_surface','shell_state','ui_pointer','shell_decorations'}:
                assert m.get('perms')=='r'
    if resize:
        assert maps('display_agent') == {'desktop_pci_ecam','desktop_serial_bar','desktop_serial_dma','display_request','display_ack'}
        assert edges['display_agent',0]==('desktop_manager',31)
        assert edges['display_agent',1][0]=='timer_driver'
        for name in ('desktop_shell','desktop_gpu','chat_ui','wallet_ui','ladybird_web' if ladybird else 'native_browser'):
            assert domains[name].find("map[@mr='desktop_display_mode']").get('perms')=='r'
        assert domains['desktop_manager'].find("map[@mr='desktop_display_mode']").get('perms')=='rw'
        assert domains['desktop_manager'].find("map[@mr='display_request']").get('perms')=='r'
        assert domains['display_agent'].find("map[@mr='display_ack']").get('perms')=='r'
        assert domains['desktop_gpu'].find("map[@mr='display_ack']").get('perms')=='rw'
    for name in ('chat','wallet'):

        for suffix in ('frame','focus','slint_heap','observation'):
            assert name+'_'+suffix in maps(name+'_ui')
        assert edges[name+'_ui',1][0]=='desktop_manager'
        assert edges[name+'_ui',8][0]=='timer_driver'
    assert 'passive' not in domains['simplex_agent'].attrib
    assert 'passive' not in domains['messages_app'].attrib
    workers=[domains['wallet_scan_'+str(i)].get('cpu') for i in (1,2,3)]
    assert workers==['1','2','3'],workers
    mapped={m.get('mr'):int(m.get('vaddr').replace('_',''),0) for m in domains['vault'].findall('map')}
    config=(directory/'blk-client-public-config.data').read_bytes()
    assert len(config)==80 and config[:5]==b'sDDF\x02'
    for offset,suffix in ((8,'storage_info'),(24,'request'),(40,'response'),(64,'data')):
        assert struct.unpack_from('<Q',config,offset)[0]==mapped['blk_client_vault_'+suffix]
    symbols=subprocess.check_output(['/opt/homebrew/opt/llvm/bin/llvm-nm',directory/'dhcp_client.elf'],text=True)
    locked='lock_auth' in domains
    if locked:
        assert 'haskell_simplex_network_active' in symbols and 'haskell_simplex_network_transition' in symbols
        assert edges['desktop_manager',17]==('dhcp_client',7)
        assert edges['lock_auth',0]==('desktop_manager',60)
        assert edges['desktop_manager',13]==('vault',12)
        assert edges['lock_auth',4]==('vault',10)
        assert 'device_lock_transfer' not in maps('desktop_manager')
    else:
        assert 'haskell_simplex_network_active' not in symbols,'unlocked fixture accidentally contains the initially-locked network gate'
        assert 'haskell_simplex_network_transition' not in symbols
    if browser:
        frontend='ladybird_web' if ladybird else 'native_browser'
        expected=({'browser_frame','browser_heap','browser_gc_pool','browser_vm_stack','browser_input','browser_request','browser_response','ladybird_frame','image_decode_slot'} if ladybird else {'browser_frame','browser_heap','browser_input','browser_request','browser_response'})
        if ladybird:
            expected.add('https_upload')
            assert int(system.find("memory_region[@name='https_upload']").get('size'),0)==16384
            for owner,access in ((frontend,'rw'),('browser_https','r')):
                upload=domains[owner].find("map[@mr='https_upload']")
                assert upload.get('perms')==access and upload.get('setvar_vaddr')=='https_upload'
            if locked:
                assert 'https_upload' in maps('desktop_manager')
        if browser_storage:
            expected.add('browser_transfer')
            assert locked, 'encrypted browser storage requires the wrapped lock profile'
        if ladybird_workers:
            expected.add('worker_agent_page')
        assert maps(frontend) == expected | ({'desktop_display_mode'} if resize else set())
        assert maps('browser_https') & maps('wallet_app') == set()
        assert maps('browser_https') & maps('simplex_agent') == set()
        assert edges['browser_https',1]==('dhcp_client',8)
        assert edges[frontend,0]==('desktop_manager',27)
        assert edges[frontend,1]==('desktop_manager',26)
        if ladybird:
            assert maps('image_decoder') == {'image_decode_slot'}
            assert domains['image_decoder'].find('program_image').get('path') == 'image_decoder.elf'
            assert edges[frontend,7] == ('image_decoder',0)
            assert edges['image_decoder',0] == (frontend,7)
            assert domains[frontend].find("map[@mr='image_decode_slot']").get('perms') == 'rw'
            assert domains['image_decoder'].find("map[@mr='image_decode_slot']").get('perms') == 'rw'
            assert edges[frontend,2]==('browser_tick',0)
            tick=domains['browser_tick']
            assert tick.get('priority') in ('96','110') and tick.get('budget')=='100' and tick.get('period')=='10000'
            assert tick.find('program_image').get('path')=='ticker.elf' and tick.findall('map')==[]
            assert edges['browser_tick',0]==(frontend,2)
            assert edges['browser_tick',1]==('timer_driver',9)
            timer=next(c for c in system.findall('channel')
                       if c.find("end[@pd='browser_tick'][@id='1']") is not None)
            assert timer.find("end[@pd='browser_tick']").get('pp')=='true'
            assert timer.find("end[@pd='browser_tick']").get('notify')=='false'
            assert timer.find("end[@pd='timer_driver']").get('notify')=='true'
            assert edges[frontend,3]==('browser_https',0)
            assert maps(frontend) & maps('desktop_manager') >= {'browser_frame','browser_input'}
            if ladybird_workers:
                assert 'browser_worker' in domains
                assert maps('browser_worker') == {
                    'worker_agent_page','worker_heap','worker_gc_pool','worker_vm_stack',
                    'worker_https_request','worker_https_response','worker_https_upload'}
                assert edges[frontend,8] == ('browser_worker',0)
                assert edges[frontend,9] == ('browser_worker',1)
                assert edges['browser_worker',6] == ('browser_https',6)
                assert edges['browser_worker',7] == ('timer_driver',15)
                assert maps('browser_worker') & {'browser_frame','browser_heap','browser_gc_pool',
                    'browser_vm_stack','browser_transfer','wallet_frame','chat_frame'} == set()
                assert maps('browser_https') >= {
                    'worker_https_request','worker_https_response','worker_https_upload','worker_tcp_io'}
                assert 'worker_tcp_io' in maps('dhcp_client')
                assert 'browser_worker_tcp_page' in symbols
                assert edges['browser_https',7] == ('dhcp_client',9)
                if locked:
                    assert 'worker_tcp_io' in maps('desktop_manager')
                    assert 'browser_worker' in {pd.get('name') for pd in domains['desktop_manager'].findall('protection_domain')}
        else:
            assert edges[frontend,2]==('timer_driver',9)
            assert edges[frontend,3]==('browser_https',0)
        assert edges['browser_https',2]==('entropy_rng',0)
        assert 'browser_tcp_io' in maps('dhcp_client') and 'haskell_tcp_io' not in maps('browser_https')
        assert 'browser_tcp_page' in symbols
        assert 'wallet_tcp_page' in symbols
        assert 'haskell_tcp_wire_page' in symbols
        assert 'wallet_tcp_io' in maps('dhcp_client')
        assert maps('simplex_agent') & maps('wallet_app') == set()
        assert maps('simplex_agent') & maps('scan_worker') == set()
        assert domains['wallet_app'].find("map[@mr='wallet_tcp_io']") is not None
        assert domains['scan_worker'].find("map[@mr='wallet_tcp_io']") is not None
        if browser_storage:
            assert edges[frontend,4]==('vault',11)
            storage_channel=next(c for c in system.findall('channel')
                if c.find(f"end[@pd='{frontend}'][@id='4']") is not None)
            assert storage_channel.find(f"end[@pd='{frontend}'][@id='4']").get('pp')=='true'
            assert maps('vault') & {'browser_transfer'}
            assert maps('desktop_manager') & {'browser_transfer'}
            assert domains[frontend].find("map[@mr='browser_transfer'][@vaddr='0x74000000'][@setvar_vaddr='browser_transfer']") is not None
            assert domains['vault'].find("map[@mr='browser_transfer'][@vaddr='0x45003000'][@setvar_vaddr='browser_transfer']") is not None
            layout=json.loads((directory/'session-layout.json').read_text())
            assert 'browser_transfer' in layout['private_shared']
            # The supervisor's writable alias is not enough by itself: its
            # exact address and extent must be part of the erase ranges used
            # after the managed children have been suspended.
            assert layout['private_shared']['browser_transfer'] in layout['ranges'], \
                'Ladybird vault transfer page is mapped but omitted from lock scrub ranges'
        frontend_image = domains[frontend].find('program_image').get('path')
        assert 'native_reflow_test_arm' not in subprocess.check_output(
            ['/opt/homebrew/opt/llvm/bin/llvm-nm',directory/frontend_image],text=True)
    print('PASS desktop frontend authority separation, private mappings, scan affinity, block relocation and unlocked networking')

if __name__=='__main__':validate(sys.argv[1],sys.argv[2])
