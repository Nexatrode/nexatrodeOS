# SPDX-License-Identifier: BSD-2-Clause
import unittest
from fixture_server import routes


class LegacyFocusFixture(unittest.TestCase):
    def test_inherited_flex_routes_remain_available(self):
        content = routes(443)
        self.assertIn('/flex-row.html', content)
        self.assertIn('/flex-controls.html', content)
        self.assertIn('/controls-default.html', content)
        self.assertIn('/selection-api.html', content)
        self.assertIn('/globals-inline.html', content)
        self.assertIn('/inline-scripts.html', content)
        self.assertIn('/blocking-core.html', content)
        self.assertIn('/completion-core.html', content)

    def test_legacy_focus_pages_set_the_expected_append_caret(self):
        content = routes(443)
        for path in ('/focus.html', '/focus-single.html'):
            with self.subTest(path=path):
                body = content[path][1]
                self.assertEqual(body.count(b"document.addEventListener('focusin'"), 1)
                self.assertIn(b'e.target.setSelectionRange(n,n)', body)


if __name__ == '__main__':
    unittest.main()
