#!/usr/bin/env python3
"""Contract checks for the encrypted browser-storage candidate wiring."""
import unittest
import sys
import hashlib
import json
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

from system_compose import browser_storage_system

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "experiments/ladybird-native-network-next"))
from storage_runtime_e2e import configure_disposable_vault_disk, resolve_candidate_paths


class BrowserStorageBridgeContractTest(unittest.TestCase):
    def test_disposable_runtime_attaches_a_new_vault_disk_to_mmio_slot_one(self):
        config = {
            "Drive": [],
            "QEMU": {"AdditionalArguments": ["-device loader,file=loader.img,addr=0x70000000,cpu-num=0"]},
        }
        configure_disposable_vault_disk(config, "DISPOSABLE-DRIVE")
        self.assertEqual(config["Drive"], [{
            "Identifier": "DISPOSABLE-DRIVE",
            "ImageName": "blank.img",
            "ImageType": "Disk",
            "Interface": "None",
            "InterfaceVersion": 1,
            "ReadOnly": False,
        }])
        self.assertEqual(
            config["QEMU"]["AdditionalArguments"][-1],
            "-device virtio-blk-device,drive=driveDISPOSABLE-DRIVE,bus=virtio-mmio-bus.1,indirect_desc=off,event_idx=off",
        )

    def test_disposable_runtime_rejects_preexisting_disk_or_block_device(self):
        config = {
            "Drive": [{"ImageName": "saved-data.img"}],
            "QEMU": {"AdditionalArguments": []},
        }
        with self.assertRaisesRegex(RuntimeError, "diskless"):
            configure_disposable_vault_disk(config, "DISPOSABLE-DRIVE")

        config["Drive"] = []
        config["QEMU"]["AdditionalArguments"] = ["-device virtio-blk-device,drive=saved"]
        with self.assertRaisesRegex(RuntimeError, "already includes"):
            configure_disposable_vault_disk(config, "DISPOSABLE-DRIVE")

    def test_runtime_accepts_only_manifest_verified_disposable_artifacts(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            template = root / "config.plist"
            template.write_bytes(b"fixture")
            loader = root / "loader.img"
            loader.write_bytes(b"loader bytes")
            manifest = root / "storage-candidate.json"
            data = {
                "profile": "ladybird-vault-backed-browser-storage-candidate",
                "saved_data_used": False,
                "regular_vm_touched": False,
                "pixel_wifi_touched": False,
                "artifacts": {"utm/loader.img": hashlib.sha256(loader.read_bytes()).hexdigest()},
                "disposable_utm": {"template": str(template), "loader": str(loader)},
            }
            manifest.write_text(json.dumps(data))
            self.assertEqual(
                resolve_candidate_paths(manifest, None, None),
                (template.resolve(), loader.resolve()),
            )

            loader.write_bytes(b"changed loader")
            with self.assertRaisesRegex(RuntimeError, "digest"):
                resolve_candidate_paths(manifest, None, None)

            loader.write_bytes(b"loader bytes")
            data["saved_data_used"] = True
            manifest.write_text(json.dumps(data))
            with self.assertRaisesRegex(RuntimeError, "saved_data_used=false"):
                resolve_candidate_paths(manifest, None, None)

    def test_current_storage_profile_emits_a_shared_desktop_mobile_package_stage(self):
        builder = (ROOT / "experiments/ladybird-native-sites/storage_profile.py").read_text()
        desktop_runner = (ROOT / "tests/desktop_apps_utm.py").read_text()
        mobile_builder = (ROOT / "experiments/mobile-browser/build.py").read_text()
        self.assertIn('parser.add_argument("--output"', builder)
        self.assertIn('"browser-storage-build.json"', builder)
        self.assertIn('"ladybird_mobile_storage.elf"', builder)
        self.assertIn('"key": "storage-test-only"', builder)
        self.assertIn("experiments/ladybird-native-sites/storage_profile.py", desktop_runner)
        self.assertNotIn("ROOT/'experiments/ladybird-native-network-next/cookie_js_prepare.py')],cwd=ROOT,env=storage_env", desktop_runner)
        self.assertIn("storage_profile.py", mobile_builder)
        self.assertIn("ladybird_mobile_storage.elf", mobile_builder)

    def test_browser_transfer_page_has_a_patchable_symbol_in_browser_and_vault(self):
        system = ET.fromstring(browser_storage_system())
        for name in ("ladybird_web", "vault"):
            mapping = system.find(
                f"protection_domain[@name='{name}']/map[@mr='browser_transfer']"
            )
            self.assertIsNotNone(mapping)
            self.assertEqual(mapping.get("setvar_vaddr"), "browser_transfer")

    def test_encrypted_candidate_uses_vault_rpc_and_propagates_write_failure(self):
        source = (ROOT / "experiments/ladybird-native-network-next/cookie_js_prepare.py").read_text()
        adapter = (ROOT / "experiments/ladybird-native-network-next/browser_storage_adapter.inc").read_text()
        rpc = (ROOT / "experiments/ladybird-native-network-next/browser_storage_rpc.cpp").read_text()
        self.assertIn("LADYBIRD_ENCRYPTED_STORAGE_CANDIDATE", source)
        self.assertIn("browser_storage_commit_snapshot", adapter)
        self.assertIn("REQUEST_BEGIN", rpc)
        self.assertIn("StorageOperationError::QuotaExceededError", adapter)
        self.assertIn("browser_storage_system()", source)

    def test_runtime_probe_uses_upstream_javascript_storage_api_and_origin(self):
        source = (ROOT / "experiments/ladybird-native-network-next/cookie_js_prepare.py").read_text()
        self.assertIn("evaluate_storage_probe", source)
        self.assertIn("window.localStorage", source)
        self.assertIn("https://storage.nexatrode.test", source)
        self.assertIn("https://other.storage.nexatrode.test", source)
        self.assertIn("BROWSER_STORAGE|JS-STORED|localStorage", source)
        self.assertIn("BROWSER_STORAGE|JS-RECOVERED|localStorage", source)
        self.assertIn("BROWSER_STORAGE|JS-ISOLATED|localStorage", source)

    def test_encrypted_profile_serializes_upstream_cookie_records_separately(self):
        adapter = (ROOT / "experiments/ladybird-native-network-next/browser_storage_adapter.inc").read_text()
        source = (ROOT / "experiments/ladybird-native-network-next/cookie_js_prepare.py").read_text()
        self.assertIn("'N', 'X', 'B', 'P', '0', '0', '0', '1'", adapter)
        self.assertIn("cookie.persistent", adapter)
        self.assertIn("session_jar().update_cookie", adapter)
        self.assertIn("commit_browser_profile", adapter)
        self.assertIn("LADYBIRD_ENCRYPTED_STORAGE_CANDIDATE", source)

    def test_runtime_probe_checks_persistent_cookie_recovery_and_session_cookie_eviction(self):
        source = (ROOT / "experiments/ladybird-native-network-next/cookie_js_prepare.py").read_text()
        self.assertIn("document.cookie", source)
        self.assertIn("Max-Age=86400", source)
        self.assertIn("BROWSER_STORAGE|JS-COOKIE-STORED", source)
        self.assertIn("BROWSER_STORAGE|JS-COOKIE-RECOVERED", source)
        self.assertIn("BROWSER_STORAGE|JS-SESSION-EVICTED", source)

    def test_runtime_probe_checks_quota_error_and_atomic_local_storage_rejection(self):
        source = (ROOT / "experiments/ladybird-native-network-next/cookie_js_prepare.py").read_text()
        self.assertIn("QuotaExceededError", source)
        self.assertIn("quota-probe", source)
        self.assertIn("x'.repeat(262144)", source)
        self.assertIn("BROWSER_STORAGE|JS-QUOTA-ATOMIC", source)

    def test_cold_boot_runner_requires_atomic_quota_result_before_and_after_restart(self):
        runtime = (ROOT / "experiments/ladybird-native-network-next/storage_runtime_e2e.py").read_text()
        self.assertEqual(runtime.count('"BROWSER_STORAGE|JS-QUOTA-ATOMIC"'), 4)
        self.assertIn("oversized localStorage write did not fail atomically with quota error", runtime)
        self.assertIn("second-boot quota rejection changed recovered localStorage", runtime)

    def test_cookie_only_requests_load_and_commit_the_encrypted_profile(self):
        build = (ROOT / "experiments/ladybird-native-sites/storage_profile.py").read_text()
        adapter = (ROOT / "experiments/ladybird-native-network-next/browser_storage_adapter.inc").read_text()
        self.assertIn("ensure_browser_profile_loaded()", build)
        self.assertIn(r'persist_cookie_profile(\"cookie-update\")', build)
        self.assertIn("COOKIE-LOAD-FAILED|source=http-request", build)
        self.assertIn("COOKIE-COMMIT-FAILED|source=%s", adapter)
        self.assertIn("commit_browser_profile(local_storage_by_origin)", adapter)

    def test_cookie_only_probe_never_touches_localstorage_and_checks_reboot_send(self):
        build = (ROOT / "experiments/ladybird-native-sites/storage_profile.py").read_text()
        runtime = (ROOT / "experiments/ladybird-native-network-next/storage_runtime_e2e.py").read_text()
        fixture = (ROOT / "experiments/ladybird-native-network-next/net_fixture_server.py").read_text()
        self.assertIn("--cookie-only", build)
        self.assertIn("document.cookie.includes('vaultpersistent=one')", build)
        self.assertIn("cookie-vault-persist-first.html", build)
        cookie_probe = build.split('if cookie_only:', 1)[1].split('fetch_call =', 1)[0]
        self.assertNotIn("localStorage", cookie_probe)
        self.assertIn("args.cookie_only", runtime)
        self.assertIn("expected one cookie-only request per boot", runtime)
        self.assertIn("cookie_vault_first_served", fixture)

    def test_encrypted_candidate_rebuilds_vault_with_matching_opt_in_features(self):
        source = (ROOT / "experiments/ladybird-native-network-next/cookie_js_prepare.py").read_text()
        self.assertIn("build_browser_storage_vault", source)
        self.assertIn("utm-browser-storage-failure-test", source)
        self.assertIn("--update-section", source)
        self.assertIn("blk_client_vault.data", source)

    def test_cookie_profile_commit_failures_are_visible_in_runtime_diagnostics(self):
        source = (ROOT / "experiments/ladybird-native-network-next/cookie_js_prepare.py").read_text()
        self.assertIn("persist_cookie_profile", source)
        self.assertNotIn("(void)commit_browser_profile();", source)
        self.assertIn("BROWSER_STORAGE|COOKIE-COMMIT-FAILED", source)
        self.assertIn('persist_cookie_profile("javascript")', source)
        self.assertIn('persist_cookie_profile("http-response")', source)

    def test_disposable_vault_can_fail_one_cookie_commit_begin_once(self):
        cargo = (ROOT / "rust/Cargo.toml").read_text()
        protocol = (ROOT / "rust/src/vault_protocol.rs").read_text()
        vault = (ROOT / "rust/src/vault_disk.rs").read_text()
        rpc = (ROOT / "experiments/ladybird-native-network-next/browser_storage_rpc.cpp").read_text()
        build = (ROOT / "experiments/ladybird-native-network-next/cookie_js_prepare.py").read_text()
        probe = (ROOT / "experiments/ladybird-native-network-next/cookie_js_prepare.py").read_text()
        self.assertIn("utm-browser-storage-failure-test = [\"utm-browser-storage\"]", cargo)
        self.assertIn("REQUEST_BROWSER_STORAGE_TEST_FAIL_NEXT_BEGIN", protocol)
        self.assertIn("browser_fail_next_begin", vault)
        self.assertIn("REQUEST_BROWSER_STORAGE_TEST_FAIL_NEXT_BEGIN", rpc)
        self.assertIn("LADYBIRD_ENCRYPTED_STORAGE_FAILURE_TEST", build)
        self.assertIn("LADYBIRD_BROWSER_STORAGE_DISPOSABLE_DIR", build)
        self.assertIn("nxfailed=one", probe)
        runtime = (ROOT / "experiments/ladybird-native-network-next/storage_runtime_e2e.py").read_text()
        self.assertIn("BROWSER_STORAGE|COOKIE-COMMIT-FAILED|source=javascript", runtime)
        self.assertIn("BROWSER_STORAGE|JS-FAILURE-WRITE-RECOVERED", runtime)

    def test_disposable_cold_boot_rejects_a_corrupt_visible_browser_record(self):
        build = (ROOT / "experiments/ladybird-native-network-next/cookie_js_prepare.py").read_text()
        rpc = (ROOT / "experiments/ladybird-native-network-next/browser_storage_rpc.cpp").read_text()
        runner = (ROOT / "experiments/ladybird-native-network-next/storage_runtime_e2e.py").read_text()
        self.assertIn("LADYBIRD_ENCRYPTED_STORAGE_CORRUPTION_TEST", build)
        self.assertIn("browser_storage_test_profile_is_rejected_on_corruption", rpc)
        self.assertIn("corrupt_first_browser_record", runner)
        self.assertIn("BROWSER_STORAGE|CORRUPTION-REJECTED|visible-log", runner)
        self.assertIn("PROFILE-LOAD-FAILED|source=vault", rpc)
        adapter = (ROOT / "experiments/ladybird-native-network-next/browser_storage_adapter.inc").read_text()
        self.assertIn("BROWSER_STORAGE|PROFILE-LOAD-FAILED|source=vault", adapter)

    def test_cold_boot_runtime_proves_https_response_cookie_recovery(self):
        fixture = (ROOT / "experiments/ladybird-native-network-next/net_fixture_server.py").read_text()
        runner = (ROOT / "experiments/ladybird-native-network-next/storage_runtime_e2e.py").read_text()
        self.assertIn("/cookie-vault-persist-first.html", fixture)
        self.assertIn("/cookie-vault-origin.html", fixture)
        self.assertIn("/cookie-vault-persist-second.html", fixture)
        self.assertIn("vaultpersistent=one; Path=/; Max-Age=86400; Secure", fixture)
        self.assertIn("vaultsession=one; Path=/; Secure", fixture)
        self.assertIn("vaultpersistent=one", fixture)
        self.assertIn("vaultsession=", fixture)
        self.assertIn('"vault_persistent"', runner)
        self.assertIn('"vault_session"', runner)
        self.assertIn(r"NHTTPS\|CHECK\|storage-cookie-first\|ok=1", runner)
        self.assertIn(r"NHTTPS\|CHECK\|storage-cookie-origin\|ok=1", runner)
        self.assertIn(r"NHTTPS\|CHECK\|storage-cookie-second\|ok=1", runner)


if __name__ == "__main__":
    unittest.main()
