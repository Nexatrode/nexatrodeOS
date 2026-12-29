import importlib.util
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location(
    "build_composer", ROOT / "experiments/desktop-integrated/build_composer.py")
build_composer = importlib.util.module_from_spec(spec)
spec.loader.exec_module(build_composer)


class DesktopComposerCatalogTests(unittest.TestCase):
    def test_mobile_ladybird_storage_session_adds_renderer_and_https_worker(self):
        self.assertEqual(build_composer.mobile_service_names(browser_storage=True), [
            "offline_map", "map_store", "messages_app", "simplex_agent", "photo_reader",
            "photo_worker", "transcript_worker", "native_browser", "browser_https", "image_decoder",
        ])

    def test_mobile_browser_session_preserves_optional_files_picker_order(self):
        self.assertEqual(build_composer.mobile_service_names(files_picker=True, browser_storage=True), [
            "offline_map", "map_store", "files_picker", "messages_app", "simplex_agent",
            "photo_reader", "photo_worker", "transcript_worker", "native_browser", "browser_https", "image_decoder",
        ])

    def test_mobile_ladybird_without_origin_storage_still_locks_decoder(self):
        self.assertEqual(build_composer.mobile_service_names(ladybird=True), [
            "offline_map", "map_store", "messages_app", "simplex_agent", "photo_reader",
            "photo_worker", "transcript_worker", "native_browser", "browser_https", "image_decoder",
        ])

    def test_mobile_worker_joins_the_storage_session_catalog(self):
        normal = build_composer.mobile_service_names(files_picker=True, browser_storage=True)
        self.assertEqual(build_composer.mobile_service_names(
            files_picker=True, browser_storage=True, ladybird_workers=True),
            [*normal, "browser_worker", "browser_worker_2"])
        with self.assertRaisesRegex(ValueError, "requires Ladybird"):
            build_composer.mobile_service_names(ladybird_workers=True)

    def test_ladybird_replaces_netsurf_in_managed_catalog(self):
        self.assertEqual(build_composer.desktop_service_names(ladybird=True), [
            "chat_ui", "messages_app", "simplex_agent", "transcript_worker",
            "photo_reader", "photo_worker", "wallet_ui", "wallet_app",
            "scan_worker", "wallet_scan_1", "wallet_scan_2", "wallet_scan_3",
            "ladybird_web", "browser_https", "image_decoder",
        ])

    def test_default_catalog_keeps_netsurf_and_optional_files(self):
        names = build_composer.desktop_service_names(files_picker=True)
        self.assertEqual(names[-3:], ["native_browser", "browser_https", "files_picker"])

    def test_ladybird_and_netsurf_are_never_both_managed(self):
        names = build_composer.desktop_service_names(ladybird=True)
        self.assertNotIn("native_browser", names)
        self.assertNotIn("netsurf", names)


if __name__ == "__main__":
    unittest.main()
