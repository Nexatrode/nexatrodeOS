#!/usr/bin/env python3
# SPDX-License-Identifier: BSD-2-Clause
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SITES = ROOT / 'experiments/ladybird-native-sites'
MOBILE = ROOT / 'experiments/mobile-browser/build.py'


class BrowserEntropyBridgeTests(unittest.TestCase):
    def test_https_worker_exposes_bounded_fail_closed_entropy_rpc(self):
        worker = (SITES / 'https-worker/src/main.rs').read_text()
        self.assertIn('const BROWSER_ENTROPY: Channel = Channel::new(5);', worker)
        self.assertIn('const BROWSER_ENTROPY_REQUEST: u64 = 0x402;', worker)
        self.assertIn('if random(&mut sample).is_err()', worker)
        self.assertIn('sample.fill(0);', worker)
        self.assertIn('MessageInfo::new(BROWSER_ENTROPY_OK, 2)', worker)
        self.assertIn('MessageInfo::new(BROWSER_ENTROPY_UNAVAILABLE, 0)', worker)

    def test_desktop_and_mobile_have_dedicated_protected_entropy_endpoints(self):
        desktop_network = (SITES / 'network.py').read_text()
        mobile_build = MOBILE.read_text()
        expected = "id='5',pp='true',notify='false'"
        self.assertIn("pd='ladybird_web'," + expected, desktop_network)
        self.assertIn("pd='browser_https',id='5',notify='false'", desktop_network)
        self.assertIn("('native_browser',5,'browser_https',5,True)", mobile_build)

    def test_native_bridge_clears_output_when_entropy_worker_fails(self):
        raster = (SITES / 'raster.c').read_text()
        header = (SITES / 'browser_entropy.h').read_text()
        self.assertIn('int native_browser_entropy16(uint8_t out[16])', raster)
        self.assertIn('microkit_ppcall(5,microkit_msginfo_new(0x402,0))', raster)
        self.assertIn('memset(out,0,16);return 0;', raster)
        self.assertIn('int native_browser_entropy16(uint8_t out[16]);', header)


if __name__ == '__main__':
    unittest.main()
