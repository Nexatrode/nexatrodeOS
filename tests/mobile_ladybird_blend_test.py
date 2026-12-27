import importlib.util
import os
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
sys.path.insert(0, str(ROOT / "experiments/ladybird-native-sites"))
import mobile_browser_utm
import fixture_server


class MobileLadybirdBlendTests(unittest.TestCase):
    def test_phone_fixture_positions_blend_overlaps_inside_360_css_pixels(self):
        with patch.dict(os.environ, {"LADYBIRD_SITE_DISPLAYLIST_GRADIENT_CANDIDATE": "1"}):
            content = fixture_server.routes()
        html = content["/displaylist-gradient.html"][1]
        self.assertIn(b"@media(max-width:360px){#blend-under,#blend-over{left:10px;top:5px}#filter-backdrop-under{left:0}#filter-backdrop{left:40px}#filter-blur{left:10px}#filter-blur-chain{left:80px}#filter-drop-shadow{left:10px}#filter-shadow-chain{left:80px}}", html)
        self.assertIn(b"mix-blend-mode:difference", html)
        self.assertIn(b"filter:invert(1) grayscale(1)", html)
        self.assertIn(b"<div id=\"filter-chain\"></div>", html)
        self.assertIn(b"filter:blur(4px)", html)
        self.assertIn(b"filter:invert(1) blur(4px)", html)
        self.assertIn(b"<div id=\"filter-blur-chain\"></div>", html)
        self.assertIn(b"filter:drop-shadow(6px 4px 3px #00ff00)", html)
        self.assertIn(b"filter:invert(1) drop-shadow(6px 4px 3px #ff00ff)", html)
        self.assertIn(b"text-shadow:0 0 5px #ff00ff", html)
        self.assertIn(b"<p id=\"filter-text-shadow\">Nexa</p>", html)

    def test_native_layout_keeps_upstream_css_filter_adapter(self):
        source = (ROOT / "experiments/ladybird-native-layout/build.py").read_text()
        self.assertIn("PaintableBox CSS URL filter adapter did not match upstream source", source)
        self.assertNotIn("VERIFY(computed_filter.filters().is_empty())", source)

    def test_mobile_utm_requires_computed_blend_raster_and_scanout_pixels(self):
        source = (ROOT / "tests/mobile_ladybird_input.py").read_text()
        for contract in (
            "LADYBIRD_MOBILE_BLEND_ONLY",
            "NATIVE_STYLE\\|mix-blend-mode\\|value=",
            "mix-blend-mode-difference|value=10",
            "mobile CSS filter:invert(), grayscale() and composed color-filter chains reach upstream effects",
            "blend-contexts=accepted",
            "layers=(\\d+)",
            "multiply_black_scanout_pixels",
            "difference_magenta_scanout_pixels",
            "invert_cyan_scanout_pixels",
            "grayscale_scanout_pixels",
            "composed_invert_grayscale_scanout_pixels",
            "blur_red_halo_scanout_pixels",
            "blur_cyan_halo_scanout_pixels",
            "drop_shadow_green_halo_scanout_pixels",
            "drop_shadow_magenta_halo_scanout_pixels",
            "text_shadow_magenta_scanout_pixels",
            "text-shadows=accepted",
            "filter-contexts=accepted",
            "assert black_pixels >= 500",
        ):
            self.assertIn(contract, source)

    def test_runner_limits_blend_probe_to_the_controlled_routes(self):
        self.assertIn("LADYBIRD_MOBILE_BLEND_ONLY", mobile_browser_utm.FOCUSED_LADYBIRD_ENV)
        self.assertEqual(
            mobile_browser_utm.expected_fixture_paths(
                {"LADYBIRD_MOBILE_BLEND_ONLY": "1"}, {"ladybird": True}
            ),
            ("/displaylist-gradient.html", "/vector-stroke.svg"),
        )

    def test_reusable_mobile_probe_wrapper_records_blend_evidence(self):
        path = ROOT / "experiments/ladybird-native-sites/mobile_textarea_pointer_utm.py"
        source = path.read_text()
        self.assertIn("--blend-only", source)
        self.assertIn("ladybird-native-mobile-blend-verification.json", source)
        self.assertIn("ladybird-mobile-current-20261218-effects", source)


if __name__ == "__main__":
    unittest.main()
