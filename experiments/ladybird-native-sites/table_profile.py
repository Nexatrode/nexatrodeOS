#!/usr/bin/env python3
"""Enable bounded upstream CSS table layout in the native browser profile."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
STAGE = ROOT / "build/ladybird-native-sites"
sys.path.append(str(ROOT / "experiments/ladybird-native-layout"))
from extend import function, patch


def replace_in_function(text: str, signature: str, old: str, new: str) -> str:
    original = function(text, signature)
    assert original.count(old) == 1, (signature, original.count(old))
    return text.replace(original, original.replace(old, new, 1), 1)


def generate() -> None:
    # Recreate the deterministic Flex/Grid overlays first. This keeps this
    # generator repeatable instead of stacking table edits on generated files.
    import grid_profile
    grid_profile.generate()
    source = STAGE / "source/Libraries/LibWeb"
    profile = STAGE / "profile"

    formatting = (profile / "NativeGridFormattingContext.cpp").read_text()
    upstream = (source / "Layout/FormattingContext.cpp").read_text()
    create_signature = "OwnPtr<FormattingContext> FormattingContext::create_independent_formatting_context_if_needed("
    table_context_marker = "if(type.value()==Type::Grid)return make<GridFormattingContext>(state,layout_mode,child_box,this);"
    table_context_branch = "if(type.value()==Type::Table)return make<TableFormattingContext>(state,layout_mode,child_box,this);"
    if table_context_branch not in formatting:
        assert formatting.count(table_context_marker) == 1
        formatting = formatting.replace(table_context_marker, table_context_marker + "\n" + table_context_branch, 1)

    table_width_signature = "CSSPixels FormattingContext::compute_table_box_width_inside_table_wrapper("
    table_width = function(upstream, table_width_signature)
    table_width = table_width[table_width.index("{") + 1 : table_width.rfind("}")]
    formatting = patch(formatting, table_width_signature, table_width)
    (profile / "NativeGridFormattingContext.cpp").write_text(formatting)

    element_path = STAGE / "inline-style-profile/Element.cpp"
    element = element_path.read_text()
    marker = "if(display.is_none())return {};"
    table_box_branch = "if(display.is_table_inside() || display.is_table_row_group() || display.is_table_header_group() || display.is_table_footer_group() || display.is_table_row())return document.heap().allocate<Layout::Box>(document,element,move(style));"
    table_cell_branch = "if(display.is_table_cell() || display.is_table_column() || display.is_table_column_group() || display.is_table_caption())return document.heap().allocate<Layout::BlockContainer>(document,element,move(style));"
    if table_box_branch not in element:
        assert element.count(marker) == 1
        element = element.replace(marker, marker + "\n" + table_box_branch + "\n" + table_cell_branch, 1)
    element_path.write_text(element)

    css = (profile / "NativeGridCSS.cpp").read_text()
    unsupported = "!display.is_flow_root_inside() && !display.is_flex_inside() && !display.is_grid_inside()"
    table_display_admission = " && !display.is_table_inside() && !display.is_internal_table() && !display.is_table_caption()"
    if table_display_admission not in css:
        assert css.count(unsupported) == 1
        css = css.replace(unsupported, unsupported + table_display_admission, 1)
    # Check resource limits before propagating partial layout invalidation.
    marker = "        if (local_layout) {"
    table_depth_check = '''        if(display.is_table_inside()){
            unsigned depth=1;
            for(auto ancestor=element.parent_element();ancestor;ancestor=ancestor->parent_element()){
                auto properties=ancestor->computed_properties();
                if(properties && properties->display().is_table_inside())++depth;
            }
            if(depth>8){
                NativePage::fail("Table nesting exceeds the native limit");
                return TraversalDecision::Break;
            }
        }
'''
    if table_depth_check not in css:
        assert css.count(marker) == 1
        css = css.replace(marker, table_depth_check + marker, 1)
    (profile / "NativeTableCSS.cpp").write_text(css)

    tree_builder = (profile / "TreeBuilder.cpp").read_text()
    upstream_tree_builder = (source / "Layout/TreeBuilder.cpp").read_text()
    table_fixup_signature = "void TreeBuilder::fixup_tables("
    table_fixup = function(upstream_tree_builder, table_fixup_signature)
    table_fixup = table_fixup[table_fixup.index("{") + 1 : table_fixup.rfind("}")]
    tree_builder = patch(tree_builder, table_fixup_signature, table_fixup)
    update_layout_signature = "void TreeBuilder::update_layout_tree("
    update_layout = function(tree_builder, update_layout_signature)
    update_layout_body = update_layout[update_layout.index("{") + 1 : update_layout.rfind("}")]
    old_logged_guard = '''                if (auto* failing_element = as_if<DOM::Element>(dom_node))
                    printf("SITE|TREE-STYLE-MISSING|tag=%s|needs=%u|child=%u\\n", failing_element->local_name().to_byte_string().characters(), failing_element->needs_style_update(), failing_element->child_needs_style_update());
                else
                    printf("SITE|TREE-STYLE-MISSING|tag=non-element\\n");'''.replace("+", "")
    new_logged_guard = '''                if (auto* failing_element = as_if<DOM::Element>(dom_node)) {
                    auto tag = failing_element->local_name().bytes_as_string_view();
                    printf("SITE|TREE-STYLE-MISSING|tag=%.*s|needs=%u|child=%u\\n", int(tag.length()), tag.characters_without_null_termination(), failing_element->needs_style_update(), failing_element->child_needs_style_update());
                } else {
                    printf("SITE|TREE-STYLE-MISSING|tag=non-element\\n");
                }'''.replace("+", "")
    update_layout_body = update_layout_body.replace(old_logged_guard, new_logged_guard)
    guarded_display_read = '''            if (!style) {
                if (auto* failing_element = as_if<DOM::Element>(dom_node)) {
                    auto tag = failing_element->local_name().bytes_as_string_view();
                    printf("SITE|TREE-STYLE-MISSING|tag=%.*s|needs=%u|child=%u\\n", int(tag.length()), tag.characters_without_null_termination(), failing_element->needs_style_update(), failing_element->child_needs_style_update());
                } else {
                    printf("SITE|TREE-STYLE-MISSING|tag=non-element\\n");
                }
                NativePage::fail("Missing computed style during native layout");
                return;
            }
            display = style->display();
'''
    if "SITE|TREE-STYLE-MISSING" not in update_layout_body:
        previous_guard = '''            if (!style) {
                NativePage::fail("Missing computed style during native layout");
                return;
            }
'''.replace("+", "")
        update_layout_body = update_layout_body.replace(previous_guard, "")
        assert update_layout_body.count("            display = style->display();") == 3
        update_layout_body = update_layout_body.replace("            display = style->display();", guarded_display_read)
    tree_builder = patch(tree_builder, update_layout_signature, update_layout_body)
    if '#include "page_limits.h"' not in tree_builder:
        tree_builder = '#include "page_limits.h"\n' + tree_builder
    if "#include <stdio.h>" not in tree_builder:
        tree_builder = "#include <stdio.h>\n" + tree_builder
    (profile / "TreeBuilder.cpp").write_text(tree_builder)

    table_grid = (source / "Layout/TableGrid.cpp").read_text()
    table_grid = table_grid.replace("#include <LibWeb/HTML/HTMLTableCellElement.h>\n", "")
    table_grid = table_grid.replace("#include <LibWeb/HTML/HTMLTableColElement.h>\n", "")
    table_grid = table_grid.replace(
        "#include <LibWeb/Layout/TableGrid.h>",
        "#include <LibWeb/DOM/Element.h>\n#include <LibWeb/HTML/AttributeNames.h>\n#include <LibWeb/Layout/TableGrid.h>",
        1,
    )
    table_grid = table_grid.replace(
        "    TableGrid table_grid;",
        "    TableGrid table_grid;\n    constexpr size_t max_table_columns = 64;\n    constexpr size_t max_cell_area = 16;",
        1,
    )
    table_grid = table_grid.replace(
        "auto process_row = [&table_grid, &cells, &rows, &x_width, &y_height, &y_current, &max_cell_x, &max_cell_y]",
        "auto process_row = [&table_grid, &cells, &rows, &x_width, &y_height, &y_current, &max_cell_x, &max_cell_y, &max_table_columns, &max_cell_area]",
        1,
    )
    table_grid = table_grid.replace(
        "            if (auto* table_cell = as_if<HTML::HTMLTableCellElement>(current_cell.dom_node())) {\n                colspan = table_cell->col_span();\n                rowspan = table_cell->row_span();\n            }",
        "            if (auto* table_cell = as_if<DOM::Element>(current_cell.dom_node())) {\n                if (auto value = table_cell->get_attribute(HTML::AttributeNames::colspan); value.has_value())\n                    colspan = value->to_number<size_t>().value_or(1);\n                if (auto value = table_cell->get_attribute(HTML::AttributeNames::rowspan); value.has_value())\n                    rowspan = value->to_number<size_t>().value_or(1);\n            }\n            colspan = clamp<size_t>(colspan, 1, max_cell_area);\n            rowspan = min<size_t>(rowspan, max_cell_area / colspan);",
        1,
    )
    table_grid = table_grid.replace(
        "            // 12. If xwidth < xcurrent+colspan, then let xwidth be xcurrent+colspan.\n            if (x_width < x_current + colspan)\n                x_width = x_current + colspan;",
        "            if (x_current >= max_table_columns)\n                continue;\n            colspan = min(colspan, max_table_columns - x_current);\n\n            // 12. If xwidth < xcurrent+colspan, then let xwidth be xcurrent+colspan.\n            if (x_width < x_current + colspan)\n                x_width = x_current + colspan;",
        1,
    )
    # Keep the implicit one-column growth bounded too. Checking only after
    # step 7 lets a table with exactly max_table_columns cells grow the grid
    # to max_table_columns + 1 before the extra cell is skipped.
    table_grid = table_grid.replace(
        "            if (x_current == x_width)\n                x_width++;",
        "            if (x_current == x_width && x_width < max_table_columns)\n                x_width++;",
        1,
    )
    table_grid = table_grid.replace(
        "                if (auto const* col_element = as_if<HTML::HTMLTableColElement>(descendant_box.dom_node()))\n                    span = col_element->span();\n                x_width += span;",
        "                if (auto* col_element = as_if<DOM::Element>(descendant_box.dom_node())) {\n                    if (auto value = col_element->get_attribute(HTML::AttributeNames::span); value.has_value())\n                        span = max<u32>(1, value->template to_number<u32>().value_or(1));\n                }\n                span = min<u32>(span, max_table_columns);\n                x_width = min(x_width + span, max_table_columns);",
        1,
    )
    assert "max_cell_area / colspan" in table_grid
    assert "x_width = min(x_width + span, max_table_columns);" in table_grid
    assert "col_element->span()" not in table_grid
    (profile / "NativeTableGrid.cpp").write_text(table_grid)

    table_formatting = (source / "Layout/TableFormattingContext.cpp").read_text()
    table_formatting = table_formatting.replace("#include <LibWeb/HTML/HTMLTableColElement.h>\n", "")
    old_constrained_span = '''            unsigned span = col_node.get_attribute_value(HTML::AttributeNames::span).to_number<unsigned>().value_or(1);
            column_index += span;'''
    new_constrained_span = '''            auto remaining_columns = column_index < m_columns.size() ? m_columns.size() - column_index : 0;
            unsigned requested_span = max(1u, col_node.get_attribute_value(HTML::AttributeNames::span).to_number<unsigned>().value_or(1));
            unsigned span = min(remaining_columns, requested_span);
            column_index += span;'''
    table_formatting = replace_in_function(table_formatting, "void TableFormattingContext::compute_constrainedness()", old_constrained_span, new_constrained_span)
    old_border_span = '''            unsigned span = col_node.get_attribute_value(HTML::AttributeNames::span).to_number<unsigned>().value_or(1);
            m_col_elements_by_index.resize(column_index + span);'''
    new_border_span = '''            auto remaining_columns = column_index < m_context->m_columns.size() ? m_context->m_columns.size() - column_index : 0;
            unsigned requested_span = max(1u, col_node.get_attribute_value(HTML::AttributeNames::span).to_number<unsigned>().value_or(1));
            unsigned span = min(remaining_columns, requested_span);
            m_col_elements_by_index.resize(column_index + span);'''
    table_formatting = replace_in_function(table_formatting, "void TableFormattingContext::BorderConflictFinder::collect_conflicting_col_elements()", old_border_span, new_border_span)
    (profile / "NativeTableFormattingContext.cpp").write_text(table_formatting)


if __name__ == "__main__":
    generate()
