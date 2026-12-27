import unittest
from pathlib import Path
import tempfile
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import svg_fixture_assets


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


class SvgImageIntegrationTest(unittest.TestCase):
    def test_build_has_a_shared_desktop_mobile_svg_path_candidate(self):
        source = (HERE / "build.py").read_text()
        self.assertIn("LADYBIRD_NATIVE_SVG_IMAGES_CANDIDATE", source)
        self.assertIn("SVGImagePath", source)
        self.assertIn("svg_image_candidate", source)
        self.assertIn("desktop_link=link.copy()", source)
        self.assertIn("mobile_link=link.copy()", source)

    def test_rust_candidate_uses_the_pinned_no_std_rasterizer(self):
        source = (HERE / "rust_build.py").read_text()
        self.assertIn("LADYBIRD_NATIVE_SVG_IMAGES_CANDIDATE", source)
        self.assertIn("tiny-skia", source)
        self.assertIn("svg_raster_native.rs", source)

    def test_svg_candidate_stays_bounded_and_rejects_active_content(self):
        candidate = ROOT / "experiments/ladybird-native-network-next/svg_image_candidate.py"
        path = ROOT / "experiments/ladybird-native-network-next/svg_image_path.cpp"
        self.assertIn("bounded upstream path raster", candidate.read_text().lower())
        self.assertIn('path_color.value()!=0', candidate.read_text())
        path_source = path.read_text()
        self.assertIn("AttributeParser::parse_path_data", path_source)
        self.assertIn("width > 128", path_source)
        self.assertIn("instructions.size() > 256", path_source)

    def test_packaged_svg_fixture_is_added_only_by_candidate_build(self):
        source = (HERE / "build.py").read_text()
        self.assertIn("svg_fixture_assets.add_fixture", source)
        self.assertIn('image/svg+xml"sv', source)

    def test_fixture_asset_has_svg_mime_and_is_idempotent(self):
        with tempfile.TemporaryDirectory() as directory:
            stage = Path(directory)
            (stage / "Assets.cpp").write_text(
                'Asset const assets[]={\n{"resource://demo/a.png"sv,"image/png"sv,{a0,sizeof(a0)}},\n};\n'
                'size_t const asset_count=sizeof(assets)/sizeof(assets[0]);\n'
            )
            svg_fixture_assets.add_fixture(stage)
            svg_fixture_assets.add_fixture(stage)
            output = (stage / "Assets.cpp").read_text()
            self.assertEqual(output.count("/vector.svg"), 1)
            self.assertIn('"image/svg+xml"sv', output)
            manifest = (stage / "assets-manifest.json").read_text()
            self.assertIn('"vector.svg"', manifest)

    def test_svg_trial_exercises_native_decode_and_raster_load(self):
        checks = (HERE / "image_checks.inc").read_text()
        self.assertIn("image_trial==28", checks)
        self.assertIn("svg-path-image-load", checks)
        self.assertIn("VERIFY(image_trial<=28)", (HERE / "painter.cpp").read_text())
        self.assertIn("a.image_start<=28", (HERE / "utm.py").read_text())
        exercise = (HERE / "exercise.py").read_text()
        self.assertIn("svg_image_trial", exercise)
        self.assertIn("svg\\+xml", exercise)

    def test_svg_bytes_bypass_the_png_jpeg_only_worker(self):
        source = (ROOT / "experiments/ladybird-native-images/images.cpp").read_text()
        self.assertIn('if(load->mime=="image/svg+xml"sv)', source)
        self.assertIn('decode(document->realm(),load->mime,ReadonlyBytes{load->body.data(),load->body.size()})', source)


if __name__ == "__main__":
    unittest.main()
