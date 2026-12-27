#!/usr/bin/env python3
"""Explicit unsupported-feature boundaries around upstream geometry algorithms."""
import re
from prepare import STAGE
from adapt import function,masked
from extend import patch

def statement_end(text,start):
    mask=masked(text);a=mask.index('{',start);depth=1;b=a+1
    while depth:
        if mask[b]=='{':depth+=1
        if mask[b]=='}':depth-=1
        b+=1
    return b

def main():
    web=STAGE/'source/Libraries/LibWeb';p=STAGE/'profile'
    for name in ('Node','Box','BlockContainer','Viewport','TextNode','InlineNode'):
        text=(web/f'Layout/{name}.cpp').read_text()
        sig=f'RefPtr<Painting::Paintable> {name}::create_paintable() const'
        if sig in text:
            # Nexatrode's native painter consumes DOM and layout geometry
            # directly; it does not use Ladybird Paintable objects. Upstream
            # Document lifecycle still calls create_paintable() while
            # refreshing paint properties, so every layout-node factory must
            # return an empty paintable here. Keeping a fail-closed stub on a
            # child node makes ordinary layout abort even though the native
            # renderer is responsible for presentation.
            replacement = 'return {};'
            text=patch(text,sig,replacement)
        (p/f'Layout-{name}.cpp').write_text(text)
    formatting=(web/'Layout/FormattingContext.cpp').read_text()
    sig='OwnPtr<FormattingContext> FormattingContext::create_independent_formatting_context_if_needed('
    formatting=patch(formatting,sig,'''auto type=formatting_context_type_created_by_box(child_box);
if(!type.has_value())return nullptr;
if(type.value()==Type::Block)return make<BlockFormattingContext>(state,layout_mode,as<BlockContainer>(child_box),this);
printf("LIBWEB|DENY|formatting-context-unprovided\\n");VERIFY_NOT_REACHED();''')
    formatting=patch(formatting,'CSSPixels FormattingContext::compute_table_box_width_inside_table_wrapper(', 'printf("LIBWEB|DENY|table-layout-unprovided\\n");VERIFY_NOT_REACHED();')
    (p/'FormattingContext.cpp').write_text(formatting)
    tree=(web/'Layout/TreeBuilder.cpp').read_text()
    sig='void TreeBuilder::update_layout_tree(DOM::Node& dom_node'
    original=function(tree,sig);text=original
    a=text.index('    if (dom_node.is_svg_container())');b=text.index('    auto& document = ',a)
    text=text[:a]+'    VERIFY(!dom_node.is_svg_container() && !dom_node.requires_svg_container());\n\n'+text[b:]
    a=text.index('            if (context.layout_svg_mask_or_clip_path)');b=text.index('        } else if (is<DOM::Document>',a)
    text=text[:a]+'''            VERIFY(!context.layout_svg_mask_or_clip_path && !context.layout_svg_pattern);
            layout_node=element.create_layout_node(*style);
'''+text[b:]
    a=text.index('    if (is<HTML::HTMLSlotElement>(dom_node))');b=statement_end(text,a)
    text=text[:a]+'    VERIFY(!is<HTML::HTMLSlotElement>(dom_node));\n'+text[b:]
    tree=tree.replace(original,text)
    sig='void TreeBuilder::update_layout_tree_after_children('
    original=function(tree,sig);text=original
    a=text.index('    if (is<SVG::SVGGraphicsElement>');b=statement_end(text,a)
    text=text[:a]+'    VERIFY(!is<SVG::SVGGraphicsElement>(dom_node));\n'+text[b:]
    tree=tree.replace(original,text)
    tree=patch(tree,'void TreeBuilder::wrap_in_button_layout_tree_if_needed(','''if(auto* element=as_if<HTML::HTMLElement>(dom_node))VERIFY(!element->uses_button_layout());''')
    tree=patch(tree,'GC::Ptr<NodeWithStyle> TreeBuilder::create_pseudo_element_if_needed(','return {}; // Generated content is not admitted by this native style profile.')
    tree=patch(tree,'void TreeBuilder::create_first_letter_wrapper_if_needed(','return; // No first-letter rules in this profile.')
    tree=patch(tree,'void TreeBuilder::fixup_tables(','''root.for_each_in_inclusive_subtree_of_type<Box>([](auto const& box){
VERIFY(!box.display().is_internal() && !box.display().is_table_inside());return TraversalDecision::Continue;});''')
    (p/'TreeBuilder.cpp').write_text(tree)
if __name__=='__main__':main()
