#!/usr/bin/env python3
"""Prepare basic HTML cells and a headless, upstream block/inline layout path."""
from prepare import ROOT,HERE,STAGE
from adapt import function
from extend import patch

def main():
    web=STAGE/'source/Libraries/LibWeb';p=STAGE/'profile';base=ROOT/'build/ladybird-native-css/profile'
    header=web/'DOM/Document.h';text=header.read_text()
    if 'void run_native_layout();' not in text:text=text.replace('public:\n','public:\n    void run_native_layout();\n',1)
    header.write_text(text)
    html=(web/'HTML/HTMLElement.cpp').read_text()
    boundaries={
        'Optional<ARIA::Role> HTMLElement::default_role() const':'return {}; // Accessibility service is not exposed in this geometry-only profile.',
        'bool HTMLElement::is_focusable() const':'return false; // No input surface in the headless fixture.',
        'void HTMLElement::attribute_changed(':'Base::attribute_changed(name,old_value,value,namespace_);',
        'void HTMLElement::inserted()':'Base::inserted();',
        'void HTMLElement::removed_from(':'VERIFY(m_popover_visibility_state==PopoverVisibilityState::Hidden);Base::removed_from(is_subtree_root,old_ancestor,old_root);',
        'void HTMLElement::moved_from(':'VERIFY(m_popover_visibility_state==PopoverVisibilityState::Hidden);Base::moved_from(is_subtree_root,old_ancestor);',
        'void HTMLElement::adjust_computed_style(':'VERIFY(m_popover_visibility_state==PopoverVisibilityState::Hidden);',
        'void HTMLElement::did_receive_focus()':'printf("LIBWEB|DENY|layout-focus-unprovided\\n");VERIFY_NOT_REACHED();',
        'void HTMLElement::did_lose_focus()':'printf("LIBWEB|DENY|layout-focus-unprovided\\n");VERIFY_NOT_REACHED();',
    }
    for sig,body in boundaries.items():html=patch(html,sig,body)
    (p/'HTMLElement.cpp').write_text(html)
    body=(web/'HTML/HTMLBodyElement.cpp').read_text()
    body=patch(body,'void HTMLBodyElement::attribute_changed(','Base::attribute_changed(name,old_value,value,namespace_);')
    body=patch(body,'void HTMLBodyElement::apply_presentational_hints(','VERIFY(!m_background_style_value);Base::apply_presentational_hints(properties);')
    (p/'HTMLBodyElement.cpp').write_text(body)
    element=(base/'Element.cpp').read_text()
    original=(web/'DOM/Element.cpp').read_text()
    for sig in ('GC::Ptr<Layout::Node> Element::create_layout_node(',):
        element=element.replace(function(element,sig),function(original,sig))
    element=patch(element,'GC::Ptr<Layout::NodeWithStyle> Element::create_layout_node_for_display_type(','''if(display.is_none())return {};
if(display.is_inline_outside() && display.is_flow_inside())return document.heap().allocate<Layout::InlineNode>(document,element,move(style));
if(display.is_flow_inside() || display.is_flow_root_inside() || display.is_contents())return document.heap().allocate<Layout::BlockContainer>(document,element,move(style));
printf("LIBWEB|DENY|layout-display-unprovided\\n");VERIFY_NOT_REACHED();''')
    element=patch(element,'bool Element::is_focusable() const','return false;')
    (p/'Element.cpp').write_text(element)
    node=(base/'Node.cpp').read_text()
    node=patch(node,'void Node::set_needs_layout_update(','if(auto* layout=unsafe_layout_node())layout->set_needs_layout_update(reason);')
    node=node.replace('VERIFY(!unsafe_layout_node() && !is_shadow_root());','VERIFY(!is_shadow_root());')
    node=patch(node,'bool Node::is_scripting_disabled() const','return true; // Trusted fixture driver runs scripts explicitly; no resource loader.')
    # Post-insertion will force a fresh native layout tree. No paint tree exists.
    node=node.replace('        VERIFY(!unsafe_layout_node());','        document().set_needs_full_layout_tree_update(true);')
    (p/'Node.cpp').write_text(node)
    data=(base/'CharacterData.cpp').read_text().replace('    VERIFY(!unsafe_layout_node());','    document().set_needs_full_layout_tree_update(true);')
    (p/'CharacterData.cpp').write_text(data)
    doc=(base/'Document.cpp').read_text()
    doc=patch(doc,'void Document::update_style()','''if(navigable())m_style_computer->set_viewport_rect({},navigable()->viewport_rect());
NativeCSS::flush(*this);''')
    # The native layout host builds a full tree and does not receive every
    # upstream incremental invalidation. Mark the tree dirty on every upstream
    # layout request so synchronous DOM geometry reads cannot reuse stale data.
    doc=patch(doc,'void Document::update_layout(UpdateLayoutReason reason)','set_needs_full_layout_tree_update(true);NativeLayout::layout(*this);')
    doc=patch(doc,'GC::Ptr<CSS::ComputedProperties const> Document::update_style_for_element(','''VERIFY(!abstract_element.pseudo_element().has_value());
update_style();return abstract_element.element().computed_properties();''')
    doc=patch(doc,'void Document::set_initial_visibility_state(','m_visibility_state=visibility_state; // No Window or VisualViewport events in the native headless context.')
    doc=patch(doc,'bool Document::layout_is_up_to_date() const','return !navigable() || (m_layout_root && !needs_style_update() && !child_needs_style_update() && !needs_layout_tree_update() && !child_needs_layout_tree_update() && !needs_full_layout_tree_update() && !m_layout_root->needs_layout_update());')
    doc=patch(doc,'void Document::set_needs_repaint(','VERIFY(!unsafe_paintable()); // Geometry fixture has no presentation service.')
    sig='bool Document::is_fully_active() const'
    doc=doc.replace(function(doc,sig),function((web/'DOM/Document.cpp').read_text(),sig))
    (p/'Document.cpp').write_text('#include "layout_host.h"\n'+doc)
    length=(base/'Length.cpp').read_text().replace('.viewport_rect = CSSPixelRect {0,0,800,600},','.viewport_rect = element.element().navigable() ? element.element().navigable()->viewport_rect() : CSSPixelRect {0,0,800,600},')
    length=length.replace(function(length,'Length::ResolutionContext Length::ResolutionContext::for_layout_node('),function((web/'CSS/Length.cpp').read_text(),'Length::ResolutionContext Length::ResolutionContext::for_layout_node('))
    (p/'Length.cpp').write_text(length)
    style=(base/'StyleComputer.cpp').read_text()
    style=patch(style,'GC::Ptr<ComputedProperties> StyleComputer::compute_style_impl(','''VERIFY(mode==ComputeStyleMode::Normal && !abstract_element.pseudo_element().has_value());
auto author=NativeCSS::matching(abstract_element,CascadeOrigin::Author);
auto ua=NativeCSS::matching(abstract_element,CascadeOrigin::UserAgent);
Vector<ScopedMatchingRule> author_matches,ua_matches;
for(auto const& rule:author)author_matches.append(ScopedMatchingRule{.rule=&rule});
for(auto const& rule:ua)ua_matches.append(ScopedMatchingRule{.rule=&rule});
auto cascade=document().heap().allocate<CascadedProperties>();
cascade_declarations(cascade,abstract_element,ua_matches,CascadeOrigin::UserAgent,Important::No,{});
cascade_declarations(cascade,abstract_element,author_matches,CascadeOrigin::Author,Important::No,{});
cascade_declarations(cascade,abstract_element,author_matches,CascadeOrigin::Author,Important::Yes,{});
cascade_declarations(cascade,abstract_element,ua_matches,CascadeOrigin::UserAgent,Important::Yes,{});
return compute_properties(abstract_element,cascade);''')
    (p/'StyleComputer.cpp').write_text(style)
    font=(HERE/'native_fonts.cpp').read_text()
    font=font.replace('#include "native_fonts.h"','#include "native_fonts.h"\n#include <LibGfx/TextLayout.h>')
    font=font.replace('float Font::width(Utf16View const&) const{font_unavailable("text-shaping");}','float Font::width(Utf16View const& text) const{return Gfx::measure_text_width(text,*this);}')
    (p/'NativeFonts.cpp').write_text(font)
    loop=(base/'HTMLLoop.cpp').read_text().replace('for(auto& document:m_documents)if(document)NativeCSS::flush(*document);','for(auto& document:m_documents)if(document){NativeCSS::flush(*document);if(document->navigable())NativeLayout::layout(*document);}')
    (p/'HTMLLoop.cpp').write_text('#include "layout_host.h"\n'+loop)
if __name__=='__main__':main()
