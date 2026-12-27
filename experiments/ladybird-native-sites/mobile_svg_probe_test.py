import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
from fixture_server import routes


class MobileSvgProbeTests(unittest.TestCase):
    def test_https_fixture_exposes_a_bounded_svg_image_page(self):
        content = routes()
        self.assertIn('/svg-image.html', content)
        self.assertIn('/vector.svg', content)
        html_type, html = content['/svg-image.html']
        svg_type, svg = content['/vector.svg']
        self.assertEqual(html_type, 'text/html')
        self.assertEqual(svg_type, 'image/svg+xml')
        self.assertIn(b"__httpsCheck('svg-image-load'", html)
        self.assertIn(b'<path', svg)
        self.assertIn(b"stroke='#ff00ff'", svg)
        self.assertLessEqual(len(svg), 4096)

    def test_mobile_utm_harness_requires_svg_decode_and_image_load(self):
        source = (ROOT / 'tests/mobile_ladybird_input.py').read_text()
        self.assertIn('LADYBIRD_MOBILE_SVG_IMAGE_ONLY', source)
        self.assertIn('/svg-image.html', source)
        self.assertIn('svg-image-load', source)
        self.assertIn('mobile native SVG rasterization', source)
        self.assertIn('stroked path in final scanout', source)
        self.assertIn('magenta_pixels >= 24', source)
        self.assertNotIn('mobile packaged SVG rasterization', source)

    def test_mobile_utm_server_audit_accepts_only_the_svg_probe_routes(self):
        source = (ROOT / 'tests/mobile_browser_utm.py').read_text()
        self.assertIn('LADYBIRD_MOBILE_SVG_IMAGE_ONLY', source)
        self.assertIn("('/svg-image.html','/vector.svg')", source)

    def test_mobile_path_gradient_probe_has_a_scanout_check_and_exact_route(self):
        runner = (ROOT / 'tests/mobile_browser_utm.py').read_text()
        input_source = (ROOT / 'tests/mobile_ladybird_input.py').read_text()
        self.assertIn('LADYBIRD_MOBILE_PATH_GRADIENT_ONLY', runner)
        self.assertIn("('/path-fill-gradient.html',)", runner)
        self.assertIn('svg_path_gradient_red_pixels', input_source)
        self.assertIn('svg_path_gradient_blue_pixels', input_source)

    def test_mobile_manifest_enables_runtime_display_list_verification(self):
        builder = (ROOT / 'experiments/mobile-browser/build.py').read_text()
        composer = (ROOT / 'experiments/ladybird-native-sites/compose.py').read_text()
        runner = (ROOT / 'tests/mobile_browser_utm.py').read_text()
        self.assertIn("upstream_displaylist_candidate=bool(build_mode.get('upstream_displaylist_candidate',False))", composer)
        self.assertIn("upstream_displaylist_candidate=bool(ladybird_manifest.get('upstream_displaylist_candidate',False))", builder)
        self.assertIn('upstream_displaylist_candidate=upstream_displaylist_candidate', builder)
        self.assertIn("if m.get('upstream_displaylist_candidate'):", runner)
        self.assertIn('mobile display-list candidate never queued paint commands', runner)


if __name__ == '__main__':
    unittest.main()
