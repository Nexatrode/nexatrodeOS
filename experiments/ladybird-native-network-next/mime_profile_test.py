#!/usr/bin/env python3
"""Guard the successor's use of upstream MIME parsing at every byte consumer."""
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
STAGE = ROOT / "build/ladybird-native-network-next"


class UpstreamMimeProfileTests(unittest.TestCase):
    def assert_uses_upstream_parser(self, filename: str) -> str:
        source = (STAGE / filename).read_text()
        self.assertIn("Fetch::Infrastructure::extract_mime_type", source, filename)
        return source

    def test_navigation_uses_all_content_type_headers(self):
        source = self.assert_uses_upstream_parser("painter.cpp")
        self.assertNotIn('headers.get("Content-Type"sv)', source)
        self.assertIn('||type->essence()!="text/html"sv', source)

    def test_classic_script_uses_upstream_javascript_essence(self):
        source = self.assert_uses_upstream_parser("Scripts.cpp")
        self.assertIn("mime->is_javascript()", source)

    def test_stylesheet_uses_upstream_css_essence(self):
        source = self.assert_uses_upstream_parser("HTMLLinkElement.cpp")
        self.assertIn('mime->essence()!="text/css"sv', source)

    def test_image_uses_upstream_mime_essence(self):
        source = self.assert_uses_upstream_parser("Images.cpp")
        self.assertIn("mime->essence().to_byte_string()", source)


if __name__ == "__main__":
    unittest.main()
