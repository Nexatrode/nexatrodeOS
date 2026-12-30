#!/usr/bin/env python3
# SPDX-License-Identifier: BSD-2-Clause
"""Generate a bounded CSS Grid overlay over the shared Ladybird site profile."""
import importlib
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
STAGE = ROOT / "build/ladybird-native-sites"
LAYOUT_SOURCE = "GridFormattingContext.cpp"
GRID_SOURCE = STAGE / "source/Libraries/LibWeb/Layout" / LAYOUT_SOURCE
GRID_PROPERTIES = "grid-template-columns grid-template-rows grid-template-areas grid-auto-flow grid-auto-columns grid-auto-rows grid-column-start grid-column-end grid-row-start grid-row-end".split()
FLEX_DIR = ROOT / "experiments/ladybird-native-flex"
if str(FLEX_DIR) not in sys.path:
    sys.path.append(str(FLEX_DIR))

import flex_profile


def properties() -> dict[str, str]:
    parser = importlib.import_module("inline_parser_profile")
    supported = flex_profile._supported_properties()
    supported |= {parser.property_id(name): name for name in GRID_PROPERTIES}
    return supported


def grid_parser(source: str) -> str:
    parser = importlib.import_module("inline_parser_profile")
    original = parser.active_properties

    style_only_guard = "VERIFY(rule->type()==CSSRule::Type::Style);"
    media_guard = "VERIFY(rule->type()==CSSRule::Type::Style || rule->type()==CSSRule::Type::Media || rule->type()==CSSRule::Type::FontFace);"
    if style_only_guard in source:
        source = source.replace(style_only_guard, media_guard, 1)
    assert media_guard in source

    # The inherited paint profile rejected every unresolved value, which also
    # excluded valid var() declarations. Keep rejecting unsupported unresolved
    # functions, but allow Ladybird's guarded arbitrary-substitution pipeline.
    unresolved_guard='if(value.value()->is_unresolved()) {printf("LIBWEB|CSS|unsupported-substitution-ignored\\n");return {};}'
    variable_guard='if(value.value()->is_unresolved() && !property->is_custom_property() && !value.value()->as_unresolved().contains_arbitrary_substitution_function()) {printf("LIBWEB|CSS|unsupported-substitution-ignored\\n");return {};}'
    assert source.count(unresolved_guard)==1
    source=source.replace(unresolved_guard,variable_guard,1)
    unresolved_include='#include <LibWeb/CSS/StyleValues/UnresolvedStyleValue.h>'
    if unresolved_include not in source:
        marker='#include <LibWeb/CSS/Parser/Parser.h>'
        assert source.count(marker)==1
        source=source.replace(marker,marker+'\n'+unresolved_include,1)

    def with_grid_properties():
        return original() | {parser.property_id(name): name for name in GRID_PROPERTIES}

    parser.active_properties = with_grid_properties
    try:
        return flex_profile.flex_parser(source)
    finally:
        parser.active_properties = original


def overlays(element: str, formatting: str, css: str) -> tuple[str, str, str]:
    element_marker = "if(display.is_flex_inside())return document.heap().allocate<Layout::Box>(document,element,move(style));"
    formatting_marker = "if(type.value()==Type::Flex)return make<FlexFormattingContext>(state,layout_mode,child_box,this);"
    css_marker = "&& !display.is_flex_inside()"
    for source, marker in ((element, element_marker), (formatting, formatting_marker), (css, css_marker)):
        assert source.count(marker) == 1, f"Grid overlay source drift: expected one {marker!r}"

    element = element.replace(
        element_marker,
        element_marker + "\nif(display.is_grid_inside())return document.heap().allocate<Layout::Box>(document,element,move(style));",
        1,
    )
    formatting = formatting.replace(
        formatting_marker,
        formatting_marker + "\nif(type.value()==Type::Grid)return make<GridFormattingContext>(state,layout_mode,child_box,this);",
        1,
    )
    context_marker = formatting_marker + "\nif(type.value()==Type::Grid)return make<GridFormattingContext>(state,layout_mode,child_box,this);"
    formatting = formatting.replace(
        context_marker,
        context_marker
        + "\nif(type.value()==Type::SVG)return make<SVGFormattingContext>(state,layout_mode,child_box,this);"
        + "\nif(type.value()==Type::InternalReplaced)return make<ReplacedFormattingContext>(state,layout_mode,child_box);"
        + "\nif(type.value()==Type::InternalDummy)return make<DummyFormattingContext>(state,layout_mode,child_box);",
        1,
    )
    css = css.replace(css_marker, css_marker + " && !display.is_grid_inside()", 1)
    admission = '''        if(display.is_grid_inside()){
            unsigned depth=1;
            for(auto ancestor=element.parent_element();ancestor;ancestor=ancestor->parent_element()){
                auto properties=ancestor->computed_properties();
                if(properties && properties->display().is_grid_inside())++depth;
            }
            if(!NativeGrid::admit(depth)){
                printf("SITE|GRID-LIMIT|depth=%u\\n",depth);
                NativePage::fail("Grid nesting exceeds native limit");
                return TraversalDecision::Break;
            }
        }
'''
    # Check resource limits before propagating partial layout invalidation.
    marker = "        if (local_layout) {"
    assert css.count(marker) == 1, "Grid overlay source drift: layout invalidation marker missing"
    css = '#include "grid_limits.h"\n' + css.replace(marker, admission + marker, 1)
    return element, formatting, css


def bounded_algorithm(source: str) -> str:
    """Add NexatrodeOS resource checks to the staged upstream Grid algorithm."""
    source = '#include "grid_limits.h"\n#include "page_limits.h"\n' + source
    source = source.replace(
        "static constexpr i32 MAX_GRID_LINE_NUMBER = 10000;",
        "static constexpr i32 MAX_GRID_LINE_NUMBER = NativeGrid::max_line_number;",
    )
    assert "MAX_GRID_LINE_NUMBER = NativeGrid::max_line_number" in source, "Grid line cap source drift"
    source = source.replace(
        "return clamp(value, 1, MAX_GRID_LINE_NUMBER);",
        "return clamp(value, 1, NativeGrid::max_span);",
        1,
    )

    # Guard actual vector growth too: nested repeat lists can multiply beyond
    # the outer repeat count alone.
    track_init_start = source.index("void GridFormattingContext::initialize_grid_tracks_from_definition(")
    track_init_end = source.index("void GridFormattingContext::initialize_grid_tracks_from_subgrid(", track_init_start)
    track_init = source[track_init_start:track_init_end]
    track_vector = "    auto& tracks = dimension == GridDimension::Column ? m_grid_columns : m_grid_rows;"
    assert track_init.count(track_vector) == 1, "Grid track vector source drift"
    track_init = track_init.replace(
        track_vector,
        track_vector + '''
    auto append_track = [&](GridTrack track) {
        if (!NativeGrid::admit_track_count(tracks.size() + 1)) {
            NativePage::fail("Grid track count exceeds the native limit");
            return;
        }
        tracks.append(move(track));
    };''',
        1,
    )
    track_init = track_init.replace("tracks.append(GridTrack::create_from_definition(", "append_track(GridTrack::create_from_definition(")
    track_init = track_init.replace(", is_auto_fit, is_auto_repeat));", ", is_auto_fit, is_auto_repeat));")
    track_init = track_init.replace("tracks.append(GridTrack::create_auto());", "append_track(GridTrack::create_auto());")
    assert track_init.count("tracks.append(") == 1 and "append_track(" in track_init, "Grid track append guard drift"
    outer_repeat_loop = "        for (auto _ = 0; _ < repeat_count; _++) {"
    assert track_init.count(outer_repeat_loop) == 1, "Grid track loop source drift"
    track_init = track_init.replace(outer_repeat_loop, outer_repeat_loop + "\n            if (NativePage::failure) return;", 1)
    inner_repeat_loop = "                for (auto& explicit_grid_track : track_definition.repeat().grid_track_size_list().track_list()) {"
    assert track_init.count(inner_repeat_loop) == 1, "Grid nested track loop source drift"
    track_init = track_init.replace(inner_repeat_loop, inner_repeat_loop + "\n                    if (NativePage::failure) return;", 1)
    source = source[:track_init_start] + track_init + source[track_init_end:]

    # Subgrids copy track records from the parent in a separate upstream path.
    # Keep that vector growth under the same hard cap as explicit and implicit
    # tracks, including the fallback track used when no parent is available.
    subgrid_start = source.index("void GridFormattingContext::initialize_grid_tracks_from_subgrid(GridDimension dimension)")
    subgrid_end = source.index("void GridFormattingContext::initialize_grid_tracks_for_columns_and_rows()", subgrid_start)
    subgrid = source[subgrid_start:subgrid_end]
    subgrid_vector = "    auto& tracks = dimension == GridDimension::Column ? m_grid_columns : m_grid_rows;"
    assert subgrid.count(subgrid_vector) == 1, "Grid subgrid vector source drift"
    subgrid = subgrid.replace(subgrid_vector, subgrid_vector + '''
    auto append_track = [&](GridTrack track) {
        if (!NativeGrid::admit_track_count(tracks.size() + 1)) {
            NativePage::fail("Grid subgrid track count exceeds the native limit");
            return false;
        }
        tracks.append(move(track));
        return true;
    };''', 1)
    subgrid = subgrid.replace(
        "        tracks.append(GridTrack::create_auto());",
        "        if (!append_track(GridTrack::create_auto())) return;",
        1,
    )
    subgrid = subgrid.replace(
        "                tracks.append(GridTrack::create_from_subgrid_parent_track(parent_tracks[parent_track_index]));",
        "                if (!append_track(GridTrack::create_from_subgrid_parent_track(parent_tracks[parent_track_index]))) return;",
        1,
    )
    subgrid = subgrid.replace(
        "                tracks.append(GridTrack::create_fixed(parent_tracks[parent_track_index].base_size));",
        "                if (!append_track(GridTrack::create_fixed(parent_tracks[parent_track_index].base_size))) return;",
        1,
    )
    subgrid = subgrid.replace(
        "            tracks.append(GridTrack::create_auto());",
        "            if (!append_track(GridTrack::create_auto())) return;",
        1,
    )
    subgrid = subgrid.replace(
        "        tracks.append(GridTrack::create_auto());",
        "        if (!append_track(GridTrack::create_auto())) return;",
        1,
    )
    assert subgrid.count("tracks.append(") == 1 and subgrid.count("append_track(") == 5, "Grid subgrid append guard drift"
    source = source[:subgrid_start] + subgrid + source[subgrid_end:]

    line_append = "                    lines.append(line_names);\n                    line_names.clear();"
    assert source.count(line_append) == 1, "Grid line append source drift"
    source = source.replace(
        line_append,
        '''                    if (!NativeGrid::admit_track_count(lines.size() + 1)) { NativePage::fail("Grid track count exceeds the native limit"); return; }
                    lines.append(line_names);
                    line_names.clear();''',
        1,
    )
    repeat_branch = '''                    if (explicit_track.repeat().is_auto_fill() || explicit_track.repeat().is_auto_fit())
                        repeat_count = count_of_repeated_auto_fill_or_fit_tracks(dimension, explicit_track);
                    else
                        repeat_count = explicit_track.repeat().repeat_count();'''
    assert source.count(repeat_branch) == 1, "Grid line repeat branch source drift"
    source = source.replace(
        repeat_branch,
        repeat_branch + '''
                    if (!NativeGrid::admit_track_count(static_cast<size_t>(max(0, repeat_count)))) {
                        NativePage::fail("Grid track count exceeds the native limit");
                        return;
                    }''',
        1,
    )

    placement_marker = "    m_occupation_grid.set_occupied(grid_item.column.value(), grid_item.column.value() + grid_item.column_span.value(), grid_item.row.value(), grid_item.row.value() + grid_item.row_span.value());"
    assert source.count(placement_marker) == 1, "Grid placement source drift"
    source = source.replace(
        placement_marker,
        '''    if (!NativeGrid::admit_grid_extent(m_occupation_grid.min_column_index(), m_occupation_grid.max_column_index(), m_occupation_grid.min_row_index(), m_occupation_grid.max_row_index(), grid_item.column.value(), grid_item.row.value(), grid_item.column_span.value(), grid_item.row_span.value())) {
        NativePage::fail("Grid implicit extent exceeds the native limit");
        return;
    }
''' + placement_marker,
        1,
    )

    implicit_tracks_start = source.index("void GridFormattingContext::initialize_grid_tracks_for_columns_and_rows()")
    implicit_tracks_end = source.index("void GridFormattingContext::initialize_gap_tracks(", implicit_tracks_start)
    implicit_tracks = source[implicit_tracks_start:implicit_tracks_end]
    function_open = "void GridFormattingContext::initialize_grid_tracks_for_columns_and_rows()\n{"
    assert implicit_tracks.count(function_open) == 1, "Grid implicit track function source drift"
    implicit_tracks = implicit_tracks.replace(function_open, function_open + '''
    auto append_track = [&](Vector<GridTrack>& tracks, GridTrack track) {
        if (!NativeGrid::admit_track_count(tracks.size() + 1)) {
            NativePage::fail("Grid track count exceeds the native limit");
            return;
        }
        tracks.append(move(track));
    };''', 1)
    implicit_tracks = implicit_tracks.replace("m_grid_columns.append(", "append_track(m_grid_columns, ")
    implicit_tracks = implicit_tracks.replace("m_grid_rows.append(", "append_track(m_grid_rows, ")
    assert "m_grid_columns.append(" not in implicit_tracks and "m_grid_rows.append(" not in implicit_tracks
    for loop_marker in (
        "        for (int column_index = 0; column_index < negative_index_implied_column_tracks_count; column_index++) {",
        "        for (size_t column_index = m_grid_columns.size(); column_index < m_occupation_grid.column_count(); column_index++) {",
        "        for (int row_index = 0; row_index < negative_index_implied_row_tracks_count; row_index++) {",
        "        for (size_t row_index = m_grid_rows.size(); row_index < m_occupation_grid.row_count(); row_index++) {",
    ):
        assert implicit_tracks.count(loop_marker) == 1, "Grid implicit track loop source drift"
        implicit_tracks = implicit_tracks.replace(loop_marker, loop_marker + "\n            if (NativePage::failure) return;", 1)
    source = source[:implicit_tracks_start] + implicit_tracks + source[implicit_tracks_end:]

    for marker in (
        "    init_grid_lines(GridDimension::Row);",
        "    place_grid_items();",
        "    initialize_grid_tracks_for_columns_and_rows();",
    ):
        assert source.count(marker) == 1, f"Grid layout stop source drift: {marker}"
        source = source.replace(marker, marker + "\n    if (NativePage::failure) return;", 1)
    return source


def generate() -> dict[str, str]:
    element, formatting, css = flex_profile.overlays(
        (HERE / "element.cpp").read_text(),
        flex_profile.FORMATTING.read_text(),
        (HERE / "native_css.cpp").read_text(),
    )
    element, formatting, css = overlays(element, formatting, css)
    outputs = {
        STAGE / "profile/NativeGridElement.cpp": element,
        STAGE / "profile/NativeGridFormattingContext.cpp": formatting,
        STAGE / "profile/NativeGridCSS.cpp": css,
        STAGE / "profile/NativeGridCSSParser.cpp": grid_parser((STAGE / "profile/CSSParser.cpp").read_text()),
        STAGE / "inline_properties.inc": "".join(
            f'NATIVE_INLINE_PROPERTY({ident},"{name}")\n'
            for ident, name in sorted(properties().items())
        ),
    }
    algorithm = bounded_algorithm(GRID_SOURCE.read_text())
    outputs[STAGE / "profile/NativeGridAlgorithm.cpp"] = algorithm
    outputs[STAGE / "profile/grid_limits.h"] = (HERE / "grid_limits.h").read_text()
    import inline_parser_profile
    outputs[STAGE / "safe_shorthands.inc"] = "// Generated from complete CSS shorthand metadata.\n" + "".join(
        f'NATIVE_INLINE_PROPERTY({ident},"{name}")\n'
        for ident, name in sorted(inline_parser_profile.safe_shorthands(properties()).items())
    )
    for path, text in outputs.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
    return {str(path): text for path, text in outputs.items()}


if __name__ == "__main__":
    generate()
