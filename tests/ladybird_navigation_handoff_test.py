import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


class LadybirdNavigationHandoffTest(unittest.TestCase):
    def test_upstream_committed_document_is_adopted_by_native_painter(self):
        page_profile = (ROOT / "experiments/ladybird-native-sites/prepare.py").read_text()
        window_host = (ROOT / "experiments/ladybird-native-sites/window_host.cpp").read_text()
        painter = (ROOT / "experiments/ladybird-native-sites/painter.cpp").read_text()

        self.assertIn("set_active_document_callback", page_profile)
        self.assertIn("set_new_document_callback", page_profile)
        self.assertIn("page_did_create_new_document", page_profile)
        self.assertIn("page_did_change_active_document_in_top_level_browsing_context", page_profile)
        self.assertIn("set_active_document_callback(&active_document_changed)", window_host)
        self.assertIn("set_new_document_callback(&new_document_created)", window_host)
        self.assertIn("GC::Ptr<Web::DOM::Document> current_document()", page_profile)
        parser_bridge = (ROOT / "experiments/ladybird-native-sites/upstream_parser_bridge.cpp").read_text()
        self.assertIn("NativeScripts::parser_finished(*doc)", parser_bridge)
        self.assertIn("adopt_committed_document()", painter)
        self.assertIn("NativeWindow::current_document()", painter)
        self.assertIn("committed_url", painter)
        stop_loading = painter.split("static void stop_loading()", 1)[1].split("static void reload()", 1)[0]
        self.assertIn("upstream_navigation_pending=false", stop_loading)
        compose = (ROOT / "experiments/ladybird-native-sites/compose.py").read_text()
        self.assertIn("STAGE/'headless_page.h'", compose)
        self.assertIn("STAGE/'window_host.h'", compose)

if __name__ == "__main__":
    unittest.main()
