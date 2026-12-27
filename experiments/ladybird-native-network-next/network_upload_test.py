import importlib.util
import xml.etree.ElementTree as ET
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location(
    "ladybird_network", ROOT / "experiments/ladybird-native-network-next/network.py"
)
network = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(network)


class CSPUploadMappingTests(unittest.TestCase):
    def test_upload_mapping_coexists_with_legacy_request_response_and_rtc_pages(self):
        system = ET.Element("system")
        for name in ("https_request", "https_response", "rtc"):
            ET.SubElement(system, "memory_region", name=name, size="0x1000")
        browser = ET.SubElement(system, "protection_domain", name="ladybird_web")
        for name, address in (("https_request", 0x71000000), ("https_response", 0x72000000), ("rtc", 0x73000000)):
            ET.SubElement(browser, "map", mr=name, vaddr=hex(address), perms="rw")
        worker = ET.SubElement(system, "protection_domain", name="browser_https")
        ET.SubElement(worker, "map", mr="https_request", vaddr=hex(0x68000000), perms="r")

        composed = network.map_upload(system)
        upload = composed.find("memory_region[@name='https_upload']")
        self.assertEqual(int(upload.get("size"), 0), 0x4000)
        browser_upload = composed.find("protection_domain[@name='ladybird_web']/map[@mr='https_upload']")
        worker_upload = composed.find("protection_domain[@name='browser_https']/map[@mr='https_upload']")
        self.assertEqual(int(browser_upload.get("vaddr"), 0), 0x74000000)
        self.assertEqual(int(worker_upload.get("vaddr"), 0), 0x72000000)
        self.assertEqual(browser_upload.get("perms"), "rw")
        self.assertEqual(worker_upload.get("perms"), "r")

    def test_upload_page_is_writable_only_by_browser_and_read_only_to_worker(self):
        system = ET.Element("system")
        ET.SubElement(system, "memory_region", name="gpu_mmio", size="0x4000")
        browser = ET.SubElement(system, "protection_domain", name="ladybird_web")
        ET.SubElement(browser, "map", mr="gpu_mmio", vaddr="0xa000000", perms="rw")

        composed = network.attach(system)
        upload = composed.find("memory_region[@name='https_upload']")
        self.assertIsNotNone(upload)
        self.assertEqual(int(upload.get("size"), 0), 0x4000)
        browser_upload = composed.find("protection_domain[@name='ladybird_web']/map[@mr='https_upload']")
        worker_upload = composed.find("protection_domain[@name='browser_https']/map[@mr='https_upload']")
        self.assertEqual(browser_upload.get("perms"), "rw")
        self.assertEqual(worker_upload.get("perms"), "r")


if __name__ == "__main__":
    unittest.main()
