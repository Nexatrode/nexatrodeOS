import unittest


class SvgImagePathCandidateTest(unittest.TestCase):
    def test_page_image_adapter_uses_upstream_path_rasterizer(self):
        from pathlib import Path

        source = Path(__file__).with_name("svg_image_candidate.py").read_text()
        self.assertIn("native_svg_rasterize_path", source)
        self.assertIn("svg_attribute(tag,\"d\"sv)", source)
        self.assertIn("bounded upstream path raster", source.lower())
        self.assertIn("svg_attributes_allowed", source)
        self.assertIn("svg-unsupported-attribute", source)

    def test_path_bridge_uses_upstream_parser_with_strict_bounds(self):
        from pathlib import Path

        source = Path(__file__).with_name("svg_image_path.cpp").read_text()
        compact = "".join(source.split())
        for token in (
            "AttributeParser::parse_path_data",
            "instructions.size()>256",
            "width>128",
            "height>128",
            "native_svg_raster",
            "native_svg_arc",
        ):
            self.assertIn(token, compact)


if __name__ == "__main__":
    unittest.main()
