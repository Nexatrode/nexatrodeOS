#!/usr/bin/env python3
# SPDX-License-Identifier: BSD-2-Clause
import unittest
from font_computer_profile import adapt


class FontComputerProfileTests(unittest.TestCase):
    def test_selects_registered_face_and_embedded_fallback(self):
        profile = "prefix\nNonnullRefPtr<Gfx::FontCascadeList const> FontComputer::compute_font_for_style_values_impl(ARGS)\n{ VERIFY(false); }\nsuffix"
        upstream = "NonnullRefPtr<Gfx::FontCascadeList const> FontComputer::compute_font_for_style_values_impl(ARGS)\n{ return {}; }"
        adapted = adapt(profile, upstream)
        self.assertIn("m_font_faces.find(key)", adapted)
        self.assertIn("font_face->font_with_point_size", adapted)
        self.assertIn("set_last_resort_font(*fallback_font)", adapted)
        self.assertIn("Keyword::Monospace", adapted)
        self.assertIn("Platform::GenericFont::Monospace", adapted)
        self.assertIn('equals_ignoring_ascii_case("Source Code Pro"sv)', adapted)
        self.assertNotIn("VERIFY(false)", adapted)

    def test_only_default_features_reach_loaded_faces(self):
        profile = "NonnullRefPtr<Gfx::FontCascadeList const> FontComputer::compute_font_for_style_values_impl(ARGS)\n{ }"
        adapted = adapt(profile, profile)
        self.assertIn('"kern", 4', adapted)
        self.assertIn('feature.value == 1 && (__builtin_memcmp(feature.tag, "liga", 4) == 0', adapted)
        self.assertIn("if (shape_features.is_empty() && font_family.is_value_list())", adapted)

    def test_rejects_upstream_signature_drift(self):
        with self.assertRaises(AssertionError):
            adapt("nothing", "nothing")


if __name__ == "__main__":
    unittest.main()
