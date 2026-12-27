#!/usr/bin/env python3
"""Regression checks for the deliberately bounded native font-weight profile."""
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
class NativeFontWeightProfileTests(unittest.TestCase):
    def test_weight_is_admitted_by_author_and_inline_style_profiles(self):
        flex = (HERE / "flex_profile.py").read_text()
        inline = (HERE / "inline_style_profile.py").read_text()
        self.assertIn('TYPOGRAPHY_PROPERTIES = "line-height text-align font-weight font-style".split()', flex)
        self.assertIn('TYPOGRAPHY_PROPERTIES = "line-height text-align font-weight font-style".split()', inline)
        inline = (HERE / "inline_style_profile.py").read_text()
        self.assertIn('for name in TYPOGRAPHY_PROPERTIES + EFFECT_PROPERTIES + BORDER_PROPERTIES', inline)

    def test_native_font_service_routes_real_weight_and_slant_faces(self):
        fonts = (ROOT / "experiments/ladybird-native-layout/native_fonts.cpp").read_text()
        shaping = (ROOT / "experiments/ladybird-native-layout/native_shaping.cpp").read_text()
        raster = (HERE / "raster.c").read_text()
        painter = (HERE / "painter.cpp").read_text()
        self.assertIn("native_roboto_bold_start", fonts)
        self.assertIn("native_roboto_italic_start", fonts)
        self.assertIn("native_roboto_bold_italic_start", fonts)
        self.assertIn("SystemFontProvider", fonts)
        self.assertIn("width != Gfx::FontWidth::Normal", fonts)
        self.assertIn("FontDatabase& FontDatabase::the()", fonts)
        self.assertIn("FontDatabase::FontDatabase()", fonts)
        self.assertIn("FontDatabase::get(FlyString const&", fonts)
        self.assertIn("NativeDocument::font_data_for_typeface(font.typeface(),font_size)", shaping)
        self.assertIn("native_roboto_bold_start", raster)
        self.assertIn("native_roboto_bold_italic_start", raster)
        self.assertIn("native_source_code_pro_bold_start", fonts)
        self.assertIn("native_source_code_pro_bold_italic_start", raster)
        self.assertIn("return 8 + index", fonts)
        self.assertIn("NativeDocument::raster_font_id(font.typeface())", painter)

    def test_common_sans_family_names_fall_back_to_embedded_roboto(self):
        fonts = (ROOT / "experiments/ladybird-native-layout/native_fonts.cpp").read_text()
        for family in ("Roboto", "Arial", "Helvetica", "Helvetica Neue", "Segoe UI"):
            self.assertIn(f'equals_ignoring_ascii_case("{family}"sv)', fonts)
        self.assertIn('equals_ignoring_ascii_case("Source Code Pro"sv)', fonts)
        self.assertIn("GenericFont::Monospace", fonts)
        self.assertIn("Nexatrode embedded fonts", fonts)

    def test_monospace_generic_and_named_families_use_monospace_face(self):
        fonts = (ROOT / "experiments/ladybird-native-layout/native_fonts.cpp").read_text()
        computer = (HERE / "font_computer_profile.py").read_text()
        style = (HERE / "style_computer.cpp").read_text()
        self.assertIn("native_source_code_pro_start", fonts)
        self.assertIn("native_source_code_pro_italic_start", fonts)
        self.assertIn("Keyword::Monospace", computer)
        self.assertIn('equals_ignoring_ascii_case("Source Code Pro"sv)', computer)
        self.assertNotIn('NativePage::fail("Monospace fonts are not supported', style)
        self.assertIn("default_monospace_font_size_in_px = 13", style)


if __name__ == "__main__":
    unittest.main()
