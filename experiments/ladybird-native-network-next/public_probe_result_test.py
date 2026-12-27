#!/usr/bin/env python3
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from public_probe_result import assert_example_page_exception, assert_guest_healthy, classify
from runtime_smoke import LiveProbeDriver

class ProbeResultTests(unittest.TestCase):
    def test_live_probe_driver_allows_page_exceptions_but_rejects_guest_faults(self):
        with TemporaryDirectory() as directory:
            trace=Path(directory)/'trace.log'
            trace.write_text('SCRIPT|DIAGNOSTIC|page script failed\nSCRIPT|UNHANDLED-EXCEPTION\n')
            driver=LiveProbeDriver.__new__(LiveProbeDriver)
            driver.trace=trace
            self.assertIn('SCRIPT|UNHANDLED-EXCEPTION', driver.output())
            trace.write_text('MON|ERROR: faulting PD: ladybird_web\n')
            with self.assertRaisesRegex(AssertionError, 'MON\\|ERROR'):
                driver.output()

    def test_page_script_exception_does_not_masquerade_as_a_guest_fault(self):
        assert_guest_healthy('SCRIPT|DIAGNOSTIC|Cannot access property "children" on undefined object "B"\nSCRIPT|UNHANDLED-EXCEPTION\n')

    def test_guest_faults_still_fail_the_public_probe(self):
        with self.assertRaisesRegex(AssertionError, 'MON\\|ERROR'):
            assert_guest_healthy('MON|ERROR: faulting PD: ladybird_web\n')

    def test_only_known_example_page_script_diagnostic_is_nonfatal(self):
        trace='NHTTPS|PAGE|url=https://example.org/\nSCRIPT|DIAGNOSTIC|Cannot access property "children" on undefined object "B"\nSCRIPT|UNHANDLED-EXCEPTION\n'
        assert_example_page_exception(trace)

    def test_fixture_script_exception_remains_fatal(self):
        trace='NHTTPS|PAGE|url=https://10.0.2.2:443/index.html\nSCRIPT|DIAGNOSTIC|fixture failed\nSCRIPT|UNHANDLED-EXCEPTION\n'
        with self.assertRaisesRegex(AssertionError, 'unexpected page script exception'):
            assert_example_page_exception(trace)

    def test_error_page_is_not_a_successful_load(self):
        result=classify('SITE|PAGE-ERROR|reason=HTML exceeds limit\nNHTTPS|PAGE|url=https://example.org/\n')
        self.assertTrue(result['page_committed'])
        self.assertFalse(result['loaded'])
        self.assertEqual(result['errors'], ['SITE|PAGE-ERROR|reason=HTML exceeds limit'])

    def test_committed_page_without_failure_loads(self):
        result=classify('NHTTPS|PAGE|url=https://example.org/\nSITE|IDLE|pending=0\n')
        self.assertTrue(result['loaded'])
        self.assertTrue(result['page_committed'])

    def test_network_failure_is_not_a_load(self):
        result=classify('HTTPS|ERROR|id=4|code=9\nNHTTPS|NAVIGATION-FAILED\n')
        self.assertFalse(result['loaded'])
        self.assertFalse(result['page_committed'])

    def test_unsettled_page_is_not_a_completed_load(self):
        result=classify('NHTTPS|PAGE|url=https://example.org/\n')
        self.assertTrue(result['page_committed'])
        self.assertFalse(result['loaded'])

    def test_image_decode_failure_is_not_a_complete_load(self):
        result=classify('NHTTPS|PAGE|url=https://www.mozilla.org/\nIMAGE|ERROR|mime\nSITE|IDLE|pending=0\n')
        self.assertFalse(result['loaded'])
        self.assertEqual(result['errors'], ['IMAGE|ERROR|mime'])

    def test_previous_idle_does_not_settle_a_new_page(self):
        result=classify('SITE|IDLE|pending=0\nNHTTPS|PAGE|url=https://example.org/\n')
        self.assertFalse(result['loaded'])
        self.assertFalse(result['page_settled'])

if __name__=='__main__':unittest.main()
