from pathlib import Path
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'experiments/desktop-apps'))
from runtime_manifest import APPS, inventory
from worker_slots import WORKER_DOMAINS, attach_worker_pool


class InventoryTest(unittest.TestCase):
    def setUp(self):
        self.system = ET.Element('system')
        for app, spec in APPS.items():
            ET.SubElement(self.system, 'memory_region', name=app, size='0x1000')
            for name in (spec['frontend'], *spec['services']):
                pd = ET.SubElement(self.system, 'protection_domain', name=name)
                ET.SubElement(pd, 'map', mr=app, perms='rw')
        ET.SubElement(self.system, 'protection_domain', name='vault')

    def result(self,maps=False,locked=False):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / 'system.xml'
            ET.ElementTree(self.system).write(p)
            return inventory(p,maps=maps,locked=locked)

    def add_ladybird_runtime_channels(self):
        for browser_id, worker_id in ((5, 5), (6, 4)):
            channel = ET.SubElement(self.system, 'channel')
            ET.SubElement(channel, 'end', pd='ladybird_web', id=str(browser_id), pp='true')
            ET.SubElement(channel, 'end', pd='browser_https', id=str(worker_id))
        slot = self.system.find("memory_region[@name='image_decode_slot']")
        if slot is None:
            ET.SubElement(self.system, 'memory_region', name='image_decode_slot', size='0x200000')
        browser = self.system.find(".//protection_domain[@name='ladybird_web']")
        if browser.find("map[@mr='image_decode_slot']") is None:
            ET.SubElement(browser, 'map', mr='image_decode_slot', vaddr='0x75000000', perms='rw')
        decoder = self.system.find(".//protection_domain[@name='image_decoder']")
        if decoder is None:
            decoder = ET.SubElement(self.system, 'protection_domain', name='image_decoder')
            ET.SubElement(decoder, 'program_image', path='image_decoder.elf')
        if decoder.find("map[@mr='image_decode_slot']") is None:
            ET.SubElement(decoder, 'map', mr='image_decode_slot', vaddr='0x52000000', perms='rw')
        channel = ET.SubElement(self.system, 'channel')
        ET.SubElement(channel, 'end', pd='ladybird_web', id='7')
        ET.SubElement(channel, 'end', pd='image_decoder', id='0')

    def add_ladybird_worker(self):
        browser = self.system.find("protection_domain[@name='native_browser']")
        browser.set('name', 'ladybird_web')
        ET.SubElement(browser, 'program_image', path='ladybird_web.elf')
        self.add_ladybird_runtime_channels()
        for name in ('dhcp_client', 'timer_driver'):
            ET.SubElement(self.system, 'protection_domain', name=name)
        attach_worker_pool(self.system, 'ladybird_web', 0x76000000, 106)
        manager = ET.SubElement(self.system, 'protection_domain', name='desktop_manager')
        for name in WORKER_DOMAINS:
            worker = self.system.find(f"protection_domain[@name='{name}']")
            self.system.remove(worker)
            manager.append(worker)

    def test_complete_groups_do_not_claim_lock_or_teardown(self):
        r = self.result()
        self.assertEqual(len(r['apps']['simplex']['services']), 5)
        self.assertEqual(len(r['apps']['nexawal']['services']), 5)
        self.assertFalse(r['guarantees']['wrapped_key_lock'])
        self.assertFalse(r['guarantees']['private_memory_cleanup_on_close'])

    def test_unknown_or_missing_worker_is_not_omitted(self):
        worker = self.system.find("protection_domain[@name='photo_worker']")
        worker.set('name', 'new_worker')
        with self.assertRaisesRegex(ValueError, 'unclassified lifecycle'):
            self.result()

    def test_cross_app_private_memory_is_rejected(self):
        pd = self.system.find("protection_domain[@name='native_browser']")
        ET.SubElement(pd, 'map', mr='nexawal', perms='r')
        with self.assertRaisesRegex(ValueError, 'private cross-app'):
            self.result()

    def test_maps_is_an_explicit_separate_app_group(self):
        ET.SubElement(self.system,'memory_region',name='map_heap',size='0x1000000')
        d=ET.SubElement(self.system,'protection_domain',name='offline_map')
        ET.SubElement(d,'map',mr='map_heap',perms='rw')
        with self.assertRaisesRegex(ValueError,'unclassified lifecycle'):self.result()
        result=self.result(maps=True)
        self.assertEqual(result['apps']['maps']['services'],[])
        ET.SubElement(d,'map',mr='nexawal',perms='r')
        with self.assertRaisesRegex(ValueError,'private cross-app'):self.result(maps=True)

    def test_maps_cannot_claim_the_curated_lock_guarantees(self):
        ET.SubElement(self.system,'protection_domain',name='offline_map')
        ET.SubElement(self.system,'protection_domain',name='lock_auth')
        with self.assertRaisesRegex(ValueError,'outside the curated'):self.result(maps=True)

    def test_rtc_readout_is_not_owned_private_memory(self):
        ET.SubElement(self.system,'memory_region',name='rtc',size='0x1000',phys_addr='0x9010000')
        pd=self.system.find("protection_domain[@name='browser_https']")
        m=ET.SubElement(pd,'map',mr='rtc',perms='r')
        result=self.result()['apps']['netsurf']
        self.assertIn('rtc',result['public_readonly_regions'])
        self.assertNotIn('rtc',result['private_regions'])
        m.set('perms','rw')
        with self.assertRaisesRegex(ValueError,'writable public'):self.result()

    def test_shared_clock_is_read_only_for_apps(self):
        ET.SubElement(self.system, 'memory_region', name='clock_view', size='0x1000')
        a = self.system.find("protection_domain[@name='chat_ui']")
        b = self.system.find("protection_domain[@name='wallet_ui']")
        ET.SubElement(a, 'map', mr='clock_view', perms='r')
        m = ET.SubElement(b, 'map', mr='clock_view', perms='r')
        self.result()
        m.set('perms', 'rw')
        with self.assertRaisesRegex(ValueError, 'writable public'):
            self.result()

    def test_encrypted_ladybird_storage_requires_the_wrapped_lock_group(self):
        browser = self.system.find("protection_domain[@name='native_browser']")
        browser.set('name', 'ladybird_web')
        self.add_ladybird_runtime_channels()
        ET.SubElement(self.system, 'memory_region', name='browser_transfer', size='0x1000')
        ET.SubElement(browser, 'map', mr='browser_transfer', perms='rw')
        vault = self.system.find("protection_domain[@name='vault']")
        ET.SubElement(vault, 'map', mr='browser_transfer', perms='rw')
        manager = ET.SubElement(self.system, 'protection_domain', name='desktop_manager')
        ET.SubElement(manager, 'map', mr='browser_transfer', perms='rw')
        channel = ET.SubElement(self.system, 'channel')
        ET.SubElement(channel, 'end', pd='ladybird_web', id='4', pp='true')
        ET.SubElement(channel, 'end', pd='vault', id='11')

        with self.assertRaisesRegex(ValueError, 'encrypted Ladybird storage requires'):
            self.result()

    def test_lock_auth_alone_does_not_claim_app_memory_cleanup(self):
        ET.SubElement(self.system, 'protection_domain', name='lock_auth')
        result = self.result()
        self.assertFalse(result['guarantees']['wrapped_key_lock'])
        self.assertFalse(result['guarantees']['private_memory_cleanup_on_full_lock'])
        self.assertEqual(
            result['apps']['netsurf']['lifecycle'],
            'static: close/minimize hides; services retain memory and authority',
        )

    def test_partial_supervisor_group_does_not_claim_lock_cleanup(self):
        manager = ET.SubElement(self.system, 'protection_domain', name='desktop_manager')
        managed = self.system.find("protection_domain[@name='chat_ui']")
        self.system.remove(managed)
        manager.append(managed)
        ET.SubElement(managed, 'program_image', path='chat_ui.elf')
        ET.SubElement(self.system, 'protection_domain', name='lock_auth')
        result = self.result()
        self.assertFalse(result['guarantees']['wrapped_key_lock'])
        self.assertFalse(result['guarantees']['private_memory_cleanup_on_full_lock'])
        with self.assertRaisesRegex(ValueError, 'incomplete lock group'):
            self.result(locked=True)

    def test_ladybird_frontend_and_workers_are_one_curated_lock_group(self):
        for name in ('native_browser', 'browser_https'):
            self.system.remove(self.system.find(f"protection_domain[@name='{name}']"))
        browser_regions = ('ladybird_web', 'browser_https')
        manager = ET.SubElement(self.system, 'protection_domain', name='desktop_manager')
        for name in browser_regions:
            ET.SubElement(self.system, 'memory_region', name=name, size='0x1000')
            child = ET.SubElement(manager, 'protection_domain', name=name)
            ET.SubElement(child, 'program_image', path=f'{name}.elf')
            ET.SubElement(child, 'map', mr=name, perms='rw')
        self.add_ladybird_runtime_channels()
        decoder = self.system.find("protection_domain[@name='image_decoder']")
        self.system.remove(decoder)
        manager.append(decoder)
        for name in ('chat_ui', 'messages_app', 'simplex_agent', 'transcript_worker',
                     'photo_reader', 'photo_worker', 'wallet_ui', 'wallet_app',
                     'scan_worker', 'wallet_scan_1', 'wallet_scan_2', 'wallet_scan_3'):
            pd = self.system.find(f"protection_domain[@name='{name}']")
            self.system.remove(pd)
            manager.append(pd)
        ET.SubElement(self.system, 'protection_domain', name='lock_auth')
        for a, aid, b, bid in (
            ('lock_auth', 0, 'desktop_manager', 60),
            ('desktop_manager', 13, 'vault', 12),
            ('lock_auth', 4, 'vault', 10),
        ):
            channel = ET.SubElement(self.system, 'channel')
            caller = ET.SubElement(channel, 'end', pd=a, id=str(aid))
            caller.set('pp', 'true')
            ET.SubElement(channel, 'end', pd=b, id=str(bid))
        self.add_display_lock_boundary('ladybird_web')
        result = self.result(locked=True)
        self.assertEqual(result['apps']['ladybird']['frontend'], 'ladybird_web')
        self.assertEqual(
            result['apps']['ladybird']['services'],
            ['browser_https', 'image_decoder'],
        )
        self.assertTrue(result['guarantees']['private_memory_cleanup_on_full_lock'])
        decoder = self.system.find(".//protection_domain[@name='image_decoder']")
        ET.SubElement(decoder, 'map', mr='nexawal', perms='r')
        with self.assertRaisesRegex(ValueError, 'image decoder must only map'):
            self.result(locked=True)
        decoder.remove(decoder.findall('map')[-1])
        self.assertEqual(
            result['apps']['ladybird']['lifecycle'],
            'curated: close/minimize hides; full lock scrubs and restarts the fixed service group',
        )
        vault_control = self.system.find(
            "channel/end[@pd='desktop_manager'][@id='13']/.."
        )
        vault_control.find("end[@pd='desktop_manager']").attrib.pop('pp')
        with self.assertRaisesRegex(ValueError, 'incomplete lock group'):
            self.result(locked=True)

    def test_dedicated_worker_uses_private_runtime_and_bounded_broker_pages(self):
        self.add_ladybird_worker()
        result = self.result()
        self.assertEqual(result['apps']['ladybird']['services'],
                         ['browser_https', 'image_decoder', *WORKER_DOMAINS])
        request_channel = self.system.find(
            "channel/end[@pd='ladybird_web'][@id='8']/.."
        )
        request_channel.find("end[@pd='ladybird_web']").set('notify', 'false')
        with self.assertRaisesRegex(ValueError, 'invalid worker channel'):
            self.result()
        request_channel.find("end[@pd='ladybird_web']").set('notify', 'true')
        worker = self.system.find(".//protection_domain[@name='browser_worker']")
        ET.SubElement(worker, 'map', mr='worker_heap_2', perms='r')
        with self.assertRaisesRegex(ValueError, 'only its private runtime'):
            self.result()

    def add_display_lock_boundary(self, frontend):
        regions = {
            'desktop_lock_state': '0x1000',
            'lock_display_ack': '0x1000',
            'trio_auth_frame': '0x1000000',
            'browser_frame': '0x400000',
            'ladybird_frame': '0x800000',
        }
        for name, size in regions.items():
            ET.SubElement(self.system, 'memory_region', name=name, size=size)
        manager = self.system.find("protection_domain[@name='desktop_manager']")
        gpu = ET.SubElement(self.system, 'protection_domain', name='desktop_gpu')
        for name, perms in (
            ('desktop_lock_state', 'rw'), ('lock_display_ack', 'r'),
            ('browser_frame', 'rw'), ('ladybird_frame', 'rw'),
        ):
            ET.SubElement(manager, 'map', mr=name, perms=perms)
        for region in (r.get('name') for r in self.system.findall('memory_region')):
            if region not in {'desktop_lock_state', 'lock_display_ack', 'trio_auth_frame',
                              'browser_frame', 'ladybird_frame', 'rtc', 'clock_view',
                              'desktop_display_mode'}:
                if manager.find(f"map[@mr='{region}']") is None:
                    ET.SubElement(manager, 'map', mr=region, perms='rw')
        for name, perms in (
            ('desktop_lock_state', 'r'), ('lock_display_ack', 'rw'),
            ('trio_auth_frame', 'r'), ('browser_frame', 'r'),
        ):
            ET.SubElement(gpu, 'map', mr=name, perms=perms)
        ET.SubElement(self.system.find(f".//protection_domain[@name='{frontend}']"),
                      'map', mr='browser_frame', perms='rw')
        if frontend == 'ladybird_web':
            ET.SubElement(self.system.find(f".//protection_domain[@name='{frontend}']"),
                          'map', mr='ladybird_frame', perms='rw')

    def test_locked_inventory_rejects_missing_compositor_clear_ack(self):
        self.test_ladybird_frontend_and_workers_are_one_curated_lock_group()
        self.system.find("channel/end[@pd='desktop_manager'][@id='13']").set('pp', 'true')
        gpu = self.system.find("protection_domain[@name='desktop_gpu']")
        gpu.remove(gpu.find("map[@mr='lock_display_ack']"))
        with self.assertRaisesRegex(ValueError, 'compositor lock boundary'):
            self.result(locked=True)

    def test_locked_inventory_rejects_standalone_display_process(self):
        self.test_ladybird_frontend_and_workers_are_one_curated_lock_group()
        self.system.find("channel/end[@pd='desktop_manager'][@id='13']").set('pp', 'true')
        ET.SubElement(self.system, 'protection_domain', name='paint_display')
        with self.assertRaisesRegex(ValueError, 'compositor lock boundary'):
            self.result(locked=True)

    def test_locked_inventory_rejects_unmanaged_ladybird_scratch_frame(self):
        self.test_ladybird_frontend_and_workers_are_one_curated_lock_group()
        self.system.find("channel/end[@pd='desktop_manager'][@id='13']").set('pp', 'true')
        manager = self.system.find("protection_domain[@name='desktop_manager']")
        manager.remove(manager.find("map[@mr='ladybird_frame']"))
        with self.assertRaisesRegex(ValueError, 'compositor lock boundary'):
            self.result(locked=True)

    def test_locked_inventory_covers_maps_files_picker_and_erasure_aliases(self):
        self.test_ladybird_frontend_and_workers_are_one_curated_lock_group()
        self.system.find("channel/end[@pd='desktop_manager'][@id='13']").set('pp', 'true')
        manager = self.system.find("protection_domain[@name='desktop_manager']")
        vault = self.system.find("protection_domain[@name='vault']")
        browser = self.system.find(".//protection_domain[@name='ladybird_web']")
        for mr_name in ('map_heap', 'map_private_cipher', 'files_state', 'files_vault_transfer', 'browser_transfer'):
            ET.SubElement(self.system, 'memory_region', name=mr_name, size='0x1000')
            ET.SubElement(manager, 'map', mr=mr_name, perms='rw')
        for child_name, regions in (
            ('offline_map', (('map_heap', 'rw'), ('map_private_cipher', 'rw'), ('files_state', 'r'))),
            ('map_store', (('map_private_cipher', 'rw'),)),
            ('files_picker', (('files_state', 'rw'), ('files_vault_transfer', 'rw'))),
        ):
            child = ET.SubElement(manager, 'protection_domain', name=child_name)
            for mr_name, perms in regions:
                ET.SubElement(child, 'map', mr=mr_name, perms=perms)
        ET.SubElement(browser, 'map', mr='browser_transfer', perms='rw')
        ET.SubElement(vault, 'map', mr='browser_transfer', perms='rw')
        ET.SubElement(vault, 'map', mr='files_vault_transfer', perms='rw')
        ch = ET.SubElement(self.system, 'channel')
        ET.SubElement(ch, 'end', pd='ladybird_web', id='4', pp='true')
        ET.SubElement(ch, 'end', pd='vault', id='11')

        result = self.result(maps=True, locked=True)
        self.assertTrue(result['guarantees']['files_picker_in_lock_scrub'])
        self.assertTrue(result['guarantees']['encrypted_ladybird_storage'])
        self.assertTrue(result['lock_erasure']['files_picker_supervised'])
        self.assertEqual(len(result['lock_erasure']['managed_domains']), 18)
        self.assertIn('browser_transfer', result['lock_erasure']['erased_shared_regions'])
        self.assertIn('files_vault_transfer', result['lock_erasure']['erased_shared_regions'])

        manager.remove(manager.find("map[@mr='files_vault_transfer']"))
        with self.assertRaisesRegex(ValueError, 'missing rw scrub alias'):
            self.result(maps=True, locked=True)


if __name__ == '__main__':
    unittest.main()
