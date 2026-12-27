#!/usr/bin/env python3
"""Keep the HTTPS worker's TCP wire layout aligned with its OS profile."""
import importlib.util
from pathlib import Path
import unittest

HERE = Path(__file__).resolve().parent
SPEC = importlib.util.spec_from_file_location("ladybird_network", HERE / "network.py")
network = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(network)


class DesktopWorkerFeatureTests(unittest.TestCase):
    def test_disposable_desktop_build_uses_desktop_tcp_wire(self):
        self.assertEqual(network.worker_features(desktop=True), ["desktop-tcp", "test-fixtures"])

    def test_mobile_worker_keeps_mobile_tcp_wire(self):
        self.assertEqual(network.worker_features(desktop=False), ["test-fixtures"])


if __name__ == "__main__":
    unittest.main()
