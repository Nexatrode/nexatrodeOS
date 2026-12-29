import unittest
from pathlib import Path
import sys
import xml.etree.ElementTree as ET
import importlib.util

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
spec = importlib.util.spec_from_file_location(
    "mobile_browser_storage", ROOT / "experiments/mobile-browser/browser_storage.py")
browser_storage = importlib.util.module_from_spec(spec)
spec.loader.exec_module(browser_storage)
session_spec = importlib.util.spec_from_file_location(
    "mobile_maps_session", ROOT / "experiments/mobile-browser/maps_session.py")
maps_session = importlib.util.module_from_spec(session_spec)
session_spec.loader.exec_module(maps_session)
utm_spec = importlib.util.spec_from_file_location(
    "mobile_browser_utm", ROOT / "tests/mobile_browser_utm.py")
mobile_browser_utm = importlib.util.module_from_spec(utm_spec)
utm_spec.loader.exec_module(mobile_browser_utm)


class MobileLadybirdStorageContract(unittest.TestCase):
    def test_mobile_vault_dispatch_uses_the_endpoint_paired_by_mobile_loader(self):
        protocol = (ROOT / "rust/src/vault_protocol.rs").read_text()
        build = (ROOT / "experiments/mobile-browser/build.py").read_text()
        self.assertIn(
            '#[cfg(all(feature = "utm-browser-storage", feature = "utm-mobile-browser-storage"))]\npub const BROWSER_APP_CHANNEL: Channel = Channel::new(16);',
            protocol,
        )
        self.assertIn("utm-mobile-browser-storage", build)

    def test_lock_scrub_failure_reports_the_offending_range(self):
        source = (ROOT / "experiments/desktop-simplex/session.h").read_text()
        self.assertIn('line("SIMPLEX_SESSION|ERASURE_FAILED|range=", i);', source)

    def test_locked_mobile_boot_waits_for_os_lock_not_browser_startup(self):
        manifest = {"ladybird": True, "encrypted_browser_storage": True,
                    "maps": True, "maps_os_unlock": True}
        trace = "SLINT FIRST FRAME\nMAPS_LOCK|BOOT_LOCKED\n"
        self.assertTrue(mobile_browser_utm.boot_ready(manifest, trace))
        interleaved = "SLINT UTM FRAME READY 1080x2340\nMAPSSLINT BUBBLES 0\n_LOCK|BOOT_LOCKED\n"
        self.assertTrue(mobile_browser_utm.boot_ready(manifest, interleaved))

    def test_locked_mobile_boot_still_requires_the_lock_screen(self):
        manifest = {"ladybird": True, "encrypted_browser_storage": True,
                    "maps": True, "maps_os_unlock": True}
        self.assertFalse(mobile_browser_utm.boot_ready(
            manifest, "SLINT FIRST FRAME\nBROWSER|READY|interactive-local-forms\n"))

    def test_unlocked_candidate_boot_waits_for_browser_and_storage(self):
        manifest = {"ladybird": True, "encrypted_browser_storage": True,
                    "maps": False, "maps_os_unlock": False}
        self.assertFalse(mobile_browser_utm.boot_ready(manifest, "SLINT FIRST FRAME\n"))
        self.assertTrue(mobile_browser_utm.boot_ready(
            manifest, "SLINT FIRST FRAME\nBROWSER|READY|interactive-local-forms\n"
            "BROWSER_STORAGE|JS-STORED|localStorage\nBROWSER_STORAGE|JS-ISOLATED|localStorage\n"
            "BROWSER_STORAGE|JS-QUOTA-ATOMIC\nBROWSER_STORAGE|JS-COOKIE-ISOLATED|origin\n"
            "BROWSER_STORAGE|JS-COOKIE-STORED\n"))
        self.assertFalse(mobile_browser_utm.boot_ready(
            manifest, "SLINT FIRST FRAME\nBROWSER|READY|interactive-local-forms\n"
            "BROWSER_STORAGE|JS-STORED|localStorage\nBROWSER_STORAGE|JS-ISOLATED|localStorage\n"
            "BROWSER_STORAGE|JS-QUOTA-ATOMIC\nBROWSER_STORAGE|JS-COOKIE-ISOLATED|origin\n"))
        recovered = ("SLINT FIRST FRAME\nBROWSER|READY|interactive-local-forms\n"
                     "BROWSER_STORAGE|JS-RECOVERED|localStorage\nBROWSER_STORAGE|JS-ISOLATED|localStorage\n"
                     "BROWSER_STORAGE|JS-QUOTA-ATOMIC\nBROWSER_STORAGE|JS-COOKIE-ISOLATED|origin\n"
                     "BROWSER_STORAGE|JS-COOKIE-RECOVERED\nBROWSER_STORAGE|JS-SESSION-EVICTED\n")
        self.assertTrue(mobile_browser_utm.boot_ready(manifest, recovered, reuse=True))
        self.assertFalse(mobile_browser_utm.boot_ready(
            manifest, recovered.replace("BROWSER_STORAGE|JS-SESSION-EVICTED\n", ""), reuse=True))

    def test_browser_lock_recovery_requires_persistent_and_session_cookie_markers(self):
        source = (ROOT / "tests/mobile_maps_session_utm.py").read_text()
        self.assertIn("BROWSER_STORAGE|JS-COOKIE-RECOVERED", source)
        self.assertIn("BROWSER_STORAGE|JS-SESSION-EVICTED", source)

    def test_native_storage_probe_emits_matching_cookie_lifetime_markers(self):
        source = (ROOT / "experiments/ladybird-native-network-next/cookie_js_prepare.py").read_text()
        self.assertIn('printf(had_persistent_cookie?"BROWSER_STORAGE|JS-COOKIE-RECOVERED', source)
        self.assertIn('printf("BROWSER_STORAGE|JS-SESSION-EVICTED', source)
        self.assertIn('document.cookie.includes(\'nxpersist=one\')', source)
        self.assertIn('!evaluate_storage_probe(*active_document,"document.cookie.includes(\'nxsession=\')', source)
    def test_os_locked_browser_and_https_worker_join_the_scrubbed_session(self):
        domains = {name: object() for name in
                   ("offline_map", "map_store", "native_browser", "browser_https")}
        members = maps_session.session_members(domains, include_browser_storage=True)
        self.assertEqual(members, ("offline_map", "map_store", "native_browser", "browser_https"))

    def test_mobile_os_lock_supervises_simplex_agent_and_workers_with_browser(self):
        simplex = ("messages_app", "simplex_agent", "photo_reader", "photo_worker", "transcript_worker")
        domains = {name: object() for name in
                   ("offline_map", "map_store", "files_picker", *simplex,
                    "native_browser", "browser_https")}
        members = maps_session.session_members(domains, include_browser_storage=True)
        self.assertEqual(members, ("offline_map", "map_store", "files_picker", *simplex,
                                   "native_browser", "browser_https"))

    def test_mobile_os_lock_supervises_dedicated_ladybird_worker_memory(self):
        domains = {name: object() for name in
                   ("offline_map", "map_store", "native_browser", "browser_https",
                    "image_decoder", "browser_worker", "browser_worker_2")}
        members = maps_session.session_members(domains, include_browser_storage=False)
        self.assertEqual(members, ("offline_map", "map_store", "native_browser",
                                   "browser_https", "image_decoder", "browser_worker", "browser_worker_2"))

    def test_scrub_ranges_include_writable_pages_but_skip_readonly_rtc(self):
        domains = {}
        for name, mappings in {
            "native_browser": (("browser_heap", "rw"), ("browser_transfer", "rw")),
            "browser_https": (("browser_response", "rw"), ("browser_transfer", "rw"), ("rtc", "r")),
        }.items():
            domain = ET.Element("protection_domain", name=name)
            for region, permissions in mappings:
                ET.SubElement(domain, "map", mr=region, perms=permissions)
            domains[name] = domain
        self.assertEqual(maps_session.owned_regions(domains, ("native_browser", "browser_https")),
                         {"browser_heap", "browser_transfer", "browser_response"})

    def test_lock_rejects_a_private_browser_page_missing_from_scrub_ranges(self):
        aliases = {"browser_transfer": (0x3000000000, 4096)}
        maps_session.validate_scrub_coverage(aliases, [(0x3000000000, 4096)])
        with self.assertRaisesRegex(ValueError, "browser_transfer"):
            maps_session.validate_scrub_coverage(aliases, [])

    def test_browser_is_scrubbed_with_maps_even_without_persistent_storage(self):
        domains = {name: object() for name in
                   ("offline_map", "map_store", "native_browser", "browser_https")}
        members = maps_session.session_members(domains, include_browser_storage=False)
        self.assertEqual(members, ("offline_map", "map_store", "native_browser", "browser_https"))

    def test_mobile_builder_has_explicit_encrypted_storage_profile(self):
        source = (ROOT / "experiments/mobile-browser/build.py").read_text()
        self.assertIn("--browser-storage", source)
        self.assertIn("utm-mobile-browser-storage", source)
        self.assertIn('utm-mobile-browser-storage = ["utm-browser-storage"]',
                      (ROOT / "rust/Cargo.toml").read_text())
        self.assertIn("browser_storage_adapter.inc", source)

    def test_browser_storage_authority_is_a_separate_transfer_page(self):
        root = ET.fromstring("""<system>
          <memory_region name="browser_heap" size="0x200000" />
          <memory_region name="wallet" size="0x1000" />
          <memory_region name="chat" size="0x1000" />
          <protection_domain name="native_browser">
            <map mr="browser_heap" vaddr="0x64000000" perms="rw" />
          </protection_domain>
          <protection_domain name="vault"><map mr="wallet" vaddr="0x42000000" perms="rw" /></protection_domain>
          <protection_domain name="wallet_app"><map mr="wallet" vaddr="0x43000000" perms="rw" /></protection_domain>
          <protection_domain name="simplex_agent"><map mr="chat" vaddr="0x44000000" perms="rw" /></protection_domain>
          <protection_domain name="messages_app"><map mr="chat" vaddr="0x45000000" perms="rw" /></protection_domain>
        </system>""")

        def region(name, size, **attrs):
            ET.SubElement(root, "memory_region", name=name, size=hex(size), **attrs)

        def mapping(domain, name, address, perms, symbol=None):
            ET.SubElement(domain, "map", mr=name, vaddr=hex(address), perms=perms,
                          **({"setvar_vaddr": symbol} if symbol else {}))

        def channel(left, lid, right, rid, protected):
            item = ET.SubElement(root, "channel")
            ET.SubElement(item, "end", pd=left, id=str(lid), **({"pp": "true", "notify": "false"} if protected else {}))
            ET.SubElement(item, "end", pd=right, id=str(rid), notify="false")

        channel("vault", 11, "simplex_agent", 6, False)
        browser_storage.attach(root, mapping, region, channel)
        browser_storage.validate(root)
        browser = root.find("protection_domain[@name='native_browser']")
        vault = root.find("protection_domain[@name='vault']")
        self.assertEqual(browser.find("map[@mr='browser_transfer']").get("perms"), "rw")
        self.assertEqual(browser.find("map[@mr='browser_transfer']").get("vaddr"), "0x76000000")
        self.assertEqual(vault.find("map[@mr='browser_transfer']").get("perms"), "rw")
        self.assertEqual(root.find("channel/end[@pd='native_browser']").get("id"), "6")
        browser_channel=next(c for c in root.findall("channel") if c.find("end[@pd='native_browser']") is not None)
        self.assertEqual(browser_channel.find("end[@pd='vault']").get("id"), "16")
        endpoints=[(e.get("pd"),e.get("id")) for c in root.findall("channel") for e in c.findall("end")]
        self.assertEqual(len(endpoints),len(set(endpoints)))

    def test_browser_storage_coexists_with_files_picker_and_https_entropy(self):
        root = ET.fromstring("""<system>
          <memory_region name="browser_heap" size="0x200000" />
          <memory_region name="mobile_browser_state" size="0x1000" />
          <memory_region name="https_upload" size="0x4000" />
          <memory_region name="files_vault_transfer" size="0x1000" />
          <protection_domain name="native_browser">
            <map mr="browser_heap" vaddr="0x64000000" perms="rw" />
            <map mr="mobile_browser_state" vaddr="0x74000000" perms="rw" />
            <map mr="https_upload" vaddr="0x75000000" perms="rw" />
          </protection_domain>
          <protection_domain name="browser_https" />
          <protection_domain name="files_picker" />
          <protection_domain name="vault">
            <map mr="files_vault_transfer" vaddr="0x45004000" perms="rw" />
          </protection_domain>
          <channel><end pd="native_browser" id="4" pp="true" notify="false"/><end pd="browser_https" id="4" notify="false"/></channel>
          <channel><end pd="native_browser" id="5" pp="true" notify="false"/><end pd="browser_https" id="5" notify="false"/></channel>
          <channel><end pd="files_picker" id="3" pp="true" notify="false"/><end pd="vault" id="15" notify="false"/></channel>
        </system>""")

        def region(name, size, **attrs):
            ET.SubElement(root, "memory_region", name=name, size=hex(size), **attrs)

        def mapping(domain, name, address, perms, symbol=None):
            ET.SubElement(domain, "map", mr=name, vaddr=hex(address), perms=perms,
                          **({"setvar_vaddr": symbol} if symbol else {}))

        def channel(left, lid, right, rid, protected):
            item = ET.SubElement(root, "channel")
            ET.SubElement(item, "end", pd=left, id=str(lid), **({"pp": "true", "notify": "false"} if protected else {}))
            ET.SubElement(item, "end", pd=right, id=str(rid), notify="false")

        browser_storage.attach(root, mapping, region, channel)
        browser_storage.validate(root)
        endpoints = [(e.get("pd"), e.get("id")) for c in root.findall("channel") for e in c.findall("end")]
        self.assertEqual(len(endpoints), len(set(endpoints)))

    def test_browser_storage_contract_survives_managed_session_nesting(self):
        root=ET.fromstring("""<system>
          <memory_region name="browser_heap" size="0x200000" />
          <memory_region name="browser_transfer" size="0x1000" />
          <memory_region name="wallet" size="0x1000" />
          <memory_region name="chat" size="0x1000" />
          <protection_domain name="native_browser"><map mr="browser_heap" vaddr="0x64000000" perms="rw" /><map mr="browser_transfer" vaddr="0x76000000" perms="rw" /></protection_domain>
          <protection_domain name="vault"><map mr="browser_transfer" vaddr="0x4f100000" perms="rw" /><map mr="wallet" size="0x1000" vaddr="0x42000000" perms="rw" /></protection_domain>
          <protection_domain name="wallet_app"><map mr="wallet" size="0x1000" vaddr="0x43000000" perms="rw" /></protection_domain>
          <protection_domain name="simplex_agent"><map mr="chat" size="0x1000" vaddr="0x44000000" perms="rw" /></protection_domain>
          <protection_domain name="messages_app"><map mr="chat" size="0x1000" vaddr="0x45000000" perms="rw" /></protection_domain>
          <channel><end pd="native_browser" id="6" pp="true"/><end pd="vault" id="16"/></channel>
        </system>""")
        manager=ET.SubElement(root,"protection_domain",name="maps_lock_manager")
        browser=root.find("protection_domain[@name='native_browser']")
        root.remove(browser);manager.append(browser)
        browser_storage.validate(root)

    def test_mobile_storage_uses_an_endpoint_separate_from_https(self):
        ipc = (ROOT / "experiments/ladybird-native-network-next/browser_storage_ipc.c").read_text()
        self.assertIn("#define BROWSER_VAULT_CHANNEL 4", ipc)
        profile = (ROOT / "experiments/ladybird-native-sites/storage_profile.py").read_text()
        self.assertIn('("mobile", 6)', profile)
        self.assertIn("ladybird_mobile_storage.elf", profile)

    def test_mobile_manifest_records_encrypted_storage_scope(self):
        source = (ROOT / "experiments/mobile-browser/build.py").read_text()
        self.assertIn("encrypted_browser_storage", source)
        self.assertIn("saved_data_used=False", source)

    def test_mobile_storage_profile_uses_the_mobile_tcp_worker_artifact(self):
        source = (ROOT / "experiments/mobile-browser/build.py").read_text()
        self.assertIn("https-worker-mobile.elf", source)

    def test_storage_candidate_builds_distinct_desktop_and_mobile_https_workers(self):
        source = (ROOT / "experiments/ladybird-native-network-next/cookie_worker_build.py").read_text()
        self.assertIn("desktop=True", source)
        self.assertIn("private-slot-4", source)
        self.assertIn("https-worker-mobile.elf", source)

    def test_mobile_storage_link_uses_the_matching_https_request_layout(self):
        source = (ROOT / "experiments/ladybird-native-network-next/cookie_js_prepare.py").read_text()
        self.assertIn("current_https_broker = str(ROOT/'build/ladybird-native-sites/HTTPS.o')", source)
        self.assertIn("mobile_replacements[current_https_broker] = str(STAGE/'HTTPS.o')", source)

    def test_mobile_runner_accepts_only_the_matching_storage_profile(self):
        source = (ROOT / "tests/mobile_browser_utm.py").read_text()
        self.assertIn("mobile-ladybird-storage", source)
        self.assertIn("browser_storage", source)

    def test_mobile_browser_does_not_share_chat_or_wallet_storage_maps(self):
        source = (ROOT / "experiments/mobile-browser/build.py").read_text()
        self.assertIn("shared=(set(maps('native_browser'))|set(maps('browser_https')))&set(maps(name))", source)
        self.assertIn("{'browser_transfer'} if browser_storage and name=='vault' else", source)
        self.assertIn("if ladybird_workers and name in WORKER_DOMAINS else set()", source)
        self.assertIn("('vault','wallet_app','simplex_agent','messages_app','image_decoder')+WORKER_DOMAINS", source)

    def test_mobile_session_frame_helpers_parse_embedded_frames_and_merge_spans(self):
        import struct, tempfile
        runner_spec = importlib.util.spec_from_file_location(
            "mobile_maps_session_utm", ROOT / "tests/mobile_maps_session_utm.py")
        runner = importlib.util.module_from_spec(runner_spec)
        runner_spec.loader.exec_module(runner)
        self.assertEqual(
            runner.merge_physical_ranges([(0x80001000, 4096), (0x80000000, 4096), (0x80200000, 0x200000)]),
            [(0x80000000, 8192), (0x80200000, 0x200000)],
        )
        with self.assertRaises(AssertionError):
            runner.merge_physical_ranges([(0x80000000, 8192), (0x80001000, 4096)])
        phdr = struct.pack("<II6Q", runner.PT_SEL4_CAPDL_FRAME_DATA, 4, 0, 0x3134000, 0x3134000, 0x26f8000, 0x26f8000, 4096)
        hdr = struct.pack("<8Q", runner.LOADER_MAGIC_64, 0, 0, 0, 0, 0, 0, 1)
        reg = struct.pack("<4Q", 0x45886000, len(phdr), 0, 1)
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "loader.img"
            p.write_bytes(b"\x00" * 64 + hdr + reg + phdr)
            self.assertEqual(runner.embedded_frame_bytes(p), 0x26f8000)


if __name__ == "__main__":
    unittest.main()
