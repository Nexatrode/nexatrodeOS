#!/usr/bin/env python3
# SPDX-License-Identifier: BSD-2-Clause
import json
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))


class NativeGridProfileTests(unittest.TestCase):
    def test_native_css_matches_styles_nested_in_active_media_rules(self):
        native_css = (HERE / "native_css.cpp").read_text()
        self.assertIn("#include <LibWeb/CSS/CSSMediaRule.h>", native_css)
        self.assertIn("media_rule.evaluate(document)", native_css)
        self.assertIn("max_media_depth=8", native_css)
        self.assertIn("media_depth>=max_media_depth", native_css)

    def test_media_profile_admits_only_media_groups_into_the_native_parser(self):
        prepare = (HERE / "prepare.py").read_text()
        grid = (HERE / "grid_profile.py").read_text()
        build = (HERE / "build.py").read_text()
        self.assertIn("convert_to_media_rule<NestedDeclarationsRule>", prepare)
        self.assertIn("unsupported-at-rule-ignored", prepare)
        self.assertIn("CSSRule::Type::Media", prepare)
        self.assertIn("VERIFY(m_media.is_empty())", prepare)
        self.assertIn("CSS media rules retain upstream parsed queries", prepare)
        self.assertIn("CSSRule::Type::Media", grid)
        self.assertIn("CSSRuleParsing", build)
        self.assertIn("profile_RuleParsing.cpp.o", build)
        self.assertIn('id.starts_with("media-"sv)', (HERE / "painter.cpp").read_text())
        compose = (HERE / "compose.py").read_text()
        utm = (HERE / "utm.py").read_text()
        exercise = (HERE / "exercise.py").read_text()
        self.assertNotIn("loader-mobile.img", compose)
        self.assertNotIn("--mobile", utm)
        mobile_builder = (ROOT / "experiments/mobile-browser/build.py").read_text()
        mobile_input = (ROOT / "tests/mobile_ladybird_input.py").read_text()
        mobile_runner = (ROOT / "tests/mobile_browser_utm.py").read_text()
        fixtures = (HERE / "fixture_server.py").read_text()
        self.assertIn("ladybird_frame", mobile_builder)
        self.assertIn("mobile_browser_input", mobile_builder)
        self.assertIn("media_geometry_from_trace(trace()[inline_media_start:], 40)", mobile_input)
        self.assertIn("/media-query-inline.html", mobile_runner)
        self.assertIn("/media-query.css", mobile_runner)
        self.assertIn("expected_item_width=40 if media_mobile else 120", exercise)
        self.assertIn("media-orientation-grid|media-orientation-item", exercise)
        self.assertIn("expected_orientation_width=60 if media_mobile else 160", exercise)
        self.assertIn("CSS::MediaFeatureID::Orientation", prepare)
        self.assertIn("CSS::Keyword::Landscape", prepare)
        self.assertIn("CSS::Keyword::Portrait", prepare)
        self.assertIn("match_media_signature='WebIDL::ExceptionOr<GC::Ref<CSS::MediaQueryList>> Window::match_media", prepare)
        self.assertIn("window.devicePixelRatio", fixtures)
        self.assertIn("resolutionMedia.matches===(pixelRatio>=2)", fixtures)
        self.assertIn("[NewObject] MediaQueryList matchMedia(CSSOMString query);", prepare)
        self.assertIn("[Replaceable] readonly attribute long innerWidth;", prepare)
        self.assertIn("[Replaceable] readonly attribute long innerHeight;", prepare)
        self.assertIn("[Replaceable] readonly attribute double devicePixelRatio;", prepare)
        self.assertIn("i32 Window::inner_width() const", prepare)
        self.assertIn("i32 Window::inner_height() const", prepare)
        self.assertIn("NativeMediaQueryList", build)
        self.assertIn("NativeMediaQueryListBinding", build)
        self.assertIn("'MediaQueryList','MediaQueryListEvent'", build)
        self.assertIn("evaluate_media_queries_and_report_changes", prepare)
        resize_steps = prepare.index("document->run_the_resize_steps();")
        evaluate_media = prepare.index("document->evaluate_media_queries_and_report_changes();")
        media_flush = prepare.index("NativeCSS::flush(*document);", evaluate_media)
        self.assertLess(resize_steps, evaluate_media)
        self.assertLess(evaluate_media, media_flush)
        media_pass = prepare[prepare.index("media_layout_pass='"):prepare.index("process_index=event_loop_text.index", prepare.index("media_layout_pass='"))]
        self.assertIn("auto navigable = document->navigable();", media_pass)
        self.assertIn("if (navigable) {", media_pass)
        self.assertIn("NativeMediaQueryInvalidator", build)
        self.assertIn("NativeMediaQueryListEvent", build)
        self.assertIn("MediaQueryListEvent')", build)
        self.assertIn("media-match-height-change", fixtures)
        self.assertIn("media-match-height-change", (ROOT / "tests/mobile_ladybird_input.py").read_text())
        self.assertIn("media-match-api", exercise)
        self.assertIn("window.matchMedia", fixtures)
        self.assertIn("media-input-capability-api", fixtures)
        self.assertIn("(pointer:coarse)", fixtures)
        self.assertIn("(pointer:fine)", fixtures)
        self.assertIn("(hover:none)", fixtures)
        self.assertIn("(hover:hover)", fixtures)
        self.assertIn("media-input-capability-api", exercise)
        self.assertIn("expected_input_width=40 if media_mobile else 80", exercise)
        self.assertIn("UpstreamWindowAnimationFramesMobile", build)
        self.assertIn("LADYBIRD_MOBILE_WINDOW=1", build)
        self.assertIn("LADYBIRD_MOBILE_WINDOW", prepare)
        self.assertIn("return 3;", prepare)
        self.assertIn("page().client().device_pixels_per_css_pixel()", prepare)
        self.assertIn("return 360;", prepare)
        self.assertIn("NativePaint::mobile_content_height()", prepare)
        self.assertIn("int mobile_content_height()", (HERE / "painter.cpp").read_text())
        self.assertIn("media_query_list->evaluate();", prepare)
        self.assertIn("CSS::MediaFeatureID::AnyHover", prepare)
        self.assertIn("CSS::MediaFeatureID::Pointer", prepare)
        self.assertIn("CSS::MediaFeatureID::Hover", prepare)
        self.assertIn("orientation:landscape", fixtures)
        self.assertIn("orientation:portrait", fixtures)

    def test_grid_uses_upstream_layout_and_bounded_admission(self):
        import flex_profile
        import grid_profile

        element, formatting, css = flex_profile.overlays(
            (HERE / "element.cpp").read_text(),
            flex_profile.FORMATTING.read_text(),
            (HERE / "native_css.cpp").read_text(),
        )
        element, formatting, css = grid_profile.overlays(element, formatting, css)

        self.assertIn("display.is_grid_inside()", element)
        self.assertIn("make<GridFormattingContext>", formatting)
        self.assertIn("!display.is_grid_inside()", css)
        self.assertIn("NativeGrid::admit", css)
        self.assertIn("GridFormattingContext.cpp", grid_profile.LAYOUT_SOURCE)

    def test_grid_algorithm_has_bounded_tracks_placements_and_early_stops(self):
        import grid_profile

        source = (ROOT / "build/ladybird-native-sites/source/Libraries/LibWeb/Layout/GridFormattingContext.cpp").read_text()
        bounded = grid_profile.bounded_algorithm(source)
        self.assertIn("NativeGrid::max_line_number", bounded)
        self.assertIn("NativeGrid::admit_track_count(tracks.size() + 1)", bounded)
        self.assertIn("NativeGrid::max_span", bounded)
        self.assertIn("NativeGrid::admit_grid_extent", bounded)
        self.assertIn("append_track(m_grid_columns", bounded)
        self.assertIn("append_track(m_grid_rows", bounded)
        self.assertIn("NativeGrid::admit_track_count", bounded)
        subgrid_start = bounded.index("void GridFormattingContext::initialize_grid_tracks_from_subgrid(GridDimension dimension)")
        subgrid_end = bounded.index("void GridFormattingContext::initialize_grid_tracks_for_columns_and_rows()", subgrid_start)
        subgrid = bounded[subgrid_start:subgrid_end]
        self.assertIn("Grid subgrid track count exceeds the native limit", subgrid)
        self.assertEqual(subgrid.count("tracks.append("), 1)  # guarded append lambda only
        self.assertGreaterEqual(bounded.count("if (NativePage::failure) return;"), 3)
        native_css = (HERE / "native_css.cpp").read_text()
        self.assertIn("NativeGrid::contains_oversized_repeat", native_css)
        self.assertIn("Grid track count exceeds the native limit", native_css)

    def test_grid_limits_bound_work_and_avoid_multiplication_overflow(self):
        import subprocess
        import tempfile

        with tempfile.TemporaryDirectory() as directory:
            binary = Path(directory) / "grid-limits"
            subprocess.run([
                "c++", "-std=c++20", "-I", str(HERE),
                str(HERE / "grid_limits_test.cpp"), "-o", str(binary),
            ], check=True)
            subprocess.run([binary], check=True)

    def test_grid_inline_property_allowlist_is_narrow_and_metadata_backed(self):
        import grid_profile

        properties = grid_profile.properties()
        self.assertTrue({
            "grid-template-columns",
            "grid-template-rows",
            "grid-auto-flow",
            "grid-column-start",
            "grid-column-end",
            "grid-row-start",
            "grid-row-end",
            "grid-template-areas",
        } <= set(properties.values()))
        self.assertNotIn("grid", properties.values())
        import inline_parser_profile
        shorthands = inline_parser_profile.safe_shorthands(properties)
        self.assertIn("grid-area", shorthands.values())
        self.assertIn("grid-template", shorthands.values())

    def test_shared_profile_admits_bounded_typography_properties(self):
        import flex_profile
        properties = flex_profile._supported_properties()
        self.assertTrue({"line-height", "text-align"} <= set(properties.values()))
        self.assertIn("font-weight", properties.values())
        self.assertTrue({"line-height", "text-align"} <= set(json.loads(
            (ROOT / "build/ladybird-native-sites/source/Libraries/LibWeb/CSS/Properties.json").read_text()
        )))
        for property_id in ("LineHeight", "TextAlign", "FontWeight"):
            self.assertIn(property_id, properties)
        self.assertIn('#include "inline_properties.inc"', flex_profile.flex_parser(
            (ROOT / "build/ladybird-native-paint/profile/CSSParser.cpp").read_text()
        ))
        inline_profile = (HERE / "inline_style_profile.py").read_text()
        self.assertIn("TYPOGRAPHY_PROPERTIES", inline_profile)
        build = (HERE / "build.py").read_text()
        self.assertIn("('InlineStyleNamedStyles',INLINE_STAGE/'NamedStyles.cpp')", build)
        native_fonts = (ROOT / "experiments/ladybird-native-layout/native_fonts.cpp").read_text()
        self.assertIn("native_roboto_bold_start", native_fonts)

    def test_shared_cssom_exposes_admitted_gap_shorthand(self):
        import grid_profile
        import inline_parser_profile

        properties = grid_profile.properties()
        properties |= {
            inline_parser_profile.property_id(name): name
            for name in ("line-height", "text-align", "font-weight")
        }
        self.assertEqual(
            inline_parser_profile.safe_shorthands(properties)["Gap"], "gap"
        )
        profile = (HERE / "inline_style_profile.py").read_text()
        self.assertIn("safe_shorthands(shared_properties).values()", profile)
        self.assertIn("style.gap must call upstream CSSOM", profile)

    def test_drifted_upstream_markers_fail_closed(self):
        import flex_profile
        import grid_profile

        element, formatting, css = flex_profile.overlays(
            (HERE / "element.cpp").read_text(),
            flex_profile.FORMATTING.read_text(),
            (HERE / "native_css.cpp").read_text(),
        )
        with self.assertRaises(AssertionError):
            grid_profile.overlays(element.replace("display.is_flex_inside()", "display.is_flex_inside() && false", 1), formatting, css)

    def test_default_desktop_and_mobile_profiles_build_the_grid_overlay(self):
        prepare = (HERE / "prepare.py").read_text()
        inline = (HERE / "inline_style_profile.py").read_text()
        build = (HERE / "build.py").read_text()
        self.assertIn("from grid_profile import generate as generate_grid", prepare)
        self.assertIn("generate_grid()", prepare)
        self.assertIn("GRID_PROPERTIES", inline)
        self.assertIn("GridFormattingContext.cpp", build)
        # The table overlay extends the generated grid CSS before compilation.
        table = (HERE / "table_profile.py").read_text()
        self.assertLess(prepare.index("generate_grid()"), prepare.index("generate_tables()"))
        self.assertIn('(profile / "NativeGridCSS.cpp").read_text()', table)
        self.assertIn('(profile / "NativeTableCSS.cpp").write_text(css)', table)
        self.assertIn("profile/NativeTableCSS.cpp", build)
        self.assertIn("profile/NativeGridAlgorithm.cpp", build)


if __name__ == "__main__":
    unittest.main()
