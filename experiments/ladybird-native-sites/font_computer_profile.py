#!/usr/bin/env python3
# SPDX-License-Identifier: BSD-2-Clause
"""Select native loaded CSS faces and retain the embedded fallback."""

FUNCTION = "NonnullRefPtr<Gfx::FontCascadeList const> FontComputer::compute_font_for_style_values_impl("


def function_span(source: str, signature: str) -> tuple[int, int]:
    start = source.find(signature)
    if start < 0:
        raise AssertionError("upstream native font selector changed")
    opening = source.find("{", start)
    depth = 0
    for index in range(opening, len(source)):
        if source[index] == "{":
            depth += 1
        elif source[index] == "}":
            depth -= 1
            if depth == 0:
                return start, index + 1
    raise AssertionError("unterminated native font selector")


def adapt(profile_source: str, upstream_source: str) -> str:
    start, end = function_span(profile_source, FUNCTION)
    function_span(upstream_source, FUNCTION)
    replacement = '''NonnullRefPtr<Gfx::FontCascadeList const> FontComputer::compute_font_for_style_values_impl(StyleValue const& font_family, CSSPixels const& font_size, int slope, double font_weight, Percentage const& font_width, FontOpticalSizing font_optical_sizing, HashMap<FlyString, double> const& font_variation_settings, FontFeatureData const& font_feature_data) const
{
    (void)font_optical_sizing;
    (void)font_variation_settings;
    auto font_size_in_pt = font_size.to_float() * 0.75f;
    auto font_list = Gfx::FontCascadeList::create();
    // The native rasterizer applies no OpenType features to any face, embedded
    // or loaded. Drop font-kerning and the default-on common ligatures that
    // normal text computes; any other requested feature keeps the page on the
    // embedded fallback instead of reaching Typeface::font().
    auto shape_features = font_feature_data.to_shape_features({});
    shape_features.remove_all_matching([](auto const& feature) {
        return __builtin_memcmp(feature.tag, "kern", 4) == 0
            || (feature.value == 1 && (__builtin_memcmp(feature.tag, "liga", 4) == 0 || __builtin_memcmp(feature.tag, "clig", 4) == 0));
    });
    if (shape_features.is_empty() && font_family.is_value_list()) {
        for (auto const& family : font_family.as_value_list().values()) {
            if (family->is_keyword()) {
                auto keyword = family->to_keyword();
                if (keyword == Keyword::Monospace || keyword == Keyword::UiMonospace) {
                    auto generic_family = Platform::FontPlugin::the().generic_font_name(Platform::GenericFont::Monospace,
                        round_to<int>(font_weight), slope);
                    if (auto embedded = Gfx::FontDatabase::the().get(generic_family, font_size_in_pt,
                            round_to<int>(font_weight), Gfx::FontWidth::Normal, slope))
                        font_list->add(*embedded);
                }
                continue;
            }
            FontFaceKey key {
                .family_name = string_from_style_value(*family),
                .weight = { round_to<int>(font_weight), round_to<int>(font_weight) },
                .slope = slope,
                .width = round_to<int>(font_width.value()),
            };
            if (auto it = m_font_faces.find(key); it != m_font_faces.end()) {
                for (auto const& font_face : it->value) {
                    if (auto face_fonts = font_face->font_with_point_size(font_size_in_pt, {}, shape_features)) {
                        auto family_name = key.family_name.bytes_as_string_view();
                        __builtin_printf("WEBFONT|SELECTED|family=%.*s|size=%d\\n", static_cast<int>(family_name.length()), family_name.characters_without_null_termination(), static_cast<int>(font_size_in_pt));
                        font_list->extend(*face_fonts);
                    }
                }
            }
            if (key.family_name.bytes_as_string_view().equals_ignoring_ascii_case("Source Code Pro"sv)) {
                if (auto embedded = Gfx::FontDatabase::the().get(key.family_name, font_size_in_pt,
                        round_to<int>(font_weight), Gfx::FontWidth::Normal, slope))
                    font_list->add(*embedded);
            }
        }
    }

    auto fallback_font = Platform::FontPlugin::the().default_font(font_size_in_pt);
    if (font_list->is_empty())
        font_list->add(*fallback_font);
    font_list->set_last_resort_font(*fallback_font);
    return font_list;
}'''
    return profile_source[:start] + replacement + profile_source[end:]
