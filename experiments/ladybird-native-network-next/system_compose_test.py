#!/usr/bin/env python3
"""Regression checks for the opt-in browser-vault system composition."""
import unittest
import xml.etree.ElementTree as ET

from system_compose import browser_storage_system


class BrowserStorageSystemTest(unittest.TestCase):
    def test_vault_reuses_the_existing_page_aligned_qemu_mmio_frame(self):
        root = ET.fromstring(browser_storage_system())
        self.assertIsNone(root.find(
            "memory_region[@name='virtio_mmio@a000200/drivers/blk/virtio/regs']"
        ))
        block = root.find("protection_domain[@name='blk_driver']")
        self.assertIsNotNone(block)
        regs = block.find("map[@mr='device_page_0']")
        self.assertIsNotNone(regs)
        self.assertEqual(regs.get("vaddr"), "0x20000000")
        page = root.find("memory_region[@name='device_page_0']")
        self.assertEqual(page.get("phys_addr"), "0xa000000")

    def test_browser_transfer_mappings_use_the_declared_addresses(self):
        root = ET.fromstring(browser_storage_system())
        for domain, address in (("ladybird_web", "0x74000000"), ("vault", "0x4f000000")):
            mapping = root.find(f"protection_domain[@name='{domain}']/map[@mr='browser_transfer']")
            self.assertIsNotNone(mapping)
            self.assertEqual(mapping.get("vaddr"), address)
        self.assertEqual(root.find("protection_domain[@name='ladybird_web']/map[@mr='browser_transfer']").get("setvar_vaddr"), "browser_transfer")
        self.assertEqual(root.find("protection_domain[@name='vault']/map[@mr='browser_transfer']").get("setvar_vaddr"), "browser_transfer")


if __name__ == "__main__":
    unittest.main()
