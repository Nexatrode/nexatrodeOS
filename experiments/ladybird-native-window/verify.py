#!/usr/bin/env python3
"""Source/authority checks supplement the actual guest tests."""
import json,subprocess,sys,unittest,xml.etree.ElementTree as ET
from pathlib import Path
from prepare import ROOT,HERE,BASE,STAGE,sha,validate_base
from contract import SYSTEM,validate
sys.path.insert(0,str(ROOT/'experiments/ladybird-native-layout'))
from adapt import function
class Contracts(unittest.TestCase):
    def test_authority(self):
        validate(SYSTEM);root=ET.fromstring(SYSTEM)
        self.assertEqual({m.get('mr') for m in root.find("protection_domain[@name='ladybird_web']").findall('map')},{'heap','gc_pool','vm_stack','frame'})
        self.assertFalse(root.find("protection_domain[@name='browser_tick']").findall('map'))
        self.assertIsNotNone(root.find("protection_domain[@name='timer_driver']"))
        self.assertIsNotNone(root.find("protection_domain[@name='timer_poller']"))
        timer=next(c for c in root.findall('channel') if c.find("end[@pd='browser_tick'][@id='1']") is not None)
        self.assertEqual({(e.get('pd'),e.get('id')) for e in timer.findall('end')},{('browser_tick','1'),('timer_driver','9')})
        for name in ('input_handoff','input_queues','gpu_mmio','gpu_dma'):
            changed=ET.fromstring(SYSTEM);ET.SubElement(changed.find("protection_domain[@name='ladybird_web']"),'map',mr=name,vaddr='0x70000000',perms='rw')
            with self.assertRaises(AssertionError):validate(ET.tostring(changed,encoding='unicode'))
    def test_genuine_window_lifetimes(self):
        web=STAGE/'source/Libraries/LibWeb'
        for name in ('Window','WindowProxy'):
            staged_header=(web/'HTML'/(name+'.h')).read_text()
            base_header=(BASE/'source/Libraries/LibWeb/HTML'/(name+'.h')).read_text()
            if name=='Window':
                accessor='    GC::Ptr<DOM::Document> maybe_associated_document() const { return m_associated_document; }\n'
                self.assertEqual(staged_header.replace(accessor,''),base_header)
                self.assertIn(accessor,staged_header)
            else:
                self.assertEqual(staged_header,base_header)
            source=(web/'HTML'/(name+'.cpp')).read_text();native=(STAGE/'profile'/(name+'.cpp')).read_text()
            for signature in (f'void {name}::visit_edges(',):
                self.assertEqual(function(source,signature),function(native,signature))
        window_header=(web/'HTML/Window.h').read_text()
        self.assertIn('maybe_associated_document() const',window_header)
        settings=(STAGE/'profile/WindowEnvironmentSettingsObject.cpp').read_text()
        self.assertIn('m_window->maybe_associated_document()',settings)
        self.assertIn('HighResolutionTime::unsafe_shared_current_time()',settings)
        self.assertIn('WindowEnvironmentSettingsObject::setup', (HERE/'window_host.cpp').read_text())
        self.assertIn('discard_environment()', (HERE/'window_host.cpp').read_text())
        self.assertEqual((STAGE/'generated/LibWeb/Bindings/IntrinsicDefinitions.h').read_bytes(),(BASE/'generated/LibWeb/Bindings/IntrinsicDefinitions.h').read_bytes())
    def test_upstream_timer_and_microtask_algorithms(self):
        web=STAGE/'source/Libraries/LibWeb'
        for sig in ('i32 WindowOrWorkerGlobalScopeMixin::set_timeout(', 'i32 WindowOrWorkerGlobalScopeMixin::set_interval(', 'void WindowOrWorkerGlobalScopeMixin::clear_timeout(', 'void WindowOrWorkerGlobalScopeMixin::clear_interval(', 'void WindowOrWorkerGlobalScopeMixin::clear_map_of_active_timers()'):
            self.assertEqual(function((web/'HTML/WindowOrWorkerGlobalScope.cpp').read_text(),sig),function((STAGE/'profile/WindowTimers.cpp').read_text(),sig))
        sig='void UniversalGlobalScopeMixin::queue_microtask('
        self.assertEqual(function((web/'HTML/UniversalGlobalScope.cpp').read_text(),sig),function((STAGE/'profile/UniversalGlobalScope.cpp').read_text(),sig))
        for sig in ('TaskID queue_a_task(', 'TaskID queue_global_task('):
            self.assertEqual(function((web/'HTML/EventLoop/EventLoop.cpp').read_text(),sig),function((STAGE/'profile/HTMLLoop.cpp').read_text(),sig))
    def test_layout_neutral_native_timer_rebuild(self):
        original=(ROOT/'experiments/ladybird-native-page/support/LibCore/Timer.h').read_text()
        native=(HERE/'support/LibCore/Timer.h').read_text()
        for field in ('Timer* m_next=nullptr;', 'uint64_t m_due=0;', 'int m_ms=0;', 'bool m_active=false, m_single=false;', 'Function<void()> on_timeout;'):
            self.assertIn(field,original);self.assertIn(field,native)
        link=json.loads((STAGE/'link-command.json').read_text())
        for name in ('NativeLoop','PlatformTimer','GCHeap','GCTimer','upstream_HTML_Timer'):
            self.assertEqual(link.count(str(STAGE/(name+'.o'))),1)
    def test_tested_inputs(self):
        self.assertTrue(json.loads((STAGE/'build-mode.json').read_text())['full_rebuild'])
        validate_base();m=json.loads((STAGE/'build.json').read_text())
        for group in ('inputs','port_sources'):
            for name,h in m[group].items():self.assertEqual(sha(Path(name)),h,name)
        for name,h in m['artifacts'].items():self.assertEqual(sha(STAGE/name),h,name)
        for flag in ('saved_data_used','network','storage','regular_vm_touched','pixel_wifi_touched'):self.assertFalse(m[flag])
    def test_strict_link(self):
        for name in ('libweb_probe.elf','display.elf','input_driver.elf','router.elf','ticker.elf'):
            out=subprocess.check_output(['/opt/homebrew/opt/llvm/bin/llvm-nm','--undefined-only',str(STAGE/name)],text=True)
            self.assertLessEqual({line.strip() for line in out.splitlines()},{'w _user_strerror'})
if __name__=='__main__':unittest.main()
