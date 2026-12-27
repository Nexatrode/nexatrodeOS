#!/usr/bin/env python3
"""Exercise the current browser and worker HTTPS gates without network access.

This records the existing restriction before a successor changes either gate;
fixture trust and production trust must remain independent.
"""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
SITES = ROOT / 'experiments/ladybird-native-sites'

class NetworkBoundaries(unittest.TestCase):
    def test_guest_https_fixture_is_reachable_through_qemu_user_gateway(self):
        fixture = (ROOT / 'experiments/ladybird-native-network-next/net_fixture_server.py').read_text()
        self.assertIn("Server(('0.0.0.0',port),Handler)", fixture)
        self.assertIn('QEMU user networking reaches host services through its synthetic', fixture)

    def test_browser_policy(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / 'policy.cpp'
            binary = Path(directory) / 'policy'
            source.write_text('''#include "policy.h"
#include <cassert>
int main() {
 assert(HTTPSPolicy::allowed("https://example.com/",18443,18444));
 assert(!HTTPSPolicy::allowed("https://example.org/",18443,18444));
 assert(!HTTPSPolicy::allowed("https://example.com.evil/",18443,18444));
 assert(!HTTPSPolicy::allowed("https://user@example.com/",18443,18444));
 assert(HTTPSPolicy::allowed("https://10.0.2.2:18443/",18443,18444));
 assert(!HTTPSPolicy::allowed("https://10.0.2.2:443/",18443,18444));
}
''')
            subprocess.run(['c++', '-std=c++17', '-I', str(SITES), str(source), '-o', str(binary)], check=True)
            subprocess.run([str(binary)], check=True)

    def test_independent_worker_gate(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / 'worker.rs'
            binary = Path(directory) / 'worker'
            authority = SITES / 'https-worker/src/authority.rs'
            source.write_text(f'''#[path = "{authority}"] mod authority;
fn main() {{
 assert!(authority::allowed("example.com", 443));
 assert!(!authority::allowed("example.org", 443));
 assert!(!authority::allowed("example.com.evil", 443));
 assert!(authority::allowed("10.0.2.2", 18443));
 assert!(!authority::allowed("10.0.2.2", 443));
}}
''')
            env = dict(os.environ, LADYBIRD_GOOD_PORT='18443', LADYBIRD_BAD_PORT='18444')
            subprocess.run(['rustc', str(source), '-o', str(binary)], env=env, check=True)
            subprocess.run([str(binary)], check=True)

if __name__ == '__main__':
    unittest.main()
