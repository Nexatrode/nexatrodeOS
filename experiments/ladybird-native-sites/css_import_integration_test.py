#!/usr/bin/env python3
# SPDX-License-Identifier: BSD-2-Clause
import unittest

from fixture_server import routes


class CSSImportIntegrationTest(unittest.TestCase):
    def test_fixture_exercises_nested_import_and_cap_boundary(self):
        content = routes()
        self.assertIn("/css-import-bounded.html", content)
        self.assertIn("/css-import-child.css", content)
        for depth in range(1, 11):
            self.assertIn(f"/css-import-depth-{depth}.css", content)
        self.assertIn(b"css-import-nested-upstream", content["/css-import-bounded.html"][1])
        self.assertIn(b"css-import-depth-eight-allowed", content["/css-import-bounded.html"][1])
        self.assertIn(b'@import url("/css-import-depth-10.css")', content["/css-import-depth-9.css"][1])

    def test_runner_checks_limit_is_enabled_in_focused_mode(self):
        from pathlib import Path

        source = Path(__file__).with_name("exercise.py").read_text()
        self.assertIn("LADYBIRD_SITE_CSS_IMPORT_ONLY", source)
        self.assertIn("'/css-import-depth-10.css' not in paths", source)

    def test_quirks_mime_exception_is_covered_for_same_and_cross_origin(self):
        content = routes(18445, 18446)
        self.assertNotIn(b"<!doctype", content["/css-import-quirks.html"][1].lower())
        self.assertIn(b"css-import-quirks-same-origin-exception", content["/css-import-quirks.html"][1])
        cross = content["/css-import-cross-origin-quirks.html"][1]
        self.assertIn(b"https://10.0.2.2:18446/css-import-not-css.css", cross)
        self.assertIn(b"css-import-quirks-cross-origin-rejected", cross)

    def test_webfont_fixture_uses_upstream_font_set_and_tracked_asset(self):
        from pathlib import Path

        content = routes(18445, 18446)
        self.assertIn(b"const fonts=document.fonts", content["/webfont.html"][1])
        self.assertIn(b"fonts.load('40px NexaRemoteRoboto'", content["/webfont.html"][1])
        self.assertIn(b"faces.length>0", content["/webfont.html"][1])
        self.assertEqual(content["/roboto-webfont.ttf"][0], "font/ttf")
        self.assertEqual(content["/roboto-webfont.ttf"][1][:4], b"\x00\x01\x00\x00")
        self.assertIn("LADYBIRD_SITE_WEBFONT_ONLY", Path(__file__).with_name("exercise.py").read_text())


if __name__ == "__main__":
    unittest.main()
