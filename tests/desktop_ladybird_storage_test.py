import hashlib
import json
import sys
import tempfile
import unittest
from unittest.mock import patch
import xml.etree.ElementTree as ET
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'experiments/desktop-apps'))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'experiments/ladybird-native-network-next'))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'experiments/ladybird-native-sites'))
import ladybird
import elf_contract
import storage_freshness
import cookie_js_prepare
from storage_desktop_link import desktop_storage_compile_command, desktop_storage_link_command


class LadybirdStorageDesktopTest(unittest.TestCase):
    def test_browser_installs_event_loop_before_first_navigation(self):
        root = Path(__file__).resolve().parents[1]
        painter = (root / 'experiments/ladybird-native-sites/painter.cpp').read_text()
        demo = painter[painter.index('void demo(Web::DOM::Document& doc,Web::Page&)'):]

        initialize = demo.index('NativeLinks::initialize(doc);')
        install_jobs = demo.index('NativeWindow::install_jobs(doc.vm());')
        first_navigation = demo.index('load_page(0,false);')
        self.assertLess(initialize, install_jobs)
        self.assertLess(install_jobs, first_navigation)

    def test_incremental_navigation_body_uses_task_queue_before_document_activation(self):
        root = Path(__file__).resolve().parents[1]
        prepare = (root / 'experiments/ladybird-native-sites/prepare.py').read_text()

        self.assertIn('def allow_incremental_parse_before_document_activation()', prepare)
        self.assertIn("new='HTML::ParallelQueue::create());'", prepare)
        self.assertIn("old='GC::Ref { m_document->realm().global_object() });'", prepare)
        self.assertIn("new='incrementally_read_loop(reader, task_destination, process_body_chunk, process_end_of_body, process_body_error);'", prepare)

    def test_https_bootstrap_does_not_update_in_flight_document_layout(self):
        root = Path(__file__).resolve().parents[1]
        painter = (root / 'experiments/ladybird-native-sites/painter.cpp').read_text()
        profile = (root / 'experiments/ladybird-native-sites/storage_profile.py').read_text()

        self.assertIn('!NativePaint::navigation_job && !NativeHTTPS::pending()', painter)
        self.assertIn('active_document=NativeWindow::replace(doc,"about:blank");open_location(', profile)
        self.assertNotIn('active_document=NativeWindow::replace(doc,"about:blank");active_document->update_layout', profile)
        self.assertIn('layout_update_guard_fixed = "if(!NativePaint::address_redraw_pending && !NativePaint::navigation_job && !NativeHTTPS::pending()', profile)
        self.assertIn('if source.count("static bool navigation_starting;") == 0:', profile)

    def test_disposable_lock_enrollment_waits_for_confirmation_stage(self):
        root = Path(__file__).resolve().parents[1]
        auth = (root / 'experiments/desktop-lock/auth.rs').read_text()
        lifecycle = (root / 'tests/desktop_trio_lock_input.py').read_text()

        self.assertIn('LOCK_AUTH|CONFIRM_READY', auth)
        self.assertIn('LOCK_AUTH|CONFIRM_MISMATCH', auth)
        self.assertIn('LOCK_AUTH|SETUP_INPUT|length={}', auth)
        self.assertIn('LOCK_AUTH|CONFIRM_INPUT|length={}', auth)
        self.assertIn("self.marker('LOCK_AUTH|CONFIRM_READY')", lifecycle)
        self.assertIn("self.key(c)\n            time.sleep(.8)", lifecycle)

    def test_upstream_paint_tree_commit_observes_clean_layout(self):
        root = Path(__file__).resolve().parents[1]
        host = (root / 'experiments/ladybird-native-sites/layout_host.cpp').read_text()

        update_style = host.index('    update_style();', host.index('void Document::run_native_layout()'))
        reuse_paintables = host.index('if(layout_is_up_to_date())return;', update_style)
        clear_stale_paintables = host.index('node.clear_paintable()', update_style)
        build_tree = host.index('Layout::TreeBuilder builder;', update_style)
        clear_layout = host.index('node.reset_needs_layout_update()')
        clear_document = host.index('node.set_needs_layout_tree_update(false')
        commit_paint_tree = host.index('state.commit(*m_layout_root)')
        self.assertLess(reuse_paintables, clear_stale_paintables)
        self.assertLess(clear_stale_paintables, build_tree)
        self.assertLess(clear_layout, commit_paint_tree)
        self.assertLess(clear_document, commit_paint_tree)

    def test_desktop_storage_candidate_skips_mobile_channel_present_probe(self):
        source = 'void demo(){\n VERIFY(paint_reject_invalid());printf("PAINT|CHECK|five-invalid-frame-requests-rejected\\n");\n}'
        guarded = cookie_js_prepare.guard_mobile_present_probe_for_desktop(source)
        self.assertIn('#ifndef LADYBIRD_DESKTOP_WINDOW\n VERIFY(paint_reject_invalid())', guarded)
        self.assertEqual(cookie_js_prepare.guard_mobile_present_probe_for_desktop(guarded), guarded)

    def test_storage_frontend_retargets_checked_base_compile_commands(self):
        stage = Path('/fixture/storage-stage')
        command = desktop_storage_compile_command(
            ['clang++', '-O2', '-c', '/base/WindowHost.cpp', '-o', '/base/WindowHost.o'],
            stage, stage / 'WindowHost.cpp', 'DesktopWindowHost.o')

        self.assertIn('-DLADYBIRD_DESKTOP_WINDOW', command)
        self.assertEqual(command[command.index('-c') + 1], str(stage / 'WindowHost.cpp'))
        self.assertEqual(command[command.index('-o') + 1], str(stage / 'DesktopWindowHost.o'))

    def test_storage_candidate_gets_desktop_window_objects_and_output(self):
        stage = Path('/fixture/storage-stage')
        raster = Path('/fixture/mobile-raster.o')
        link = [
            'ld.lld', '-o', str(stage / 'libweb_probe.elf'),
            str(stage / 'painter.o'), str(stage / 'WindowHost.o'), str(raster),
        ]

        desktop = desktop_storage_link_command(link, stage, raster)

        self.assertEqual(desktop[desktop.index('-o') + 1],
                         str(stage / 'ladybird_desktop.elf'))
        self.assertIn(str(stage / 'DesktopPainter.o'), desktop)
        self.assertIn(str(stage / 'DesktopWindowHost.o'), desktop)
        self.assertIn(str(stage / 'DesktopRaster.o'), desktop)
        self.assertNotIn(str(stage / 'painter.o'), desktop)

    def test_storage_profile_attaches_only_a_private_vault_channel(self):
        system = ET.Element('system')
        for name in ('desktop_manager', 'dhcp_client', 'wallet_app', 'scan_worker',
                     'entropy_rng', 'timer_driver', 'vault'):
            ET.SubElement(system, 'protection_domain', name=name)
        ET.SubElement(system, 'memory_region', name='rtc', size='0x1000',
                      phys_addr='0x9010000')
        ET.SubElement(system, 'memory_region', name='haskell_tcp_io', size='0x1000')
        for name in ('wallet_app', 'scan_worker'):
            ET.SubElement(system.find(f"protection_domain[@name='{name}']"),
                          'map', mr='haskell_tcp_io', vaddr='0x72000000', perms='rw')

        def pd(name):
            return system.find(f"protection_domain[@name='{name}']")

        def mr(name, size, **attrs):
            ET.SubElement(system, 'memory_region', name=name, size=hex(size), **attrs)

        def mapping(domain, name, address, perms, symbol=None):
            attrs = dict(mr=name, vaddr=hex(address), perms=perms)
            if symbol:
                attrs['setvar_vaddr'] = symbol
            ET.SubElement(domain, 'map', **attrs)

        def channel(source, source_id, target, target_id, protected=False):
            row = ET.SubElement(system, 'channel')
            a = dict(pd=source, id=str(source_id))
            b = dict(pd=target, id=str(target_id))
            if protected:
                a['pp'] = 'true'
            ET.SubElement(row, 'end', **a)
            ET.SubElement(row, 'end', **b)

        ladybird.attach(system, pd('desktop_manager'), channel, mapping, mr,
                        storage=True)

        self.assertEqual(system.find("memory_region[@name='browser_transfer']").get('size'),
                         '0x1000')
        frontend = pd('ladybird_web')
        self.assertEqual(system.find("memory_region[@name='https_upload']").get('size'), '0x4000')
        for domain, access in ((frontend, 'rw'), (pd('browser_https'), 'r')):
            upload = domain.find("map[@mr='https_upload']")
            self.assertEqual(upload.get('perms'), access)
            self.assertEqual(upload.get('setvar_vaddr'), 'https_upload')
        self.assertEqual(frontend.find("map[@mr='browser_transfer']").get('perms'), 'rw')
        self.assertEqual(frontend.find("map[@mr='browser_transfer']").get('setvar_vaddr'),
                         'browser_transfer')
        self.assertEqual(frontend.find("map[@mr='image_decode_slot']").get('setvar_vaddr'),
                         'image_decode_slot')
        self.assertEqual(pd('image_decoder').find("map[@mr='image_decode_slot']").get('vaddr'),
                         '0x52000000')
        self.assertIsNotNone(next(c for c in system.findall('channel')
                                  if c.find("end[@pd='ladybird_web'][@id='7']") is not None
                                  and c.find("end[@pd='image_decoder'][@id='0']") is not None))
        vault_map = pd('vault').find("map[@mr='browser_transfer']")
        self.assertEqual(vault_map.get('vaddr'), '0x45003000')
        channels = [c for c in system.findall('channel')
                    if c.find("end[@pd='ladybird_web'][@id='4']") is not None]
        self.assertEqual(len(channels), 1)
        self.assertIsNotNone(channels[0].find("end[@pd='vault'][@id='11']"))
        self.assertEqual(channels[0].find("end[@pd='ladybird_web']").get('pp'), 'true')

    def test_storage_build_uses_hashed_disposable_candidate_artifacts(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            stage = root / 'storage-stage'
            output = root / 'output'
            stage.mkdir()
            output.mkdir()
            (stage / 'licenses').mkdir()
            names = ('ladybird_desktop.elf', 'ladybird_mobile_storage.elf',
                     'https-worker.elf', 'https-worker-mobile.elf', 'image_decoder.elf')
            for name in names:
                (stage / name).write_bytes((name + '-fixture').encode())
            artifacts = {name: hashlib.sha256((stage / name).read_bytes()).hexdigest()
                         for name in names}
            base = root / 'build/ladybird-native-sites'
            base.mkdir(parents=True)
            for name in storage_freshness.SOURCE_NAMES:
                (base / name).write_bytes((name + '-base').encode())
            sources = {name: storage_freshness.sha(base / name)
                       for name in storage_freshness.SOURCE_NAMES}
            manifest = base / 'build.json'
            manifest.write_text(json.dumps({'artifacts': sources}))
            (stage / 'browser-storage-build.json').write_text(json.dumps({
                'base_manifest': str(manifest),
                'base_manifest_sha256': storage_freshness.sha(manifest),
                'base_artifacts': sources,
                'profile': 'disposable-encrypted-browser-storage',
                'key': 'storage-test-only',
                'desktop_window_adapter': True,
                'mobile_window_adapter': True,
                'saved_data_used': False,
                'regular_vm_touched': False,
                'pixel_wifi_touched': False,
                'runtime_verified': False,
                'mobile_https_worker': {
                    'artifact': 'https-worker-mobile.elf',
                    'tcp_layout': 'private-slot-4',
                    'features': ['desktop-tcp'],
                },
                'artifacts': artifacts,
            }))

            with patch.object(elf_contract, 'require_initialized_setvar_symbols'):
                ladybird.build(root, output, stage, storage=True)

            self.assertEqual((output / 'ladybird_web.elf').read_bytes(),
                             (stage / 'ladybird_desktop.elf').read_bytes())
            self.assertEqual((output / 'https-worker.elf').read_bytes(),
                             (stage / 'https-worker.elf').read_bytes())


if __name__ == '__main__':
    unittest.main()
